from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

import redis
from fastapi import APIRouter, Depends

from web_image_optimizer.api.dependencies import get_counter_repository
from web_image_optimizer.api.errors import ProblemException
from web_image_optimizer.api.schemas import ImagesProcessedResponse
from web_image_optimizer.jobs.counter import CounterRepository
from web_image_optimizer.jobs.repository import to_timestamp

router = APIRouter(tags=["Statistics"])


@router.get("/stats/images-processed")
def get_images_processed(
    counter: Annotated[CounterRepository, Depends(get_counter_repository)],
) -> ImagesProcessedResponse:
    try:
        count = counter.get_count()
    except redis.RedisError as exc:
        raise ProblemException(
            status_code=503,
            code="counter_unavailable",
            title="Counter unavailable",
            detail="The processed-image counter is temporarily unavailable.",
        ) from exc
    return ImagesProcessedResponse(count=count, as_of=to_timestamp(datetime.now(UTC)))
