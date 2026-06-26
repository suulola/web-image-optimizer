from __future__ import annotations

from web_image_optimizer.worker import celery_app

ANALYZE_SOURCE_TASK_NAME = "web_image_optimizer.analysis.analyze_source"
RUN_CONVERSION_TASK_NAME = "web_image_optimizer.conversion.run_conversion"


def enqueue_source_analysis(job_id: str) -> None:
    celery_app.send_task(ANALYZE_SOURCE_TASK_NAME, args=[job_id])


def enqueue_conversion(job_id: str) -> None:
    celery_app.send_task(RUN_CONVERSION_TASK_NAME, args=[job_id])
