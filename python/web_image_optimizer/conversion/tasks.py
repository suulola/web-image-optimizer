from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from tempfile import NamedTemporaryFile
from typing import Any, BinaryIO, Literal, cast
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from web_image_optimizer.codegen.packaging import PackagingError, package_manifest
from web_image_optimizer.config import Settings, get_settings
from web_image_optimizer.conversion.naming import output_filename
from web_image_optimizer.conversion.pipeline import EncodedImage, OutputFormat, ProcessingPipeline
from web_image_optimizer.jobs.repository import Job, JobConflictError, JobRepository, to_timestamp
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.manifests.builder import (
    MIME_TYPES,
    ManifestAsset,
    ManifestConfiguration,
    ManifestSource,
    build_manifest,
    calculate_progress,
    select_fallback_format,
)
from web_image_optimizer.storage.s3 import (
    S3StorageClient,
    manifest_key,
    output_key,
    quarantine_source_key,
)
from web_image_optimizer.worker import celery_app

FailureCategory = Literal[
    "conversion_configuration_invalid",
    "conversion_failed",
    "output_limit",
    "packaging_failed",
    "source_unreadable",
]

FORMAT_ORDER: tuple[OutputFormat, ...] = ("avif", "webp", "jpeg", "png")


class ConversionConfiguration(BaseModel):
    formats: list[OutputFormat]
    widths: list[int]
    quality: dict[str, int | str] = Field(default_factory=dict)
    jpeg_background: str | None = None
    confirmed_upscaled_widths: list[int] = Field(default_factory=list)
    image_role: str = "general_content"
    sizes: str | None = None
    asset_path: str = "/images/"
    alt_text: str = ""
    decorative: bool = False
    include_preload: bool = False
    code_targets: list[str] = Field(default_factory=list)

    @field_validator("formats")
    @classmethod
    def formats_must_be_unique(cls, value: list[OutputFormat]) -> list[OutputFormat]:
        if not value:
            raise ValueError("At least one output format is required")
        if len(set(value)) != len(value):
            raise ValueError("Output formats must be unique")
        return sorted(value, key=FORMAT_ORDER.index)

    @field_validator("widths")
    @classmethod
    def widths_must_be_positive_unique(cls, value: list[int]) -> list[int]:
        if not value:
            raise ValueError("At least one output width is required")
        if any(width < 1 for width in value):
            raise ValueError("Output widths must be positive")
        return sorted(set(value))


@dataclass(frozen=True)
class VerifiedOutput:
    asset: ManifestAsset
    encoded: EncodedImage


@celery_app.task(name="web_image_optimizer.conversion.run_conversion")  # type: ignore[untyped-decorator]
def run_conversion(job_id: str) -> str:
    return run_conversion_job(job_id)


def run_conversion_job(
    job_id: str,
    *,
    jobs: JobRepository | None = None,
    storage: S3StorageClient | None = None,
    settings: Settings | None = None,
) -> str:
    """Process all format x width combinations, build manifest, create ZIP, finalize job.

    Acquires a processing lease, generates every requested asset from the canonical
    source, verifies each output, enters packaging, creates the ZIP, and atomically
    sets completed state + increments the counter. Checks for cancellation between
    each asset. All-or-nothing: any encoder failure fails the entire job.
    """
    active_settings = settings or get_settings()
    repository = jobs or JobRepository()
    storage_client = storage or S3StorageClient()
    attempt_id = str(uuid4())

    job = repository.get_job(job_id)
    if job is None:
        return "missing"
    if job.state == JobState.PACKAGING:
        return "already_packaging"
    if job.state != JobState.QUEUED:
        return f"skipped_{job.state.value}"

    if not repository.acquire_lease(job_id, attempt_id, active_settings.conversion_lease_ttl_ms):
        return "lease_held"

    try:
        return _run_with_lease(
            job_id,
            attempt_id=attempt_id,
            jobs=repository,
            storage=storage_client,
            settings=active_settings,
        )
    finally:
        repository.release_lease(job_id, attempt_id)


