from celery import Celery

from web_image_optimizer.config import get_settings
from web_image_optimizer.conversion import verify_encoders

settings = get_settings()

celery_app = Celery(
    "web_image_optimizer",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.update(
    broker_connection_retry_on_startup=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)


@celery_app.task(name="web_image_optimizer.healthcheck")  # type: ignore[untyped-decorator]
def healthcheck() -> str:
    verify_encoders()
    return "ok"


@celery_app.task(name="web_image_optimizer.analysis.analyze_source")  # type: ignore[untyped-decorator]
def analyze_source_placeholder(job_id: str) -> str:
    """Prompt 05 replaces this placeholder with source analysis implementation."""

    return f"analysis placeholder queued for {job_id}"
