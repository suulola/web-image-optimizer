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

from web_image_optimizer.api import tasks
from web_image_optimizer.api.app import app
from web_image_optimizer.api.dependencies import (
    get_idempotency_repository,
    get_job_repository,
    get_session_repository,
    get_settings_dependency,
    get_storage_client,
)
from web_image_optimizer.api.routes.jobs import job_status_events
from web_image_optimizer.config import Settings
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
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestClient]:
    settings = Settings(cookie_secure=False, max_output_widths=8, max_variants=32)
    analysis_queue: list[str] = []
    conversion_queue: list[str] = []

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
    monkeypatch.setattr(tasks, "enqueue_source_analysis", analysis_queue.append)
    monkeypatch.setattr(tasks, "enqueue_conversion", conversion_queue.append)

    with TestClient(app) as client:
        client.analysis_queue = analysis_queue  # type: ignore[attr-defined]
        client.conversion_queue = conversion_queue  # type: ignore[attr-defined]
        yield client

    app.dependency_overrides.clear()


def test_ready_status_and_preview_stream(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    created = _create_ready_job(api_client, redis_client, storage_client)

    status_response = api_client.get(f"/api/v1/jobs/{created['job_id']}")
    preview_response = api_client.get(f"/api/v1/jobs/{created['job_id']}/preview")

    assert status_response.status_code == 200
    body = status_response.json()
    assert body["state"] == "ready_for_configuration"
    assert body["ui_stage"] == "configure"
    assert body["source"]["display_filename"] == "source.jpg"
    assert body["source"]["size_bytes"] == 100
    assert body["source"]["source_width"] == 800
    assert body["preview"]["href"] == f"/api/v1/jobs/{created['job_id']}/preview"
    assert "source_sha256" not in body
    assert preview_response.status_code == 200
    assert preview_response.headers["content-type"] == "image/webp"
    assert preview_response.content == b"preview-webp"


def test_submit_conversion_is_idempotent_and_queues_conversion(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    created = _create_ready_job(api_client, redis_client, storage_client)
    payload = _conversion_payload(widths=[400, 800])
    idempotency_key = str(uuid4())

    first = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/conversion",
        headers={"Idempotency-Key": idempotency_key},
        json=payload,
    )
    replay = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/conversion",
        headers={"Idempotency-Key": idempotency_key},
        json=payload,
    )
    conflict = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/conversion",
        headers={"Idempotency-Key": idempotency_key},
        json={**payload, "widths": [400]},
    )

    assert first.status_code == 202
    assert first.json()["variant_count"] == 6
    assert replay.status_code == 202
    assert replay.json() == first.json()
    assert conflict.status_code == 409
    assert api_client.conversion_queue == [created["job_id"]]  # type: ignore[attr-defined]

    status_response = api_client.get(f"/api/v1/jobs/{created['job_id']}")
    assert status_response.status_code == 200
    status_body = status_response.json()
    assert status_body["state"] == "queued"
    assert status_body["ui_stage"] == "process"
    assert status_body["source"]["display_filename"] == "source.jpg"
    assert status_body["preview"]["href"] == f"/api/v1/jobs/{created['job_id']}/preview"
    assert status_body["configuration"] == {
        "formats": ["avif", "webp", "jpeg"],
        "widths": [400, 800],
        "variant_count": 6,
    }

    job = JobRepository(redis_client).get_job(created["job_id"])
    assert job is not None
    assert job.state == JobState.QUEUED
    stored = json.loads(job.get("validated_configuration_json", "{}"))
    assert stored["formats"] == ["avif", "webp", "jpeg"]
    assert stored["asset_path"] == "/images/"


@pytest.mark.asyncio
async def test_job_events_stream_initial_status(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    created = _create_ready_job(api_client, redis_client, storage_client)
    response = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/conversion",
        headers={"Idempotency-Key": str(uuid4())},
        json=_conversion_payload(widths=[400]),
    )
    assert response.status_code == 202

    repository = JobRepository(redis_client)
    job = repository.get_job(created["job_id"])
    assert job is not None

    event_stream = job_status_events(
        _DisconnectedRequest(),
        created["job_id"],
        job,
        repository,
    )
    event = await anext(event_stream)
    await event_stream.aclose()

    assert event.event == "status"
    payload = event.data
    assert isinstance(payload, dict)
    assert payload["job_id"] == created["job_id"]
    assert payload["state"] == "queued"
    assert payload["ui_stage"] == "process"


class _DisconnectedRequest:
    async def is_disconnected(self) -> bool:
        return True


