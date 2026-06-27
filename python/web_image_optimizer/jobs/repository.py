from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import redis

from web_image_optimizer.config import get_settings
from web_image_optimizer.jobs.states import JobState, coerce_state, validate_transition

SCHEMA_VERSION = "1"
DEFAULT_RULE_VERSION = "0.1"
DEFAULT_MANIFEST_VERSION = "0.1"
DEFAULT_TEMPLATE_VERSION = "0.1"
COUNTER_KEY = "stats:images_processed"
COUNTER_CACHE_KEY = "stats:images_processed:cache"
SENSITIVE_JOB_FIELDS = {
    "owner_session_hash",
    "source_display_filename",
    "declared_size",
    "declared_media_type",
    "upload_expires_at",
    "source_object_key",
    "source_size_bytes",
    "source_sha256",
    "source_uploaded_at",
    "analysis_json",
    "recommendations_json",
    "preview_object_key",
    "preview_size_bytes",
    "validated_configuration_json",
    "configuration_hash",
    "manifest_object_key",
    "manifest_object_ref",
    "manifest_json",
    "manifest_size_bytes",
    "package_object_ref",
    "package_size_bytes",
    "failure_detail",
    "lease_attempt_id",
    "lease_expires_at",
    "progress_completed_units",
    "progress_total_units",
    "progress_percent",
    "generated_image_bytes",
}
CLIENT_EVENT_FIELDS = {
    "analysis_json",
    "cancellation_requested",
    "cleanup_due_at",
    "completed_at",
    "expires_at",
    "failure_category",
    "failure_retryable",
    "manifest_object_ref",
    "manifest_json",
    "package_object_ref",
    "preview_object_key",
    "progress_completed_units",
    "progress_percent",
    "progress_total_units",
    "recommendations_json",
    "source_display_filename",
    "source_size_bytes",
    "validated_configuration_json",
}


class JobConflictError(RuntimeError):
    """Raised when a requested job mutation conflicts with current Redis state."""


class LeaseConflictError(RuntimeError):
    """Raised when a processing lease is held by another attempt."""


@dataclass(frozen=True)
class Job:
    fields: dict[str, str]

    @property
    def job_id(self) -> str:
        return self.fields["job_id"]

    @property
    def state(self) -> JobState:
        return JobState(self.fields["state"])

    def get(self, field: str, default: str | None = None) -> str | None:
        return self.fields.get(field, default)


