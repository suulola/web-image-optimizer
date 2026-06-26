from __future__ import annotations

import json
from collections.abc import Iterator
from io import BytesIO
from zipfile import ZipFile

import boto3
import pytest
import redis
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

try:
    import pyvips
except Exception as exc:  # pragma: no cover - host may not have native libvips
    pytest.skip(f"pyvips/libvips unavailable: {exc}", allow_module_level=True)

from web_image_optimizer.config import Settings
from web_image_optimizer.conversion.tasks import deterministic_asset_id, run_conversion_job
from web_image_optimizer.jobs.counter import CounterRepository
from web_image_optimizer.jobs.repository import JobRepository
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.storage.s3 import (
    S3StorageClient,
    manifest_key,
    output_key,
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


def test_jpeg_conversion_generates_assets_manifest_and_packaging_state(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    source = _rgb(2400, 1600).jpegsave_buffer(Q=90)
    config = {
        "formats": ["avif", "webp", "jpeg"],
        "widths": [400, 800],
        "quality": {"avif": 50, "webp": 75, "jpeg": 80},
        "image_role": "hero_lcp",
    }
    job_id = _create_queued_job(repository, storage_client, source, "Hero Photo.JPG", config)

    result = run_conversion_job(
        job_id,
        jobs=repository,
        storage=storage_client,
        settings=Settings(),
    )

    job = repository.get_job(job_id)
    assert result == "completed"
    assert job is not None
    assert job.state == JobState.COMPLETED
    assert job.get("progress_completed_units") == "6"
    assert job.get("progress_total_units") == "6"
    assert storage_client.object_exists(manifest_key(job_id))
    assert job.get("package_object_ref") is not None

    manifest = json.loads(storage_client.download_object(manifest_key(job_id)))
    assert len(manifest["assets"]) == 6
    assert manifest["configuration"]["fallback_format"] == "jpeg"
    assert manifest["default_asset_id"]
    assert manifest["package"]["filename"] == "hero-photo-image-pack.zip"
    assert "image-package/README.txt" in manifest["package"]["entries"]
    package_bytes = storage_client.download_object(manifest["package"]["storage_ref"])
    with ZipFile(BytesIO(package_bytes)) as archive:
        entries = archive.namelist()
        assert "image-package/README.txt" in entries
        assert "image-package/examples/picture.html" in entries
        assert "image-package/examples/responsive-img.html" in entries
        assert "image-package/examples/next-image.tsx" in entries
        assert "image-package/examples/preload.html" in entries
        assert len([entry for entry in entries if entry.startswith("image-package/images/")]) == 6
        assert all(not entry.endswith("Hero Photo.JPG") for entry in entries)

    for asset in manifest["assets"]:
        assert storage_client.object_exists(asset["storage_ref"])
        head = storage_client.head_object(asset["storage_ref"])
        assert head["size"] == asset["size_bytes"]
        assert asset["width"] in {400, 800}
        assert asset["height"] in {267, 533}


def test_transparent_png_jpeg_output_is_flattened(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    source = _rgba(32, 20, alpha=0).pngsave_buffer()
    config = {
        "formats": ["jpeg"],
        "widths": [16],
        "quality": {"jpeg": 80},
        "jpeg_background": "#ffffff",
    }
    job_id = _create_queued_job(
        repository,
        storage_client,
        source,
        "Transparent.png",
        config,
        source_format="png",
        meaningful_transparency=True,
        has_alpha=True,
        width=32,
        height=20,
    )

    run_conversion_job(job_id, jobs=repository, storage=storage_client, settings=Settings())

    manifest = json.loads(storage_client.download_object(manifest_key(job_id)))
    asset = manifest["assets"][0]
    data = storage_client.download_object(asset["storage_ref"])
    decoded = pyvips.Image.new_from_buffer(data, "")

    assert asset["format"] == "jpeg"
    assert asset["transparency"] == "flattened"
    assert not decoded.hasalpha()


def test_cancellation_before_processing_cancels_without_outputs(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    source = _rgb(100, 60).jpegsave_buffer(Q=90)
    config = {"formats": ["webp"], "widths": [50], "quality": {"webp": 75}}
    job_id = _create_queued_job(repository, storage_client, source, "cancel.jpg", config)
    repository.request_cancellation(job_id)

    result = run_conversion_job(
        job_id, jobs=repository, storage=storage_client, settings=Settings()
    )

    job = repository.get_job(job_id)
    assert result == "cancelled"
    assert job is not None
    assert job.state == JobState.CANCELLED
    asset_id = deterministic_asset_id(
        job_id,
        configuration_hash="sha256:test",
        output_format="webp",
        width=50,
    )
    assert not storage_client.object_exists(output_key(job_id, asset_id, "cancel-50.webp"))


def test_resource_limits_reject_too_many_widths_or_variants(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    source = _rgb(100, 60).jpegsave_buffer(Q=90)

    repository = JobRepository(redis_client)
    too_many_widths = _create_queued_job(
        repository,
        storage_client,
        source,
        "wide.jpg",
        {"formats": ["webp"], "widths": list(range(1, 10)), "quality": {"webp": 75}},
    )
    run_conversion_job(
        too_many_widths, jobs=repository, storage=storage_client, settings=Settings()
    )
    width_job = repository.get_job(too_many_widths)
    assert width_job is not None
    assert width_job.state == JobState.FAILED
    assert width_job.get("failure_category") == "conversion_configuration_invalid"

    repository = JobRepository(redis_client)
    too_many_variants = _create_queued_job(
        repository,
        storage_client,
        source,
        "variants.jpg",
        {
            "formats": ["avif", "webp", "jpeg", "png"],
            "widths": list(range(1, 10)),
            "quality": {"avif": 50, "webp": 75, "jpeg": 80},
        },
    )
    run_conversion_job(
        too_many_variants,
        jobs=repository,
        storage=storage_client,
        settings=Settings(max_output_widths=16, max_variants=32),
    )
    variant_job = repository.get_job(too_many_variants)
    assert variant_job is not None
    assert variant_job.state == JobState.FAILED
    assert variant_job.get("failure_category") == "conversion_configuration_invalid"


def test_generated_image_byte_limit_fails_without_manifest(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    source = _rgb(100, 60).jpegsave_buffer(Q=90)
    config = {"formats": ["webp"], "widths": [80], "quality": {"webp": 75}}
    job_id = _create_queued_job(repository, storage_client, source, "limit.jpg", config)

    result = run_conversion_job(
        job_id,
        jobs=repository,
        storage=storage_client,
        settings=Settings(max_generated_image_bytes=1),
    )

    job = repository.get_job(job_id)
    assert result == "failed_output_limit"
    assert job is not None
    assert job.state == JobState.FAILED
    assert job.get("failure_category") == "output_limit"
    assert not storage_client.object_exists(manifest_key(job_id))


def test_synthetic_job_completes_without_incrementing_counter(
    redis_client: redis.Redis,
    storage_client: S3StorageClient,
) -> None:
    repository = JobRepository(redis_client)
    counter = CounterRepository(redis_client)
    source = _rgb(100, 60).jpegsave_buffer(Q=90)
    config = {"formats": ["webp"], "widths": [50], "quality": {"webp": 75}}
    job_id = _create_queued_job(
        repository,
        storage_client,
        source,
        "synthetic.jpg",
        config,
        synthetic_test_job=True,
        width=100,
        height=60,
    )

    result = run_conversion_job(
        job_id,
        jobs=repository,
        storage=storage_client,
        settings=Settings(),
    )
    completed_job = repository.get_job(job_id)
    assert completed_job is not None
    package_ref = completed_job.get("package_object_ref")
    assert package_ref is not None
    second_finalize = repository.finalize_completed(
        job_id,
        manifest_key(job_id),
        package_ref,
    )

    assert result == "completed"
    assert second_finalize.state == JobState.COMPLETED
    assert counter.get_count() == 0


def _create_queued_job(
    repository: JobRepository,
    storage: S3StorageClient,
    source: bytes,
    filename: str,
    config: dict[str, object],
    *,
    source_format: str = "jpeg",
    meaningful_transparency: bool = False,
    has_alpha: bool = False,
    width: int = 2400,
    height: int = 1600,
    synthetic_test_job: bool = False,
) -> str:
    job = repository.create_job(
        "session-hash",
        filename,
        len(source),
        synthetic_test_job=synthetic_test_job,
    )
    storage.upload_object(quarantine_source_key(job.job_id), source, "application/octet-stream")
    repository.transition(job.job_id, JobState.UPLOADING, JobState.ANALYZING)
    repository.update_job(
        job.job_id,
        source_size_bytes=len(source),
        analysis_json=json.dumps(
            {
                "source_format": source_format,
                "source_width": width,
                "source_height": height,
                "has_alpha": has_alpha,
                "meaningful_transparency": meaningful_transparency,
            }
        ),
        recommendations_json=json.dumps({"classification": "likely_photograph"}),
        validated_configuration_json=json.dumps(config),
        configuration_hash="sha256:test",
    )
    repository.transition(job.job_id, JobState.ANALYZING, JobState.READY_FOR_CONFIGURATION)
    repository.transition(job.job_id, JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)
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
