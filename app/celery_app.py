"""Celery application factory."""

from celery import Celery
from app.config import settings

celery_app = Celery(__name__)

celery_app.conf.update(
    broker_url=settings.celery_broker_url,
    result_backend=settings.celery_result_backend,
    task_serializer=settings.celery_task_serializer,
    accept_content=[settings.celery_accept_content],
    result_serializer=settings.celery_result_serializer,
    timezone='UTC',
    enable_utc=True,
)