class JobRepository:
    """Redis-backed storage for job records, leases, and the processed-image counter.

    State transitions use atomic Lua scripts to prevent race conditions.
    Job records are Redis hashes at ``job:{job_id}``. Processing leases
    use ``SET NX PX`` to ensure only one worker handles a job at a time.
    The finalization script atomically sets completed state and increments
    the counter in a single operation.
    """

    def __init__(self, redis_client: redis.Redis | None = None) -> None:
        self.redis: Any = redis_client or redis.Redis.from_url(
            get_settings().redis_url, decode_responses=True
        )

    def create_job(
        self,
        session_hash: str,
        display_filename: str,
        declared_size: int,
        **trusted_internal_fields: str | bool | int,
    ) -> Job:
        job_id = str(uuid4())
        now = utc_now()
        key = self.job_key(job_id)
        fields = {
            "schema_version": SCHEMA_VERSION,
            "job_id": job_id,
            "owner_session_hash": session_hash,
            "state": JobState.UPLOADING.value,
            "created_at": now,
            "updated_at": now,
            "source_display_filename": display_filename,
            "declared_size": str(declared_size),
            "attempt_count": "0",
            "cancellation_requested": "false",
            "counter_incremented": "false",
            "synthetic_test_job": "false",
            "rule_version": DEFAULT_RULE_VERSION,
            "manifest_version": DEFAULT_MANIFEST_VERSION,
            "template_version": DEFAULT_TEMPLATE_VERSION,
        }

        for field, value in trusted_internal_fields.items():
            fields[field] = _encode_bool(value)

        self.redis.hset(key, mapping=fields)
        job = Job(fields)
        self.publish_job_event(job)
        return job

    def get_job(self, job_id: str) -> Job | None:
        fields = self.redis.hgetall(self.job_key(job_id))
        if not fields:
            return None
        return Job({str(key): str(value) for key, value in fields.items()})

    def transition(
        self,
        job_id: str,
        from_state: JobState | str,
        to_state: JobState | str,
        *,
        retry_authorized: bool = False,
        **updates: str | int | bool | None,
    ) -> Job:
        source = coerce_state(from_state)
        target = coerce_state(to_state)
        if not validate_transition(source, target, retry_authorized=retry_authorized):
            raise JobConflictError(f"Invalid transition {source.value} -> {target.value}")

        mapping = {
            "state": target.value,
            "updated_at": utc_now(),
            **{key: _encode_optional(value) for key, value in updates.items()},
        }
        result = int(
            self.redis.eval(
                _TRANSITION_SCRIPT,
                1,
                self.job_key(job_id),
                source.value,
                json.dumps(mapping),
            )
        )
        if result != 1:
            raise JobConflictError("Job state changed before transition could be applied")

        job = self.get_job(job_id)
        if job is None:  # pragma: no cover - defensive guard
            raise JobConflictError("Job disappeared after transition")
        self.publish_job_event(job)
        return job

    def update_job(self, job_id: str, **fields: str | int | bool | None) -> Job:
        if not fields:
            job = self.get_job(job_id)
            if job is None:
                raise JobConflictError("Job does not exist")
            return job

        mapping = {
            "updated_at": utc_now(),
            **{key: _encode_optional(value) for key, value in fields.items()},
        }
        if self.redis.hset(self.job_key(job_id), mapping=mapping) == 0 and not self.redis.exists(
            self.job_key(job_id)
        ):
            raise JobConflictError("Job does not exist")

        job = self.get_job(job_id)
        if job is None:
            raise JobConflictError("Job does not exist")
        if CLIENT_EVENT_FIELDS.intersection(fields):
            self.publish_job_event(job)
        return job

    def set_expiration(self, job_id: str, expires_at: datetime) -> None:
        timestamp = to_timestamp(expires_at)
        self.redis.hset(
            self.job_key(job_id),
            mapping={"expires_at": timestamp, "updated_at": utc_now()},
        )
        self.redis.expireat(self.job_key(job_id), int(expires_at.timestamp()))
        job = self.get_job(job_id)
        if job is not None:
            self.publish_job_event(job)

    def find_expired_jobs(self, now: datetime | None = None) -> list[str]:
        now_timestamp = to_timestamp(now or datetime.now(UTC))
        return self._find_jobs_by_due_field("expires_at", now_timestamp)

    def find_cleanup_due(self, now: datetime | None = None) -> list[str]:
        now_timestamp = to_timestamp(now or datetime.now(UTC))
        return self._find_jobs_by_due_field("cleanup_due_at", now_timestamp)

    def find_stale_nonterminal_jobs(self, now: datetime | None = None) -> list[str]:
        now_timestamp = to_timestamp(now or datetime.now(UTC))
        stale: list[str] = []
        for job in self._iter_jobs():
            if job.state not in {JobState.QUEUED, JobState.PROCESSING}:
                continue
            lease_expires_at = job.get("lease_expires_at")
            if lease_expires_at is None:
                stale.append(job.job_id)
                continue
            if lease_expires_at <= now_timestamp and not self.redis.exists(
                self.lease_key(job.job_id)
            ):
                stale.append(job.job_id)
        return sorted(stale)

    def acquire_lease(self, job_id: str, attempt_id: str, ttl_ms: int) -> bool:
        if ttl_ms < 1:
            raise ValueError("ttl_ms must be positive")
        acquired = bool(self.redis.set(self.lease_key(job_id), attempt_id, nx=True, px=ttl_ms))
        if acquired:
            self.redis.hincrby(self.job_key(job_id), "attempt_count", 1)
            self.update_job(job_id, lease_attempt_id=attempt_id, lease_expires_at=utc_now(ttl_ms))
        return acquired

    def renew_lease(self, job_id: str, attempt_id: str, ttl_ms: int) -> bool:
        result = int(
            self.redis.eval(_RENEW_LEASE_SCRIPT, 1, self.lease_key(job_id), attempt_id, str(ttl_ms))
        )
        if result == 1:
            self.update_job(job_id, lease_attempt_id=attempt_id, lease_expires_at=utc_now(ttl_ms))
            return True
        return False

    def has_current_lease(self, job_id: str, attempt_id: str) -> bool:
        return bool(self.redis.get(self.lease_key(job_id)) == attempt_id)

    def release_lease(self, job_id: str, attempt_id: str) -> bool:
        result = int(self.redis.eval(_RELEASE_LEASE_SCRIPT, 1, self.lease_key(job_id), attempt_id))
        if result == 1:
            self.update_job(job_id, lease_attempt_id=None, lease_expires_at=None)
            return True
        return False

    def request_cancellation(self, job_id: str) -> None:
        self.redis.set(self.cancel_key(job_id), "true")
        self.update_job(job_id, cancellation_requested=True)

    def is_cancellation_requested(self, job_id: str) -> bool:
        return bool(self.redis.exists(self.cancel_key(job_id)))

    def finalize_completed(
        self,
        job_id: str,
        manifest_ref: str,
        package_ref: str,
        *,
        expires_in: timedelta = timedelta(hours=24),
    ) -> Job:
        completed_at = datetime.now(UTC)
        expires_at = completed_at + expires_in
        result = int(
            self.redis.eval(
                _FINALIZE_SCRIPT,
                2,
                self.job_key(job_id),
                COUNTER_KEY,
                manifest_ref,
                package_ref,
                to_timestamp(completed_at),
                to_timestamp(expires_at),
                utc_now(),
                COUNTER_CACHE_KEY,
            )
        )
        if result == -1:
            raise JobConflictError("Job must be in packaging state before finalization")
        if result == -2:
            raise JobConflictError("Manifest and package references are required")
        if result not in {0, 1}:
            raise JobConflictError("Unexpected finalization result")

        job = self.get_job(job_id)
        if job is None:
            raise JobConflictError("Job does not exist")
        self.publish_job_event(job)
        return job

    def public_create_job(
        self,
        session_hash: str,
        display_filename: str,
        declared_size: int,
        **public_fields: Any,
    ) -> Job:
        # Public creation intentionally ignores any synthetic-test flag attempt.
        public_fields.pop("synthetic_test_job", None)
        return self.create_job(session_hash, display_filename, declared_size)

    def iter_jobs(self) -> list[Job]:
        return self._iter_jobs()

    def acquire_cleanup_lock(self, job_id: str, ttl_ms: int = 120_000) -> bool:
        if ttl_ms < 1:
            raise ValueError("ttl_ms must be positive")
        return bool(self.redis.set(self.cleanup_lock_key(job_id), "true", nx=True, px=ttl_ms))

    def release_cleanup_lock(self, job_id: str) -> None:
        self.redis.delete(self.cleanup_lock_key(job_id))

    def replace_with_expired_tombstone(
        self,
        job_id: str,
        *,
        expires_at: str | None = None,
        ttl_seconds: int | None = None,
    ) -> Job:
        existing = self.get_job(job_id)
        timestamp = expires_at or (existing.get("expires_at") if existing is not None else None)
        if not timestamp:
            timestamp = utc_now()
        self.redis.delete(self.job_key(job_id))
        self.redis.hset(
            self.job_key(job_id),
            mapping={
                "schema_version": SCHEMA_VERSION,
                "job_id": job_id,
                "state": JobState.EXPIRED.value,
                "expires_at": timestamp,
            },
        )
        if ttl_seconds is not None and ttl_seconds > 0:
            self.redis.expire(self.job_key(job_id), ttl_seconds)
        job = self.get_job(job_id)
        if job is None:  # pragma: no cover - defensive guard
            raise JobConflictError("Job tombstone could not be written")
        self.publish_job_event(job)
        return job

    def remove_sensitive_fields(self, job_id: str) -> None:
        self.redis.hdel(self.job_key(job_id), *sorted(SENSITIVE_JOB_FIELDS))
        self.redis.delete(self.lease_key(job_id), self.cancel_key(job_id))
        job = self.get_job(job_id)
        if job is not None:
            self.publish_job_event(job)

    def publish_job_event(self, job: Job) -> None:
        payload = {
            "job_id": job.job_id,
            "state": job.state.value,
            "updated_at": job.get("updated_at"),
        }
        try:
            self.redis.publish(
                self.job_events_channel(job.job_id),
                json.dumps(payload, separators=(",", ":")),
            )
        except redis.RedisError:
            # Pub/Sub is best-effort. Job state remains authoritative in Redis,
            # and SSE clients still send occasional refresh checks.
            return

    @staticmethod
    def cleanup_lock_key(job_id: str) -> str:
        return f"job:{job_id}:cleanup"

    @staticmethod
    def job_key(job_id: str) -> str:
        return f"job:{job_id}"

    @staticmethod
    def lease_key(job_id: str) -> str:
        return f"job:{job_id}:lease"

    @staticmethod
    def cancel_key(job_id: str) -> str:
        return f"job:{job_id}:cancel"

    @staticmethod
    def job_events_channel(job_id: str) -> str:
        return f"job:{job_id}:events"

    def _iter_jobs(self) -> list[Job]:
        jobs: list[Job] = []
        for raw_key in self.redis.scan_iter("job:*"):
            key = str(raw_key)
            if key.endswith(":lease") or key.endswith(":cancel") or key.endswith(":cleanup"):
                continue
            fields = self.redis.hgetall(key)
            if fields:
                jobs.append(Job({str(field): str(value) for field, value in fields.items()}))
        return jobs

    def _find_jobs_by_due_field(self, field: str, now_timestamp: str) -> list[str]:
        due: list[str] = []
        for job in self._iter_jobs():
            value = job.get(field)
            if value is not None and value <= now_timestamp:
                due.append(job.job_id)
        return sorted(due)


