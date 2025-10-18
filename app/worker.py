"""Celery worker configuration and task definitions."""

from celery import Celery
from celery.signals import worker_init, worker_shutdown
import structlog
from typing import Dict, Any, List
import uuid

from app.config import settings

logger = structlog.get_logger()

# Initialize Celery
celery_app = Celery(
    "rag_worker",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks"]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    result_expires=3600,
    task_routes={
        "app.tasks.process_url": {"queue": "url_processing"},
        "app.tasks.generate_embeddings": {"queue": "embedding_generation"},
    }
)


@worker_init.connect
def worker_init_handler(sender=None, **kwargs):
    """Initialize worker."""
    logger.info("Celery worker initialized")


@worker_shutdown.connect
def worker_shutdown_handler(sender=None, **kwargs):
    """Shutdown worker."""
    logger.info("Celery worker shutting down")


# Task status tracking
class TaskStatus:
    """Task status constants."""
    PENDING = "pending"
    STARTED = "started"
    SUCCESS = "success"
    FAILURE = "failure"
    RETRY = "retry"
    REVOKED = "revoked"


def create_task_id() -> str:
    """Create a unique task ID."""
    return str(uuid.uuid4())


# Import tasks after Celery app is configured
from app.tasks import process_url_task, generate_embeddings_task