def _run_with_lease(
    job_id: str,
    *,
    attempt_id: str,
    jobs: JobRepository,
    storage: S3StorageClient,
    settings: Settings,
) -> str:
    if jobs.is_cancellation_requested(job_id):
        _cancel_job(job_id, jobs=jobs, storage=storage)
        return "cancelled"

    job = jobs.get_job(job_id)
    if job is None:
        return "missing"

    try:
        configuration = load_conversion_configuration(job)
        validate_resource_limits(configuration, settings=settings)
    except ValueError as exc:
        _fail_job(
            job_id,
            jobs=jobs,
            storage=storage,
            category="conversion_configuration_invalid",
            detail=str(exc),
        )
        return "failed_conversion_configuration_invalid"

    try:
        jobs.transition(
            job_id,
            JobState.QUEUED,
            JobState.PROCESSING,
            progress_completed_units=0,
            progress_total_units=total_units(configuration),
            progress_percent=0,
        )
    except JobConflictError:
        return "state_conflict"

    try:
        return _process_outputs(
            job_id,
            configuration=configuration,
            attempt_id=attempt_id,
            jobs=jobs,
            storage=storage,
            settings=settings,
        )
    except ConversionFailure as exc:
        _fail_job(
            job_id,
            jobs=jobs,
            storage=storage,
            category=exc.category,
            detail=exc.detail,
        )
        return f"failed_{exc.category}"


@dataclass(frozen=True)
class ConversionFailure(Exception):
    category: FailureCategory
    detail: str


def _process_outputs(
    job_id: str,
    *,
    configuration: ConversionConfiguration,
    attempt_id: str,
    jobs: JobRepository,
    storage: S3StorageClient,
    settings: Settings,
) -> str:
    with NamedTemporaryFile(prefix=f"wio-conversion-{job_id}-", suffix=".source") as source_file:
        try:
            storage.download_fileobj(quarantine_source_key(job_id), cast(BinaryIO, source_file))
            source_file.flush()
            source_file.seek(0)
            pipeline = ProcessingPipeline()
            source_image = pipeline.load_from_file(source_file.name, access="random")
        except Exception as exc:
            raise ConversionFailure(
                "source_unreadable",
                "The uploaded source could not be decoded for conversion.",
            ) from exc

        job = jobs.get_job(job_id)
        if job is None:
            return "missing"
        source_summary = source_from_job(job)
        source_display_filename = job.get("source_display_filename", "image") or "image"
        configuration_hash = get_configuration_hash(job, configuration)

        completed = 0
        cumulative_bytes = 0
        verified_assets: list[ManifestAsset] = []

        for output_format in configuration.formats:
            for width in configuration.widths:
                if jobs.is_cancellation_requested(job_id):
                    _cancel_job(job_id, jobs=jobs, storage=storage)
                    return "cancelled"
                if not jobs.has_current_lease(job_id, attempt_id):
                    return "stale_lease"

                encoded = _encode_one(
                    pipeline,
                    source_image,
                    output_format,
                    width,
                    configuration,
                )
                if cumulative_bytes + len(encoded.data) > settings.max_generated_image_bytes:
                    raise ConversionFailure(
                        "output_limit",
                        "Generated image bytes would exceed the active service limit.",
                    )

                asset = _upload_and_verify_asset(
                    job_id,
                    configuration_hash=configuration_hash,
                    source_filename=source_display_filename,
                    requested_width=width,
                    output_format=output_format,
                    quality=configuration.quality.get(output_format),
                    encoded=encoded,
                    source_width=int(source_image.width),
                    storage=storage,
                )
                cumulative_bytes += asset["size_bytes"]
                verified_assets.append(asset)

                completed += 1
                progress = calculate_progress(completed, total_units(configuration))
                jobs.update_job(
                    job_id,
                    progress_completed_units=progress["completed_units"],
                    progress_total_units=progress["total_units"],
                    progress_percent=progress["percent"],
                    generated_image_bytes=cumulative_bytes,
                )

    if jobs.is_cancellation_requested(job_id):
        _cancel_job(job_id, jobs=jobs, storage=storage)
        return "cancelled"

    try:
        jobs.transition(job_id, JobState.PROCESSING, JobState.PACKAGING)
    except JobConflictError:
        storage.delete_prefix(f"jobs/{job_id}/outputs/")
        return "state_conflict"

    manifest = build_manifest(
        job_id=job_id,
        rule_version=str(job.get("rule_version", "1") or "1"),
        template_version=str(job.get("template_version", "1") or "1"),
        configuration_hash=configuration_hash,
        source=source_summary,
        configuration=manifest_configuration(configuration, source_summary),
        assets=verified_assets,
    )
    manifest_json = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    manifest_object_key = manifest_key(job_id)
    storage.upload_object(manifest_object_key, manifest_json, "application/json")
    if not storage.object_exists(manifest_object_key):
        raise ConversionFailure("conversion_failed", "Manifest draft upload could not be verified.")

    jobs.update_job(
        job_id,
        manifest_object_key=manifest_object_key,
        manifest_json=json.dumps(manifest, sort_keys=True, separators=(",", ":")),
        manifest_size_bytes=len(manifest_json),
    )

    try:
        package_result = package_manifest(manifest, storage=storage, settings=settings)
    except PackagingError as exc:
        category: FailureCategory = (
            "output_limit" if str(exc) == "output_limit" else "packaging_failed"
        )
        _fail_job(
            job_id,
            jobs=jobs,
            storage=storage,
            category=category,
            detail=str(exc),
        )
        return f"failed_{category}"

    manifest["package"] = {
        "filename": package_result.filename,
        "size_bytes": package_result.size_bytes,
        "storage_ref": package_result.storage_ref,
        "entries": package_result.entries,
    }
    final_manifest_json = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    storage.upload_object(manifest_object_key, final_manifest_json, "application/json")

    completed_job = jobs.finalize_completed(
        job_id,
        manifest_object_key,
        package_result.storage_ref,
    )
    manifest["completed_at"] = completed_job.get("completed_at")
    manifest["expires_at"] = completed_job.get("expires_at")
    completed_manifest_json = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    storage.upload_object(manifest_object_key, completed_manifest_json, "application/json")
    jobs.update_job(
        job_id,
        manifest_json=json.dumps(manifest, sort_keys=True, separators=(",", ":")),
        manifest_size_bytes=len(completed_manifest_json),
        package_size_bytes=package_result.size_bytes,
    )
    return "completed"


