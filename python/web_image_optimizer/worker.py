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


import web_image_optimizer.analysis.tasks as _analysis_tasks  # noqa: E402,F401
import web_image_optimizer.conversion.tasks as _conversion_tasks  # noqa: E402,F401
