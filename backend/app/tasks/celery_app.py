from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "tdai",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Europe/Madrid",
    enable_utc=True,
    include=["app.tasks.pdf_tasks"],
)
