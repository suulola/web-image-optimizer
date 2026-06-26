from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import boto3
import pytest
import redis
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi.testclient import TestClient

from web_image_optimizer.api.app import app
from web_image_optimizer.api.dependencies import (
    get_counter_repository,
    get_idempotency_repository,
    get_job_repository,
    get_session_repository,
    get_settings_dependency,
    get_storage_client,
)
from web_image_optimizer.config import Settings
from web_image_optimizer.jobs.cleanup import run_cleanup_once
from web_image_optimizer.jobs.counter import CounterRepository
from web_image_optimizer.jobs.idempotency import IdempotencyRepository
from web_image_optimizer.jobs.repository import JobRepository, to_timestamp
from web_image_optimizer.jobs.session import SessionRepository
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.storage.s3 import (
    S3StorageClient,
    manifest_key,
    preview_key,
    quarantine_source_key,
)


@pytest.fixture()
def redis_client() -> redis.Redis:
    client = redis.Redis(host="localhost", port=6379, db=15, decode_responses=True)
    try:
        client.ping()
    except redis.RedisError as exc:
        pytest.skip(f"Redis integration service unavailable: {exc}")
    client.flushdb()
    return client


@pytest.fixture()
def storage_client() -> Iterator[S3StorageClient]:
    boto3_client = boto3.client(
        "s3",
        endpoint_url="http://localhost:9000",
        region_name="us-east-1",
        aws_access_key_id="web-image-optimizer",
        aws_secret_access_key="local-development-only",
        config=Config(s3={"addressing_style": "path"}),
    )
    try:
        boto3_client.head_bucket(Bucket="web-image-optimizer")
    except (BotoCoreError, ClientError) as exc:
        pytest.skip(f"MinIO integration service unavailable: {exc}")

    storage = S3StorageClient(boto3_client=boto3_client, bucket="web-image-optimizer")
    yield storage
    storage.delete_prefix("quarantine/")
    storage.delete_prefix("jobs/")


