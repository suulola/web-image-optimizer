from __future__ import annotations

import base64
from collections.abc import Iterator
from uuid import uuid4

import boto3
import pytest
import redis
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi.testclient import TestClient

from web_image_optimizer.api import tasks
from web_image_optimizer.api.app import app
from web_image_optimizer.api.dependencies import (
    get_idempotency_repository,
    get_job_repository,
    get_session_repository,
    get_settings_dependency,
    get_storage_client,
)
from web_image_optimizer.config import Settings
from web_image_optimizer.jobs.idempotency import IdempotencyRepository
from web_image_optimizer.jobs.repository import JobRepository
from web_image_optimizer.jobs.session import SessionRepository
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.storage.s3 import S3StorageClient, quarantine_source_key

SMALL_JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////"
    "2wBDAf//////////////////////////////////////////////////////////////////////////////////////wAARCAABAAEDASIAAhEBAxEB/8QAF"
    "QABAQAAAAAAAAAAAAAAAAAAAAX/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIQAxAAAAH/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oACAEBAAEF"
    "Aj//xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oACAEDAQE/AT//xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oACAECAQE/AT//xAAUEAEAAAAAAAAAAAAAAAAA"
    "AAAA/9oACAEBAAY/Al//xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oACAEBAAE/IV//2gAMAwEAAgADAAAAEP/EABQRAQAAAAAAAAAAAAAAAAAAABD/2g"
    "AIAQMBAT8QH//EABQRAQAAAAAAAAAAAAAAAAAAABD/2gAIAQIBAT8QH//EABQQAQAAAAAAAAAAAAAAAAAAABD/2gAIAQEAAT8QH//Z"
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
def storage_client() -> S3StorageClient:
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

    return S3StorageClient(boto3_client=boto3_client, bucket="web-image-optimizer")


@pytest.fixture()
def api_client(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestClient]:
    settings = Settings(max_upload_bytes=1024, cookie_secure=False)
    queued_jobs: list[str] = []

    app.dependency_overrides[get_settings_dependency] = lambda: settings
    app.dependency_overrides[get_job_repository] = lambda: JobRepository(redis_client)
    app.dependency_overrides[get_session_repository] = lambda: SessionRepository(
        redis_client,
        secret=settings.session_hash_secret,
    )
    app.dependency_overrides[get_idempotency_repository] = lambda: IdempotencyRepository(
        redis_client
    )
    app.dependency_overrides[get_storage_client] = lambda: storage_client
    monkeypatch.setattr(tasks, "enqueue_source_analysis", queued_jobs.append)

    with TestClient(app) as client:
        client.queued_jobs = queued_jobs  # type: ignore[attr-defined]
        yield client

    app.dependency_overrides.clear()


def test_create_session_sets_cookie_and_returns_expiration(api_client: TestClient) -> None:
    response = api_client.post("/api/v1/session")

    assert response.status_code == 201
    assert response.headers["cache-control"] == "no-store"
    assert "x-request-id" in response.headers
    assert "session_expires_at" in response.json()
    cookie = response.headers["set-cookie"]
    assert "wio_session=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "Max-Age=172800" in cookie


def test_get_config_returns_active_limits(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/config")

    assert response.status_code == 200
    body = response.json()
    assert body["api_version"] == "v1"
    assert body["limits"]["max_upload_bytes"] == 1024
    assert body["limits"]["max_width"] == 12_000
    assert body["supported_inputs"] == ["jpeg", "png", "webp"]
    assert body["supported_outputs"] == ["avif", "webp", "jpeg", "png"]


def test_create_job_and_upload_valid_jpeg_transitions_to_analyzing(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    api_client.post("/api/v1/session")
    created = _create_job(api_client)

    response = api_client.post(
        created["links"]["upload"],
        files={"file": ("source.jpg", SMALL_JPEG, "image/jpeg")},
    )

    assert response.status_code == 202
    assert response.json() == {"job_id": created["job_id"], "state": "analyzing"}
    assert api_client.queued_jobs == [created["job_id"]]  # type: ignore[attr-defined]

    job = JobRepository(redis_client).get_job(created["job_id"])
    assert job is not None
    assert job.state == JobState.ANALYZING
    assert job.get("source_size_bytes") == str(len(SMALL_JPEG))
    assert storage_client.object_exists(quarantine_source_key(created["job_id"]))

    storage_client.delete_object(quarantine_source_key(created["job_id"]))


def test_upload_exceeding_byte_limit_returns_413_without_retained_source(
    api_client: TestClient,
    storage_client: S3StorageClient,
) -> None:
    api_client.post("/api/v1/session")
    created = _create_job(api_client, declared_size_bytes=1025)

    response = api_client.post(
        created["links"]["upload"],
        files={"file": ("source.jpg", b"x" * 1025, "image/jpeg")},
    )

    assert response.status_code == 413
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "file_too_large"
    assert not storage_client.object_exists(quarantine_source_key(created["job_id"]))


def test_upload_to_nonexistent_job_returns_404(api_client: TestClient) -> None:
    api_client.post("/api/v1/session")

    response = api_client.post(
        f"/api/v1/jobs/{uuid4()}/source",
        files={"file": ("source.jpg", SMALL_JPEG, "image/jpeg")},
    )

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "job_not_found"


def test_upload_to_job_owned_by_different_session_returns_same_404(
    api_client: TestClient,
) -> None:
    api_client.post("/api/v1/session")
    created = _create_job(api_client)

    other_client = TestClient(app)
    other_client.post("/api/v1/session")
    response = other_client.post(
        created["links"]["upload"],
        files={"file": ("source.jpg", SMALL_JPEG, "image/jpeg")},
    )

    assert response.status_code == 404
    assert response.json()["code"] == "job_not_found"


def test_duplicate_upload_to_analyzing_job_returns_409(
    api_client: TestClient,
    storage_client: S3StorageClient,
) -> None:
    api_client.post("/api/v1/session")
    created = _create_job(api_client)
    first = api_client.post(
        created["links"]["upload"],
        files={"file": ("source.jpg", SMALL_JPEG, "image/jpeg")},
    )

    second = api_client.post(
        created["links"]["upload"],
        files={"file": ("source.jpg", SMALL_JPEG, "image/jpeg")},
    )

    assert first.status_code == 202
    assert second.status_code == 409
    assert second.json()["code"] == "job_state_conflict"

    storage_client.delete_object(quarantine_source_key(created["job_id"]))


def test_health_endpoints_report(api_client: TestClient) -> None:
    live = api_client.get("/health/live")
    ready = api_client.get("/health/ready")

    assert live.status_code == 200
    assert live.json() == {"status": "ok"}
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["checks"]["redis"] == "ok"
    assert ready.json()["checks"]["object_storage"] == "ok"


def _create_job(
    client: TestClient,
    *,
    declared_size_bytes: int | None = None,
) -> dict[str, object]:
    response = client.post(
        "/api/v1/jobs",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "display_filename": "source.jpg",
            "declared_size_bytes": declared_size_bytes or len(SMALL_JPEG),
            "declared_media_type": "image/jpeg",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["state"] == "uploading"
    assert body["links"]["upload"] == f"/api/v1/jobs/{body['job_id']}/source"
    return body
