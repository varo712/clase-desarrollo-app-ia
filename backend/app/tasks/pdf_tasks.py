"""Celery task for async PDF processing."""

from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models.pdf_extraction import ExtractedEntity, PdfJob
from app.services.pdf_service import extract_entities_with_llm, get_page_texts
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

# Synchronous DB engine for Celery workers (psycopg3 sync driver).
_sync_url = settings.DATABASE_URL.replace("+asyncpg", "+psycopg")
_engine = create_engine(_sync_url)
_Session = sessionmaker(_engine)


@celery_app.task(bind=True, name="tasks.process_pdf")
def process_pdf(
    self,
    job_id: str,
    pdf_path: str,
    entity_types: list[str],
    ocr_engine: str,
) -> None:
    """Extract text and entities from a PDF, persist results, update job status."""
    with _Session() as session:
        job: PdfJob | None = session.get(PdfJob, job_id)
        if job is None:
            logger.error("PdfJob %s not found", job_id)
            return

        job.status = "processing"
        session.commit()

    try:
        pages, actual_engine = get_page_texts(pdf_path, ocr_engine)  # type: ignore[arg-type]

        with _Session() as session:
            mid_job = session.get(PdfJob, job_id)
            if mid_job:
                mid_job.page_count = len(pages)
                mid_job.ocr_engine = actual_engine
                session.commit()

        entity_dicts = extract_entities_with_llm(pages, entity_types)

        with _Session() as session:
            for e in entity_dicts:
                session.add(
                    ExtractedEntity(
                        id=str(uuid.uuid4()),
                        job_id=job_id,
                        type=e["type"],
                        value=e["value"],
                        context=e["context"],
                        confidence=e["confidence"],
                        page_number=e["page_number"],
                    )
                )
            done_job = session.get(PdfJob, job_id)
            if done_job:
                done_job.status = "done"
                done_job.processed_at = datetime.now(timezone.utc)
            session.commit()

    except Exception as exc:
        logger.exception("PDF processing failed for job %s", job_id)
        with _Session() as session:
            job = session.get(PdfJob, job_id)
            if job:
                job.status = "failed"
                job.error_message = str(exc)
                session.commit()
        raise

    finally:
        try:
            os.unlink(pdf_path)
        except OSError:
            pass
