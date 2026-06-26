from __future__ import annotations

import json
from collections.abc import Iterator

import boto3
import pytest
import redis
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

try:
    import pyvips
except Exception as exc:  # pragma: no cover - host may not have native libvips
    pytest.skip(f"pyvips/libvips unavailable: {exc}", allow_module_level=True)

from web_image_optimizer.analysis.tasks import analyze_source_job
from web_image_optimizer.config import Settings
from web_image_optimizer.jobs.repository import JobRepository
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.storage.s3 import S3StorageClient, preview_key, quarantine_source_key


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
    storage.delete_prefix("quarantine/test-")
    storage.delete_prefix("jobs/test-")


def test_valid_jpeg_analysis_reaches_ready_with_preview(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    source = _rgb(2400, 1600).jpegsave_buffer(Q=90)
    repository = JobRepository(redis_client)
    job_id = _create_analyzing_job(repository, storage_client, source, "source.jpg")

    result = analyze_source_job(
        job_id,
        jobs=repository,
        storage=storage_client,
        settings=Settings(max_pixels=80_000_000),
    )

    job = repository.get_job(job_id)
    assert result == "ready_for_configuration"
    assert job is not None
    assert job.state == JobState.READY_FOR_CONFIGURATION

    analysis = json.loads(job.get("analysis_json", "{}"))
    recommendations = json.loads(job.get("recommendations_json", "{}"))

    assert analysis["source_format"] == "jpeg"
    assert analysis["source_width"] == 2400
    assert analysis["source_height"] == 1600
    assert analysis["meaningful_transparency"] is False
    assert recommendations["classification"] == "likely_photograph"
    assert recommendations["formats"] == ["avif", "webp", "jpeg"]
    assert recommendations["widths"] == [400, 800, 1200, 1600, 2400]
    assert storage_client.object_exists(preview_key(job_id))
    assert storage_client.head_object(preview_key(job_id))["content_type"] == "image/webp"


def test_transparent_png_recommends_transparency_preserving_formats(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    source = _rgba(850, 500, alpha=128).pngsave_buffer()
    repository = JobRepository(redis_client)
    job_id = _create_analyzing_job(repository, storage_client, source, "transparent.png")

    analyze_source_job(job_id, jobs=repository, storage=storage_client, settings=Settings())

    job = repository.get_job(job_id)
    assert job is not None
    recommendations = json.loads(job.get("recommendations_json", "{}"))

    assert recommendations["classification"] == "unknown"
    assert recommendations["formats"] == ["avif", "webp", "png"]
    assert recommendations["widths"] == [400, 850]


def test_corrupt_file_fails_with_source_unreadable(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    job_id = _create_analyzing_job(repository, storage_client, b"not an image", "bad.jpg")

    result = analyze_source_job(
        job_id,
        jobs=repository,
        storage=storage_client,
        settings=Settings(),
    )

    job = repository.get_job(job_id)
    assert result == "failed_source_unreadable"
    assert job is not None
    assert job.state == JobState.FAILED
    assert job.get("failure_category") == "source_unreadable"
    assert job.get("cleanup_due_at") is not None


def test_animated_gif_and_webp_fail_with_animated_image(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)

    gif_job_id = _create_analyzing_job(
        repository,
        storage_client,
        _animated_gif_bytes(),
        "animated.gif",
    )
    webp_job_id = _create_analyzing_job(
        repository,
        storage_client,
        _animated_webp_header(),
        "animated.webp",
    )

    analyze_source_job(gif_job_id, jobs=repository, storage=storage_client, settings=Settings())
    analyze_source_job(webp_job_id, jobs=repository, storage=storage_client, settings=Settings())

    gif_job = repository.get_job(gif_job_id)
    webp_job = repository.get_job(webp_job_id)
    assert gif_job is not None
    assert webp_job is not None
    assert gif_job.state == JobState.FAILED
    assert webp_job.state == JobState.FAILED
    assert gif_job.get("failure_category") == "animated_image"
    assert webp_job.get("failure_category") == "animated_image"


def test_static_gif_fails_with_unsupported_format(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    job_id = _create_analyzing_job(repository, storage_client, _static_gif_bytes(), "static.gif")

    analyze_source_job(job_id, jobs=repository, storage=storage_client, settings=Settings())

    job = repository.get_job(job_id)
    assert job is not None
    assert job.state == JobState.FAILED
    assert job.get("failure_category") == "unsupported_format"


def _create_analyzing_job(
    repository: JobRepository,
    storage: S3StorageClient,
    source: bytes,
    filename: str,
) -> str:
    job = repository.create_job("session-hash", filename, len(source))
    storage.upload_object(quarantine_source_key(job.job_id), source, "application/octet-stream")
    repository.transition(
        job.job_id,
        JobState.UPLOADING,
        JobState.ANALYZING,
        source_object_key=quarantine_source_key(job.job_id),
        source_size_bytes=len(source),
    )
    return job.job_id


def _rgb(width: int, height: int) -> pyvips.Image:
    return (
        pyvips.Image.black(width, height).new_from_image([90, 120, 150]).copy(interpretation="srgb")
    )


def _rgba(width: int, height: int, *, alpha: int) -> pyvips.Image:
    return (
        pyvips.Image.black(width, height)
        .new_from_image([20, 120, 200, alpha])
        .copy(interpretation="srgb")
    )


def _static_gif_bytes() -> bytes:
    return (
        b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff"
        b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
    )


def _animated_gif_bytes() -> bytes:
    return (
        b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff"
        b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00"
        b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00"
        b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
    )


def _animated_webp_header() -> bytes:
    payload = bytearray(b"RIFF\x1e\x00\x00\x00WEBPVP8X")
    payload.extend(b"\x0a\x00\x00\x00")
    payload.extend(b"\x02\x00\x00\x00")
    payload.extend(b"\x01\x00\x00\x01\x00\x00")
    return bytes(payload)
