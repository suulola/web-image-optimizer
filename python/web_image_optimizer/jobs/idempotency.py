from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import redis

from web_image_optimizer.config import get_settings
from web_image_optimizer.jobs.repository import to_timestamp

IDEMPOTENCY_TTL_SECONDS = 24 * 60 * 60


class IdempotencyConflictError(RuntimeError):
    """Raised when an idempotency key is reused for a different request."""


class IdempotencyRepository:
    def __init__(self, redis_client: redis.Redis | None = None) -> None:
        self.redis: Any = redis_client or redis.Redis.from_url(
            get_settings().redis_url, decode_responses=True
        )

    def check_or_set(
        self,
        session_hash: str,
        operation: str,
        key: str,
        fingerprint: str,
    ) -> tuple[bool, dict[str, Any] | None]:
        redis_key = self.redis_key(session_hash, operation, key)
        existing = self.redis.get(redis_key)
        if existing is not None:
            record = json.loads(str(existing))
            if record["fingerprint"] != fingerprint:
                raise IdempotencyConflictError("Idempotency key fingerprint conflict")
            return True, record.get("result")

        record = {
            "fingerprint": fingerprint,
            "result": None,
            "created_at": to_timestamp(datetime.now(UTC)),
        }
        created = self.redis.set(redis_key, json.dumps(record), nx=True, ex=IDEMPOTENCY_TTL_SECONDS)
        if not created:
            return self.check_or_set(session_hash, operation, key, fingerprint)
        return False, None

    def record_result(
        self,
        session_hash: str,
        operation: str,
        key: str,
        result: dict[str, Any],
    ) -> None:
        redis_key = self.redis_key(session_hash, operation, key)
        existing = self.redis.get(redis_key)
        if existing is None:
            raise KeyError("Idempotency record does not exist")
        record = json.loads(str(existing))
        record["result"] = result
        self.redis.set(redis_key, json.dumps(record), ex=IDEMPOTENCY_TTL_SECONDS)

    @staticmethod
    def redis_key(session_hash: str, operation: str, key: str) -> str:
        return f"idempotency:{session_hash}:{operation}:{key}"
