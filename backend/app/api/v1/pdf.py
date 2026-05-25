import json
import os
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import get_session
from app.models.pdf_extraction import PdfJob
from app.schemas.pdf import ExtractedEntitySchema, PdfJobResponse

router = APIRouter()

_VALID_OCR_ENGINES = {"auto", "tesseract", "vlm"}


def _job_to_response(job: PdfJob) -> PdfJobResponse:
    return PdfJobResponse(
        job_id=job.id,
        filename=job.filename,
        status=job.status,
        ocr_engine=job.ocr_engine,
        error_message=job.error_message,
        page_count=job.page_count,
        processed_at=job.processed_at,
        entities=[
            ExtractedEntitySchema(
                id=e.id,
                type=e.type,
                value=e.value,
                context=e.context,
                confidence=e.confidence,
                page_number=e.page_number,
            )
            for e in job.entities
        ],
    )


@router.post("/extract", response_model=PdfJobResponse, status_code=202)
async def extract_pdf(
    file: UploadFile = File(...),
    entity_types: str = Form(...),
    ocr_engine: str = Form(default="auto"),
    session: AsyncSession = Depends(get_session),
) -> PdfJobResponse:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=422, detail="Solo se aceptan archivos PDF")

    if ocr_engine not in _VALID_OCR_ENGINES:
        raise HTTPException(
            status_code=422, detail=f"ocr_engine debe ser uno de: {_VALID_OCR_ENGINES}"
        )

    try:
        entity_types_list: list[str] = json.loads(entity_types)
        if not isinstance(entity_types_list, list) or not entity_types_list:
            raise ValueError
    except (ValueError, json.JSONDecodeError):
        raise HTTPException(
            status_code=422, detail="entity_types debe ser un array JSON no vacío de strings"
        )

    if settings.USE_MOCKS:
        from app.services.mock_pdf_service import extract_entities

        return await extract_entities(file.filename, entity_types_list, ocr_engine)

    job_id = str(uuid.uuid4())

    os.makedirs(settings.PDF_UPLOAD_DIR, exist_ok=True)
    pdf_path = os.path.join(settings.PDF_UPLOAD_DIR, f"{job_id}.pdf")
    content = await file.read()
    with open(pdf_path, "wb") as f:
        f.write(content)

    job = PdfJob(id=job_id, filename=file.filename, status="pending")
    session.add(job)
    await session.commit()

    from app.tasks.pdf_tasks import process_pdf

    process_pdf.delay(job_id, pdf_path, entity_types_list, ocr_engine)

    return PdfJobResponse(job_id=job_id, filename=file.filename, status="pending")


@router.get("/{job_id}", response_model=PdfJobResponse)
async def get_job(job_id: str, session: AsyncSession = Depends(get_session)) -> PdfJobResponse:
    if settings.USE_MOCKS:
        from app.services.mock_pdf_service import get_job as get_job_mock

        return await get_job_mock(job_id)

    stmt = select(PdfJob).where(PdfJob.id == job_id).options(selectinload(PdfJob.entities))
    result = await session.execute(stmt)
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    return _job_to_response(job)