def load_conversion_configuration(job: Job) -> ConversionConfiguration:
    raw_config = job.get("validated_configuration_json")
    if raw_config is None:
        raise ValueError("Job is missing validated conversion configuration")
    try:
        return ConversionConfiguration.model_validate_json(raw_config)
    except Exception as exc:
        raise ValueError("Job has invalid validated conversion configuration") from exc


def validate_resource_limits(configuration: ConversionConfiguration, *, settings: Settings) -> None:
    if len(configuration.widths) > settings.max_output_widths:
        raise ValueError("Too many unique output widths requested")
    if total_units(configuration) > settings.max_variants:
        raise ValueError("Too many generated format-width variants requested")


def total_units(configuration: ConversionConfiguration) -> int:
    return len(configuration.formats) * len(configuration.widths)


def _encode_one(
    pipeline: ProcessingPipeline,
    source_image: Any,
    output_format: OutputFormat,
    requested_width: int,
    configuration: ConversionConfiguration,
) -> EncodedImage:
    target_width = requested_width
    try:
        working = (
            source_image
            if target_width == int(source_image.width)
            else pipeline.resize_to_width(source_image, target_width)
        )
        quality = configuration.quality.get(output_format)
        numeric_quality = quality if isinstance(quality, int) else None
        return pipeline.encode(
            working,
            output_format,
            quality=numeric_quality,
            jpeg_background=configuration.jpeg_background or "#ffffff",
        )
    except Exception as exc:
        raise ConversionFailure(
            "conversion_failed",
            f"Failed to generate {output_format} output at {requested_width}px.",
        ) from exc


def _upload_and_verify_asset(
    job_id: str,
    *,
    configuration_hash: str,
    source_filename: str,
    requested_width: int,
    output_format: OutputFormat,
    quality: int | str | None,
    encoded: EncodedImage,
    source_width: int,
    storage: S3StorageClient,
) -> ManifestAsset:
    asset_id = deterministic_asset_id(
        job_id,
        configuration_hash=configuration_hash,
        output_format=output_format,
        width=requested_width,
    )
    filename = output_filename(source_filename, requested_width, output_format)
    key = output_key(job_id, asset_id, filename)
    storage.upload_object(key, encoded.data, MIME_TYPES[output_format])
    verify_uploaded_asset(storage, key, encoded=encoded, expected_format=output_format)

    return {
        "asset_id": asset_id,
        "filename": filename,
        "format": output_format,
        "mime_type": MIME_TYPES[output_format],
        "width": encoded.width,
        "height": encoded.height,
        "size_bytes": len(encoded.data),
        "quality": "lossless" if output_format == "png" else quality,
        "transparency": "flattened" if encoded.transparency_flattened else "not_applicable",
        "upscaled": requested_width > source_width,
        "storage_ref": key,
    }


def verify_uploaded_asset(
    storage: S3StorageClient,
    key: str,
    *,
    encoded: EncodedImage,
    expected_format: OutputFormat,
) -> None:
    head = storage.head_object(key)
    if head["size"] < 1:
        raise ConversionFailure("conversion_failed", "Generated asset has zero bytes.")

    data = storage.download_object(key)
    try:
        image = ProcessingPipeline().load_from_buffer(data)
    except Exception as exc:
        raise ConversionFailure("conversion_failed", "Generated asset did not decode.") from exc

    if int(image.width) != encoded.width or int(image.height) != encoded.height:
        raise ConversionFailure("conversion_failed", "Generated asset dimensions did not verify.")
    if not _encoded_signature_matches(expected_format, data):
        raise ConversionFailure("conversion_failed", "Generated asset format did not verify.")