def utc_now(offset_ms: int = 0) -> str:
    value = datetime.now(UTC)
    if offset_ms:
        value += timedelta(milliseconds=offset_ms)
    return to_timestamp(value)


def to_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _encode_bool(value: str | bool | int | None) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    return str(value)


def _encode_optional(value: str | int | bool | None) -> str:
    return "" if value is None else _encode_bool(value)


_TRANSITION_SCRIPT = """
local current = redis.call('HGET', KEYS[1], 'state')
if not current or current ~= ARGV[1] then
  return 0
end
local mapping = cjson.decode(ARGV[2])
for key, value in pairs(mapping) do
  redis.call('HSET', KEYS[1], key, tostring(value))
end
return 1
"""

_RENEW_LEASE_SCRIPT = """
if redis.call('GET', KEYS[1]) ~= ARGV[1] then
  return 0
end
redis.call('PEXPIRE', KEYS[1], tonumber(ARGV[2]))
return 1
"""

_RELEASE_LEASE_SCRIPT = """
if redis.call('GET', KEYS[1]) ~= ARGV[1] then
  return 0
end
redis.call('DEL', KEYS[1])
return 1
"""

_FINALIZE_SCRIPT = """
local state = redis.call('HGET', KEYS[1], 'state')
if state == 'completed' then
  return 0
end
if state ~= 'packaging' then
  return -1
end
if ARGV[1] == '' or ARGV[2] == '' then
  return -2
end

local already_incremented = redis.call('HGET', KEYS[1], 'counter_incremented')
local synthetic = redis.call('HGET', KEYS[1], 'synthetic_test_job')

redis.call('HSET', KEYS[1],
  'state', 'completed',
  'manifest_object_ref', ARGV[1],
  'package_object_ref', ARGV[2],
  'completed_at', ARGV[3],
  'expires_at', ARGV[4],
  'updated_at', ARGV[5]
)

if already_incremented ~= 'true' then
  redis.call('HSET', KEYS[1], 'counter_incremented', 'true')
  if synthetic ~= 'true' then
    redis.call('INCR', KEYS[2])
    redis.call('DEL', ARGV[6])
  end
  return 1
end

return 0
"""
