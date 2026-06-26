from typing import Any

import redis

from web_image_optimizer.config import get_settings
from web_image_optimizer.jobs.repository import COUNTER_CACHE_KEY, COUNTER_KEY

COUNTER_CACHE_TTL_SECONDS = 60


class CounterRepository:
    def __init__(self, redis_client: redis.Redis | None = None) -> None:
        self.redis: Any = redis_client or redis.Redis.from_url(
            get_settings().redis_url, decode_responses=True
        )

    def get_count(self) -> int:
        cached = self.redis.get(COUNTER_CACHE_KEY)
        if cached is not None:
            return int(cached)

        count = int(self.redis.get(COUNTER_KEY) or 0)
        self.redis.set(COUNTER_CACHE_KEY, count, ex=COUNTER_CACHE_TTL_SECONDS)
        return count