def deterministic_asset_id(
    job_id: str,
    *,
    configuration_hash: str,
    output_format: OutputFormat,
    width: int,
) -> str:
    identity = f"{job_id}:{configuration_hash}:{output_format}:{width}".encode()
    digest = hashlib.sha256(identity).hexdigest()
    return f"asset_{digest[:24]}"


def get_configuration_hash(job: Job, configuration: ConversionConfiguration) -> str:
    existing = job.get("configuration_hash")
    if existing:
        return existing
    canonical = json.dumps(configuration.model_dump(mode="json"), sort_keys=True).encode("utf-8")
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def source_from_job(job: Job) -> ManifestSource:
    analysis = json.loads(job.get("analysis_json", "{}") or "{}")
    source_size = int(job.get("source_size_bytes", job.get("declared_size", "0")) or "0")
    transparency = "none"
    if analysis.get("meaningful_transparency") is True:
        transparency = "meaningful"
    elif analysis.get("has_alpha") is True:
        transparency = "alpha"
    recommendations = json.loads(job.get("recommendations_json", "{}") or "{}")
    return ManifestSource(
        display_filename=job.get("source_display_filename", "image") or "image",
        source_format=str(analysis.get("source_format", "unknown")),
        size_bytes=source_size,
        width=int(analysis.get("source_width", 0)),
        height=int(analysis.get("source_height", 0)),
        transparency=cast(Literal["none", "alpha", "meaningful"], transparency),
        classification=str(recommendations.get("classification", "unknown")),
    )


def manifest_configuration(
    configuration: ConversionConfiguration,
    source: ManifestSource,
) -> ManifestConfiguration:
    fallback_format = select_fallback_format(
        configuration.formats,
        meaningful_transparency=source.transparency == "meaningful",
    )
    largest_width = max(configuration.widths)
    return ManifestConfiguration(
        formats=configuration.formats,
        widths=configuration.widths,
        quality=configuration.quality,
        image_role=configuration.image_role,
        sizes=configuration.sizes or f"(max-width: {largest_width}px) 100vw, {largest_width}px",
        fallback_format=fallback_format,
        asset_path=configuration.asset_path,
        alt_text=configuration.alt_text,
        decorative=configuration.decorative,
        preload=configuration.include_preload,
        code_targets=configuration.code_targets,
    )


def _cancel_job(job_id: str, *, jobs: JobRepository, storage: S3StorageClient) -> None:
    storage.delete_prefix(f"jobs/{job_id}/outputs/")
    storage.delete_object(manifest_key(job_id))
    job = jobs.get_job(job_id)
    if job is None:
        return
    if job.state not in {JobState.QUEUED, JobState.PROCESSING}:
        return
    try:
        jobs.transition(
            job_id,
            job.state,
            JobState.CANCELLED,
            cancelled_at=to_timestamp(datetime.now(UTC)),
            cleanup_due_at=to_timestamp(datetime.now(UTC)),
        )
    except JobConflictError:
        return


def _fail_job(
    job_id: str,
    *,
    jobs: JobRepository,
    storage: S3StorageClient,
    category: FailureCategory,
    detail: str,
) -> None:
    storage.delete_prefix(f"jobs/{job_id}/outputs/")
    storage.delete_object(manifest_key(job_id))
    job = jobs.get_job(job_id)
    if job is None or job.state not in {JobState.QUEUED, JobState.PROCESSING, JobState.PACKAGING}:
        return
    now = datetime.now(UTC)
    try:
        jobs.transition(
            job_id,
            job.state,
            JobState.FAILED,
            failure_category=category,
            failure_detail=detail,
            failure_retryable=False,
            failed_at=to_timestamp(now),
            cleanup_due_at=to_timestamp(now),
        )
    except JobConflictError:
        return


def _encoded_signature_matches(output_format: OutputFormat, data: bytes) -> bool:
    if output_format == "jpeg":
        return data.startswith(b"\xff\xd8")
    if output_format == "png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if output_format == "webp":
        return data.startswith(b"RIFF") and data[8:12] == b"WEBP"
    if output_format == "avif":
        return b"ftyp" in data[:16] and b"avif" in data[:32]
    return False
