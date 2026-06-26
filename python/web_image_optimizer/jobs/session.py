from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import redis

from web_image_optimizer.config import get_settings
from web_image_optimizer.jobs.repository import SCHEMA_VERSION, to_timestamp

SESSION_TTL_SECONDS = 48 * 60 * 60


class SessionRepository:
    """Manages anonymous browser sessions and job-access grants in Redis.

    Sessions are identified by a cryptographically random cookie value.
    Only the HMAC-SHA256 hash is stored in Redis — the raw value never
    appears in keys, logs, or error responses. Job grants are stored as
    a Redis set per session, controlling which jobs a session can access.
    """

    def __init__(self, redis_client: redis.Redis | None = None, secret: str | None = None) -> None:
        settings = get_settings()
        self.redis: Any = redis_client or redis.Redis.from_url(
            settings.redis_url, decode_responses=True
        )
        self.secret = secret or settings.session_hash_secret
        self.ttl_seconds = settings.session_max_age

    def create_session(self) -> tuple[str, str]:
        session_id = secrets.token_urlsafe(32)
        session_hash = self.hash_session_id(session_id)
        now = datetime.now(UTC)
        expires_at = now + timedelta(seconds=self.ttl_seconds)
        self.redis.hset(
            self.session_key(session_hash),
            mapping={
                "schema_version": SCHEMA_VERSION,
                "created_at": to_timestamp(now),
                "last_seen_at": to_timestamp(now),
                "expires_at": to_timestamp(expires_at),
            },
        )
        self.redis.expire(self.session_key(session_hash), self.ttl_seconds)
        return session_id, session_hash

    def validate_session(self, session_hash: str) -> bool:
        if not self.redis.exists(self.session_key(session_hash)):
            return False
        now = to_timestamp(datetime.now(UTC))
        self.redis.hset(self.session_key(session_hash), "last_seen_at", now)
        return True

    def refresh_session(self, session_hash: str) -> datetime | None:
        if not self.redis.exists(self.session_key(session_hash)):
            return None
        now = datetime.now(UTC)
        expires_at = now + timedelta(seconds=self.ttl_seconds)
        self.redis.hset(
            self.session_key(session_hash),
            mapping={
                "last_seen_at": to_timestamp(now),
                "expires_at": to_timestamp(expires_at),
            },
        )
        self.redis.expire(self.session_key(session_hash), self.ttl_seconds)
        grant_key = self.grant_key(session_hash)
        if self.redis.exists(grant_key):
            self.redis.expire(grant_key, self.ttl_seconds)
        return expires_at

    def get_session_expires_at(self, session_hash: str) -> datetime | None:
        expires_at = self.redis.hget(self.session_key(session_hash), "expires_at")
        if expires_at is None:
            return None
        return datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))

    def grant_job(self, session_hash: str, job_id: str) -> None:
        grant_key = self.grant_key(session_hash)
        self.redis.sadd(grant_key, job_id)
        ttl = self.redis.ttl(self.session_key(session_hash))
        if ttl > 0:
            self.redis.expire(grant_key, ttl)

    def has_grant(self, session_hash: str, job_id: str) -> bool:
        return bool(
            self.validate_session(session_hash)
            and self.redis.sismember(self.grant_key(session_hash), job_id)
        )

    def revoke_job(self, session_hash: str, job_id: str) -> None:
        self.redis.srem(self.grant_key(session_hash), job_id)

    def hash_session_id(self, session_id: str) -> str:
        return hmac.new(
            self.secret.encode("utf-8"),
            session_id.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def session_key(session_hash: str) -> str:
        return f"session:{session_hash}"

    @staticmethod
    def grant_key(session_hash: str) -> str:
        return f"session:{session_hash}:jobs"