def test_submit_conversion_rejects_width_limits_and_variant_limits(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    created = _create_ready_job(api_client, redis_client, storage_client)

    response = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/conversion",
        headers={"Idempotency-Key": str(uuid4())},
        json=_conversion_payload(widths=list(range(100, 1000, 100))),
    )

    assert response.status_code == 422
    assert response.json()["field"] == "widths"

    created = _create_ready_job(api_client, redis_client, storage_client)
    response = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/conversion",
        headers={"Idempotency-Key": str(uuid4())},
        json=_conversion_payload(
            formats=["avif", "webp", "jpeg", "png"],
            widths=list(range(100, 1000, 100)),
        ),
    )

    assert response.status_code == 422
    assert response.json()["field"] in {"widths", "formats"}


def test_submit_conversion_requires_jpeg_background_for_transparent_source(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    created = _create_ready_job(
        api_client,
        redis_client,
        storage_client,
        analysis_overrides={"has_alpha": True, "meaningful_transparency": True},
    )

    response = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/conversion",
        headers={"Idempotency-Key": str(uuid4())},
        json=_conversion_payload(formats=["webp", "jpeg"], jpeg_background=None),
    )

    assert response.status_code == 422
    assert response.json()["field"] == "jpeg_background"


def test_cancel_queued_job_and_reject_packaging_cancel(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    queued = _create_ready_job(api_client, redis_client, storage_client)
    repository = JobRepository(redis_client)
    repository.transition(queued["job_id"], JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)

    cancelled = api_client.post(f"/api/v1/jobs/{queued['job_id']}/cancel")

    assert cancelled.status_code == 200
    assert cancelled.json()["state"] == "cancelled"

    packaging = _create_ready_job(api_client, redis_client, storage_client)
    repository.transition(packaging["job_id"], JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)
    repository.transition(packaging["job_id"], JobState.QUEUED, JobState.PROCESSING)
    repository.transition(packaging["job_id"], JobState.PROCESSING, JobState.PACKAGING)

    rejected = api_client.post(f"/api/v1/jobs/{packaging['job_id']}/cancel")

    assert rejected.status_code == 409
    assert rejected.json()["code"] == "packaging_underway"


def test_retry_failed_job_requeues_when_retryable(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    created = _create_ready_job(api_client, redis_client, storage_client)
    repository = JobRepository(redis_client)
    storage_client.upload_object(quarantine_source_key(created["job_id"]), b"source", "image/jpeg")
    repository.update_job(
        created["job_id"],
        validated_configuration_json=json.dumps(_conversion_payload()),
        configuration_hash="sha256:test",
    )
    repository.transition(created["job_id"], JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)
    repository.transition(
        created["job_id"],
        JobState.QUEUED,
        JobState.FAILED,
        failure_category="temporary_worker",
        failure_retryable=True,
    )

    response = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/retry",
        headers={"Idempotency-Key": str(uuid4())},
    )

    assert response.status_code == 202
    assert response.json()["state"] == "queued"
    assert api_client.conversion_queue == [created["job_id"]]  # type: ignore[attr-defined]


def test_manifest_code_and_downloads_for_completed_job_are_sanitized(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    created = _create_completed_job(api_client, redis_client, storage_client)

    manifest_response = api_client.get(f"/api/v1/jobs/{created['job_id']}/manifest")
    code_response = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/code",
        json={"asset_path": "/cdn/", "alt_text": "<script>x</script>"},
    )
    asset_download = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/downloads",
        json={"kind": "asset", "asset_id": "jpeg-800"},
    )
    package_download = api_client.post(
        f"/api/v1/jobs/{created['job_id']}/downloads",
        json={"kind": "package"},
    )

    assert manifest_response.status_code == 200
    manifest = manifest_response.json()
    assert "configuration_hash" not in manifest
    assert "storage_ref" not in manifest["assets"][0]
    assert "storage_ref" not in manifest["package"]
    assert code_response.status_code == 200
    assert "/cdn/hero-800.jpg" in code_response.json()["code"]["responsive-img.html"]
    assert "<script>" not in code_response.json()["code"]["responsive-img.html"]
    assert asset_download.status_code == 200
    assert asset_download.json()["filename"] == "hero-800.jpg"
    assert "Signature=" in asset_download.json()["url"]
    assert package_download.status_code == 200
    assert package_download.json()["filename"] == "hero-image-pack.zip"


