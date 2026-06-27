import json
from datetime import UTC, datetime, timedelta

import pytest
import redis

from web_image_optimizer.jobs.counter import CounterRepository
from web_image_optimizer.jobs.idempotency import (
    IdempotencyConflictError,
    IdempotencyRepository,
)
from web_image_optimizer.jobs.repository import JobConflictError, JobRepository, to_timestamp
from web_image_optimizer.jobs.session import SessionRepository
from web_image_optimizer.jobs.states import JobState


@pytest.fixture()
def redis_client() -> redis.Redis:
    client = redis.Redis(host="localhost", port=6379, db=15, decode_responses=True)
    try:
        client.ping()
    except redis.RedisError as exc:
        pytest.skip(f"Redis integration service unavailable: {exc}")
    client.flushdb()
    return client


def test_create_job_get_job_round_trips(redis_client: redis.Redis) -> None:
    repository = JobRepository(redis_client)

    job = repository.create_job("session-hash", "Hero Photo.JPG", 12345)
    reloaded = repository.get_job(job.job_id)

    assert reloaded is not None
    assert reloaded.job_id == job.job_id
    assert reloaded.state == JobState.UPLOADING
    assert reloaded.get("owner_session_hash") == "session-hash"
    assert reloaded.get("source_display_filename") == "Hero Photo.JPG"
    assert reloaded.get("synthetic_test_job") == "false"


def test_transition_wrong_from_state_fails_atomically(redis_client: redis.Redis) -> None:
    repository = JobRepository(redis_client)
    job = repository.create_job("session-hash", "image.jpg", 10)

    with pytest.raises(JobConflictError):
        repository.transition(job.job_id, JobState.ANALYZING, JobState.READY_FOR_CONFIGURATION)

    assert repository.get_job(job.job_id).state == JobState.UPLOADING  # type: ignore[union-attr]


def test_transition_publishes_job_event(redis_client: redis.Redis) -> None:
    repository = JobRepository(redis_client)
    job = repository.create_job("session-hash", "image.jpg", 10)
    pubsub = redis_client.pubsub(ignore_subscribe_messages=True)
    pubsub.subscribe(repository.job_events_channel(job.job_id))

    try:
        pubsub.get_message(timeout=1.0)
        repository.transition(job.job_id, JobState.UPLOADING, JobState.ANALYZING)
        message = None
        for _ in range(5):
            message = pubsub.get_message(timeout=0.2)
            if message is not None:
                break
    finally:
        pubsub.close()

    assert message is not None
    assert message["type"] == "message"
    payload = json.loads(message["data"])
    assert payload["job_id"] == job.job_id
    assert payload["state"] == "analyzing"


def test_finalize_completed_is_idempotent_and_increments_once(redis_client: redis.Redis) -> None:
    repository = JobRepository(redis_client)
    counter = CounterRepository(redis_client)
    job = repository.create_job("session-hash", "image.jpg", 10)
    repository.transition(job.job_id, JobState.UPLOADING, JobState.ANALYZING)
    repository.transition(job.job_id, JobState.ANALYZING, JobState.READY_FOR_CONFIGURATION)
    repository.transition(job.job_id, JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)
    repository.transition(job.job_id, JobState.QUEUED, JobState.PROCESSING)
    repository.transition(job.job_id, JobState.PROCESSING, JobState.PACKAGING)

    first = repository.finalize_completed(job.job_id, "manifest-ref", "package-ref")
    second = repository.finalize_completed(job.job_id, "manifest-ref", "package-ref")

    assert first.state == JobState.COMPLETED
    assert second.state == JobState.COMPLETED
    assert counter.get_count() == 1