@pytest.fixture()
def api_client(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> Iterator[TestClient]:
    settings = Settings(cookie_secure=False)
    app.dependency_overrides[get_settings_dependency] = lambda: settings
    app.dependency_overrides[get_job_repository] = lambda: JobRepository(redis_client)
    app.dependency_overrides[get_session_repository] = lambda: SessionRepository(
        redis_client,
        secret=settings.session_hash_secret,
    )
    app.dependency_overrides[get_idempotency_repository] = lambda: IdempotencyRepository(
        redis_client
    )
    app.dependency_overrides[get_counter_repository] = lambda: CounterRepository(redis_client)
    app.dependency_overrides[get_storage_client] = lambda: storage_client

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


def test_completed_job_cleanup_expires_status_deletes_artifacts_and_keeps_counter(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    counter = CounterRepository(redis_client)
    created = _create_public_completed_job(api_client, redis_client, storage_client)
    job_id = created["job_id"]
    repository.update_job(job_id, expires_at=to_timestamp(datetime.now(UTC) - timedelta(seconds=1)))

    summary = run_cleanup_once(jobs=repository, storage=storage_client, settings=Settings())

    assert summary.expired_completed == 1
    job = repository.get_job(job_id)
    assert job is not None
    assert job.state == JobState.EXPIRED
    assert set(job.fields) == {"schema_version", "job_id", "state", "expires_at"}
    assert not storage_client.object_exists(quarantine_source_key(job_id))
    assert not storage_client.object_exists(preview_key(job_id))
    assert not storage_client.object_exists(manifest_key(job_id))
    assert not storage_client.object_exists(f"jobs/{job_id}/outputs/jpeg-800/hero-800.jpg")
    assert not storage_client.object_exists(f"jobs/{job_id}/package/hero-image-pack.zip")
    assert counter.get_count() == 1

    status_response = api_client.get(f"/api/v1/jobs/{job_id}")
    download_response = api_client.post(
        f"/api/v1/jobs/{job_id}/downloads",
        json={"kind": "package"},
    )

    assert status_response.status_code == 200
    assert status_response.json() == {
        "job_id": job_id,
        "state": "expired",
        "ui_stage": "error",
        "polling": {
            "analyzing": 1.0,
            "queued": 1.5,
            "processing": 1.5,
            "packaging": 1.5,
            "network_failure_max_backoff": 10.0,
        },
        "message": "These files have expired and were automatically deleted.",
    }
    assert download_response.status_code == 404

    other_client = TestClient(app)
    other_client.post("/api/v1/session")
    assert other_client.get(f"/api/v1/jobs/{job_id}").status_code == 404


def test_failed_job_cleanup_deletes_artifacts_and_is_idempotent(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    job = repository.create_job("session", "failed.jpg", 10)
    storage_client.upload_object(quarantine_source_key(job.job_id), b"source", "image/jpeg")
    storage_client.upload_object(preview_key(job.job_id), b"preview", "image/webp")
    storage_client.upload_object(
        f"jobs/{job.job_id}/outputs/asset/file.webp",
        b"asset",
        "image/webp",
    )
    repository.transition(job.job_id, JobState.UPLOADING, JobState.FAILED)
    repository.update_job(
        job.job_id,
        preview_object_key=preview_key(job.job_id),
        cleanup_due_at=to_timestamp(datetime.now(UTC) - timedelta(seconds=1)),
    )

    first = run_cleanup_once(jobs=repository, storage=storage_client, settings=Settings())
    second = run_cleanup_once(jobs=repository, storage=storage_client, settings=Settings())

    assert first.terminal_cleaned == 1
    assert second.errors == []
    assert repository.get_job(job.job_id).state == JobState.EXPIRED  # type: ignore[union-attr]
    assert not storage_client.object_exists(quarantine_source_key(job.job_id))
    assert not storage_client.object_exists(preview_key(job.job_id))
    assert not storage_client.object_exists(f"jobs/{job.job_id}/outputs/asset/file.webp")


def test_abandoned_upload_cleanup_removes_tombstones_job(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    job = repository.create_job("session", "abandoned.jpg", 10)
    old = to_timestamp(datetime.now(UTC) - timedelta(minutes=31))
    repository.update_job(job.job_id, created_at=old)
    storage_client.upload_object(quarantine_source_key(job.job_id), b"partial", "image/jpeg")

    summary = run_cleanup_once(jobs=repository, storage=storage_client, settings=Settings())

    assert summary.abandoned_uploads == 1
    assert repository.get_job(job.job_id).state == JobState.EXPIRED  # type: ignore[union-attr]
    assert not storage_client.object_exists(quarantine_source_key(job.job_id))


def test_stale_processing_job_requeues_once(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent_tasks: list[tuple[str, list[str]]] = []
    monkeypatch.setattr(
        "web_image_optimizer.jobs.cleanup.celery_app.send_task",
        lambda name, args: sent_tasks.append((name, list(args))),
    )
    repository = JobRepository(redis_client)
    job = repository.create_job("session", "stale.jpg", 10)
    repository.transition(job.job_id, JobState.UPLOADING, JobState.ANALYZING)
    repository.transition(job.job_id, JobState.ANALYZING, JobState.READY_FOR_CONFIGURATION)
    repository.transition(job.job_id, JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)
    repository.transition(job.job_id, JobState.QUEUED, JobState.PROCESSING)
    repository.update_job(
        job.job_id,
        lease_expires_at=to_timestamp(datetime.now(UTC) - timedelta(seconds=1)),
    )

    summary = run_cleanup_once(
        jobs=repository,
        storage=storage_client,
        settings=Settings(max_processing_attempts=3),
    )

    assert summary.stale_requeued == 1
    assert repository.get_job(job.job_id).state == JobState.QUEUED  # type: ignore[union-attr]
    assert sent_tasks == [("web_image_optimizer.conversion.run_conversion", [job.job_id])]


def test_stats_images_processed_endpoint_and_counter_failure_isolated(
    api_client: TestClient,
    redis_client: redis.Redis,
) -> None:
    redis_client.set("stats:images_processed", 5000)

    response = api_client.get("/api/v1/stats/images-processed")

    assert response.status_code == 200
    assert response.json()["count"] == 5000
    assert "as_of" in response.json()

    class BrokenCounter:
        def get_count(self) -> int:
            raise redis.ConnectionError("counter unavailable")

    app.dependency_overrides[get_counter_repository] = lambda: BrokenCounter()

    failed = api_client.get("/api/v1/stats/images-processed")
    config = api_client.get("/api/v1/config")

    assert failed.status_code == 503
    assert failed.json()["code"] == "counter_unavailable"
    assert config.status_code == 200


def test_public_synthetic_flag_attempt_cannot_suppress_counter(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    api_client.post("/api/v1/session")
    response = api_client.post(
        "/api/v1/jobs",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "display_filename": "public.jpg",
            "declared_size_bytes": 10,
            "declared_media_type": "image/jpeg",
            "synthetic_test_job": True,
        },
    )
    assert response.status_code == 201
    job_id = response.json()["job_id"]

    _complete_job(redis_client, storage_client, job_id)

    assert CounterRepository(redis_client).get_count() == 1
    job = JobRepository(redis_client).get_job(job_id)
    assert job is not None
    assert job.get("synthetic_test_job") == "false"


def _create_public_completed_job(
    client: TestClient,
    redis_client: redis.Redis,
    storage: S3StorageClient,
) -> dict[str, str]:
    client.post("/api/v1/session")
    response = client.post(
        "/api/v1/jobs",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "display_filename": "source.jpg",
            "declared_size_bytes": 100,
            "declared_media_type": "image/jpeg",
        },
    )
    assert response.status_code == 201
    created = response.json()
    _complete_job(redis_client, storage, created["job_id"])
    return created


def _complete_job(redis_client: redis.Redis, storage: S3StorageClient, job_id: str) -> None:
    repository = JobRepository(redis_client)
    storage.upload_object(quarantine_source_key(job_id), b"source", "image/jpeg")
    storage.upload_object(preview_key(job_id), b"preview", "image/webp")
    storage.upload_object(f"jobs/{job_id}/outputs/jpeg-800/hero-800.jpg", b"asset", "image/jpeg")
    storage.upload_object(f"jobs/{job_id}/package/hero-image-pack.zip", b"zip", "application/zip")
    manifest = _manifest(job_id)
    storage.upload_object(manifest_key(job_id), json.dumps(manifest).encode(), "application/json")

    job = repository.get_job(job_id)
    assert job is not None
    if job.state == JobState.UPLOADING:
        repository.transition(job_id, JobState.UPLOADING, JobState.ANALYZING)
        repository.transition(job_id, JobState.ANALYZING, JobState.READY_FOR_CONFIGURATION)
    repository.update_job(job_id, preview_object_key=preview_key(job_id))
    repository.transition(job_id, JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)
    repository.transition(job_id, JobState.QUEUED, JobState.PROCESSING)
    repository.transition(job_id, JobState.PROCESSING, JobState.PACKAGING)
    repository.finalize_completed(
        job_id,
        manifest_key(job_id),
        f"jobs/{job_id}/package/hero-image-pack.zip",
    )
    completed = repository.get_job(job_id)
    assert completed is not None
    manifest["completed_at"] = completed.get("completed_at")
    manifest["expires_at"] = completed.get("expires_at")
    storage.upload_object(manifest_key(job_id), json.dumps(manifest).encode(), "application/json")


def _manifest(job_id: str) -> dict[str, object]:
    return {
        "manifest_version": 1,
        "job_id": job_id,
        "rule_version": "1",
        "template_version": "1",
        "configuration_hash": "sha256:test",
        "source": {
            "display_filename": "source.jpg",
            "format": "jpeg",
            "size_bytes": 100,
            "width": 800,
            "height": 533,
            "transparency": "none",
            "classification": "likely_photograph",
        },
        "configuration": {
            "formats": ["jpeg"],
            "widths": [800],
            "quality": {"jpeg": 80},
            "image_role": "hero_lcp",
            "sizes": "(max-width: 800px) 100vw, 800px",
            "fallback_format": "jpeg",
            "asset_path": "/images/",
            "alt_text": "",
            "decorative": False,
            "preload": False,
            "code_targets": ["html"],
        },
        "assets": [
            {
                "asset_id": "jpeg-800",
                "filename": "hero-800.jpg",
                "format": "jpeg",
                "mime_type": "image/jpeg",
                "width": 800,
                "height": 533,
                "size_bytes": 100,
                "quality": 80,
                "transparency": "not_applicable",
                "upscaled": False,
                "storage_ref": f"jobs/{job_id}/outputs/jpeg-800/hero-800.jpg",
            }
        ],
        "default_asset_id": "jpeg-800",
        "warnings": [],
        "package": {
            "filename": "hero-image-pack.zip",
            "size_bytes": 100,
            "storage_ref": f"jobs/{job_id}/package/hero-image-pack.zip",
            "entries": ["image-package/README.txt"],
        },
        "completed_at": None,
        "expires_at": None,
    }