def test_manifest_for_expired_job_returns_404(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    created = _create_completed_job(api_client, redis_client, storage_client)
    JobRepository(redis_client).update_job(
        created["job_id"],
        expires_at=to_timestamp(datetime.now(UTC) - timedelta(seconds=1)),
    )

    response = api_client.get(f"/api/v1/jobs/{created['job_id']}/manifest")
    status_response = api_client.get(f"/api/v1/jobs/{created['job_id']}")

    assert response.status_code == 404
    assert status_response.status_code == 200
    assert status_response.json()["state"] == "expired"


def test_download_for_another_session_returns_404(
    api_client: TestClient,
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    created = _create_completed_job(api_client, redis_client, storage_client)
    other_client = TestClient(app)
    other_client.post("/api/v1/session")

    response = other_client.post(
        f"/api/v1/jobs/{created['job_id']}/downloads",
        json={"kind": "package"},
    )

    assert response.status_code == 404
    assert response.json()["code"] == "job_not_found"


def _create_ready_job(
    client: TestClient,
    redis_client: redis.Redis,
    storage: S3StorageClient,
    *,
    analysis_overrides: dict[str, object] | None = None,
) -> dict[str, str]:
    created = _create_job(client)
    repository = JobRepository(redis_client)
    analysis = {
        "source_format": "jpeg",
        "source_width": 800,
        "source_height": 533,
        "aspect_ratio": 800 / 533,
        "has_alpha": False,
        "meaningful_transparency": False,
        "animated": False,
    }
    analysis.update(analysis_overrides or {})
    storage.upload_object(preview_key(created["job_id"]), b"preview-webp", "image/webp")
    repository.transition(created["job_id"], JobState.UPLOADING, JobState.ANALYZING)
    repository.update_job(
        created["job_id"],
        analysis_json=json.dumps(analysis),
        recommendations_json=json.dumps({"classification": "likely_photograph"}),
        preview_object_key=preview_key(created["job_id"]),
    )
    repository.transition(
        created["job_id"],
        JobState.ANALYZING,
        JobState.READY_FOR_CONFIGURATION,
    )
    return created


def _create_completed_job(
    client: TestClient,
    redis_client: redis.Redis,
    storage: S3StorageClient,
) -> dict[str, str]:
    created = _create_ready_job(client, redis_client, storage)
    repository = JobRepository(redis_client)
    job_id = created["job_id"]
    manifest = _manifest(job_id)
    storage.upload_object("jobs/job/outputs/jpeg-800/hero-800.jpg", b"asset", "image/jpeg")
    storage.upload_object("jobs/job/package/hero-image-pack.zip", b"zip", "application/zip")
    storage.upload_object(manifest_key(job_id), json.dumps(manifest).encode(), "application/json")
    repository.transition(job_id, JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)
    repository.transition(job_id, JobState.QUEUED, JobState.PROCESSING)
    repository.transition(job_id, JobState.PROCESSING, JobState.PACKAGING)
    repository.finalize_completed(
        job_id,
        manifest_key(job_id),
        "jobs/job/package/hero-image-pack.zip",
    )
    completed = repository.get_job(job_id)
    assert completed is not None
    manifest["completed_at"] = completed.get("completed_at")
    manifest["expires_at"] = completed.get("expires_at")
    storage.upload_object(manifest_key(job_id), json.dumps(manifest).encode(), "application/json")
    return created


def _create_job(client: TestClient) -> dict[str, str]:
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
    return response.json()


def _conversion_payload(
    *,
    formats: list[str] | None = None,
    widths: list[int] | None = None,
    jpeg_background: str | None = "#ffffff",
) -> dict[str, object]:
    return {
        "configuration_schema_version": 1,
        "formats": formats or ["avif", "webp", "jpeg"],
        "widths": widths or [400, 800],
        "quality": {"avif": 50, "webp": 75, "jpeg": 80},
        "jpeg_background": jpeg_background,
        "confirmed_upscaled_widths": [],
        "image_role": "hero_lcp",
        "sizes": "(max-width: 800px) 100vw, 800px",
        "asset_path": "/images/",
        "alt_text": "",
        "decorative": False,
        "include_preload": False,
        "code_targets": ["html", "react", "nextjs", "tailwind"],
    }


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
            "code_targets": ["html", "react", "nextjs", "tailwind"],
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
                "storage_ref": "jobs/job/outputs/jpeg-800/hero-800.jpg",
            }
        ],
        "default_asset_id": "jpeg-800",
        "warnings": [],
        "package": {
            "filename": "hero-image-pack.zip",
            "size_bytes": 100,
            "storage_ref": "jobs/job/package/hero-image-pack.zip",
            "entries": ["image-package/README.txt"],
        },
        "completed_at": None,
        "expires_at": None,
    }