def test_synthetic_test_job_does_not_increment_counter(redis_client: redis.Redis) -> None:
    repository = JobRepository(redis_client)
    counter = CounterRepository(redis_client)
    synthetic = repository.create_job("session-hash", "synthetic.jpg", 10, synthetic_test_job=True)
    repository.transition(synthetic.job_id, JobState.UPLOADING, JobState.FAILED)
    repository.transition(
        synthetic.job_id,
        JobState.FAILED,
        JobState.QUEUED,
        retry_authorized=True,
    )
    repository.transition(synthetic.job_id, JobState.QUEUED, JobState.PROCESSING)
    repository.transition(synthetic.job_id, JobState.PROCESSING, JobState.PACKAGING)
    repository.finalize_completed(synthetic.job_id, "manifest-ref", "package-ref")

    public = repository.public_create_job(
        "session-hash",
        "public.jpg",
        10,
        synthetic_test_job=True,
    )

    assert repository.get_job(synthetic.job_id).get("synthetic_test_job") == "true"  # type: ignore[union-attr]
    assert repository.get_job(public.job_id).get("synthetic_test_job") == "false"  # type: ignore[union-attr]
    assert counter.get_count() == 0


def test_session_create_validate_grant_and_revoke(redis_client: redis.Redis) -> None:
    sessions = SessionRepository(redis_client, secret="test-secret")
    session_id, session_hash = sessions.create_session()

    assert session_id not in "".join(str(key) for key in redis_client.scan_iter("*"))
    assert sessions.validate_session(session_hash)

    sessions.grant_job(session_hash, "job-1")
    assert sessions.has_grant(session_hash, "job-1")

    grant_ttl = redis_client.ttl(sessions.grant_key(session_hash))
    session_ttl = redis_client.ttl(sessions.session_key(session_hash))
    assert 0 < grant_ttl <= session_ttl

    sessions.revoke_job(session_hash, "job-1")
    assert not sessions.has_grant(session_hash, "job-1")


def test_idempotency_replay_and_conflict(redis_client: redis.Redis) -> None:
    repository = IdempotencyRepository(redis_client)

    assert repository.check_or_set("session", "create", "key", "fingerprint") == (False, None)
    repository.record_result("session", "create", "key", {"job_id": "job-1"})
    assert repository.check_or_set("session", "create", "key", "fingerprint") == (
        True,
        {"job_id": "job-1"},
    )

    with pytest.raises(IdempotencyConflictError):
        repository.check_or_set("session", "create", "key", "different")


def test_lease_lifecycle_and_stale_job_discovery(redis_client: redis.Redis) -> None:
    repository = JobRepository(redis_client)
    job = repository.create_job("session-hash", "image.jpg", 10)
    repository.transition(job.job_id, JobState.UPLOADING, JobState.ANALYZING)
    repository.transition(job.job_id, JobState.ANALYZING, JobState.READY_FOR_CONFIGURATION)
    repository.transition(job.job_id, JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)

    assert repository.acquire_lease(job.job_id, "attempt-1", 120)
    assert not repository.acquire_lease(job.job_id, "attempt-2", 120)
    assert repository.renew_lease(job.job_id, "attempt-1", 120)
    assert not repository.renew_lease(job.job_id, "attempt-2", 120)
    assert repository.release_lease(job.job_id, "attempt-1")

    repository.update_job(
        job.job_id,
        lease_expires_at=(datetime.now(UTC) - timedelta(seconds=1))
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z"),
    )
    assert repository.find_stale_nonterminal_jobs() == [job.job_id]


def test_expiration_and_cleanup_due_discovery(redis_client: redis.Redis) -> None:
    repository = JobRepository(redis_client)
    expired = repository.create_job("session", "expired.jpg", 1)
    cleanup = repository.create_job("session", "cleanup.jpg", 1)
    future = repository.create_job("session", "future.jpg", 1)

    now = datetime.now(UTC)
    repository.update_job(expired.job_id, expires_at=to_timestamp(now - timedelta(seconds=1)))
    repository.update_job(cleanup.job_id, cleanup_due_at=to_timestamp(now - timedelta(seconds=1)))
    repository.set_expiration(future.job_id, now + timedelta(hours=1))

    assert expired.job_id in repository.find_expired_jobs(now)
    assert cleanup.job_id in repository.find_cleanup_due(now)
    assert future.job_id not in repository.find_expired_jobs(now)
