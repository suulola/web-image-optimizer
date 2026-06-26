from __future__ import annotations

from typing import Any

import boto3
import redis
from botocore.config import Config
from fastapi import APIRouter, Response, status

from web_image_optimizer.config import get_settings

router = APIRouter()


@router.get("/health/live")
async def liveness() -> dict[str, str]:
    """Report that the API process and event loop are responsive."""

    return {"status": "ok"}


@router.get("/health/ready")
def readiness(response: Response) -> dict[str, Any]:
    """Verify the dependencies required by the public API process."""

    settings = get_settings()
    checks: dict[str, str] = {"config": "ok"}

    try:
        redis.Redis.from_url(settings.redis_url, socket_timeout=2).ping()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "unavailable"

    try:
        s3 = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
            config=Config(
                s3={"addressing_style": "path" if settings.s3_force_path_style else "auto"}
            ),
        )
        s3.head_bucket(Bucket=settings.s3_bucket)
        checks["object_storage"] = "ok"
    except Exception:
        checks["object_storage"] = "unavailable"

    ready = all(value == "ok" for value in checks.values())
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {"status": "ready" if ready else "not_ready", "checks": checks}
