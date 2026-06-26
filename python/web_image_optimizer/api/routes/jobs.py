from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime, timedelta
from io import BytesIO
from tempfile import SpooledTemporaryFile
from typing import Annotated, Any, BinaryIO, Literal, cast

from fastapi import APIRouter, Depends, File, Header, UploadFile, status
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator

from web_image_optimizer.api import tasks
from web_image_optimizer.api.dependencies import (
    get_idempotency_repository,
    get_job_authorized,
    get_job_repository,
    get_session_hash,
    get_session_repository,
    get_settings_dependency,
    get_storage_client,
)
from web_image_optimizer.api.errors import ProblemException
from web_image_optimizer.codegen.generator import CodeTarget, generate_code
from web_image_optimizer.config import Settings
from web_image_optimizer.conversion.pipeline import OutputFormat
from web_image_optimizer.jobs.idempotency import (
    IdempotencyConflictError,
    IdempotencyRepository,
)
from web_image_optimizer.jobs.repository import Job, JobConflictError, JobRepository, to_timestamp
from web_image_optimizer.jobs.session import SessionRepository
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.manifests.builder import FORMAT_ORDER
from web_image_optimizer.storage.s3 import (
    S3StorageClient,
    preview_key,
    quarantine_source_key,
)

router = APIRouter()
UPLOAD_CHUNK_SIZE = 1024 * 1024
SIGNED_DOWNLOAD_TTL_SECONDS = 300
POLLING_INTERVALS_SECONDS = {
    "analyzing": 1.0,
    "queued": 1.5,
    "processing": 1.5,
    "packaging": 1.5,
    "network_failure_max_backoff": 10.0,
}
SUPPORTED_OUTPUT_FORMATS: tuple[OutputFormat, ...] = ("avif", "webp", "jpeg", "png")
SUPPORTED_IMAGE_ROLES = {"hero_lcp", "above_fold", "below_fold", "logo_icon"}
PUBLIC_CODE_TARGETS = {"html", "react", "nextjs", "tailwind"}
HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


class CreateJobRequest(BaseModel):
    display_filename: str = Field(min_length=1, max_length=255)
    declared_size_bytes: int = Field(ge=0)
    declared_media_type: str = Field(min_length=1, max_length=255)


class SubmitConversionRequest(BaseModel):
    configuration_schema_version: int = Field(ge=1)
    formats: list[OutputFormat]
    widths: list[int]
    quality: dict[str, int] = Field(default_factory=dict)
    jpeg_background: str | None = None
    confirmed_upscaled_widths: list[int] = Field(default_factory=list)
    image_role: str
    sizes: str | None = Field(default=None, max_length=512)
    asset_path: str = Field(default="/images/", min_length=1, max_length=256)
    alt_text: str = Field(default="", max_length=500)
    decorative: bool = False
    include_preload: bool = False
    code_targets: list[str] = Field(default_factory=lambda: ["html", "react", "nextjs", "tailwind"])

    @field_validator("formats")
    @classmethod
    def formats_must_be_supported(cls, value: list[OutputFormat]) -> list[OutputFormat]:
        if not value:
            raise ValueError("At least one output format is required")
        return value

    @field_validator("widths")
    @classmethod
    def widths_must_be_positive(cls, value: list[int]) -> list[int]:
        if not value:
            raise ValueError("At least one output width is required")
        if any(width < 1 for width in value):
            raise ValueError("Output widths must be positive integers")
        return value

    @field_validator("image_role")
    @classmethod
    def image_role_must_be_supported(cls, value: str) -> str:
        if value not in SUPPORTED_IMAGE_ROLES:
            raise ValueError("Unsupported image role")
        return value

    @field_validator("code_targets")
    @classmethod
    def code_targets_must_be_supported(cls, value: list[str]) -> list[str]:
        unsupported = sorted(set(value) - PUBLIC_CODE_TARGETS)
        if unsupported:
            raise ValueError(f"Unsupported code target: {unsupported[0]}")
        return value


class CodePreviewRequest(BaseModel):
    asset_path: str = Field(default="/images/", min_length=1, max_length=256)
    alt_text: str = Field(default="", max_length=500)
    decorative: bool = False
    sizes: str | None = Field(default=None, max_length=512)


class DownloadRequest(BaseModel):
    kind: Literal["asset", "package"]
    asset_id: str | None = Field(default=None, max_length=128)


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_job(
    request_body: CreateJobRequest,
    session_hash: Annotated[str, Depends(get_session_hash)],
    settings: Annotated[Settings, Depends(get_settings_dependency)],
    jobs: Annotated[JobRepository, Depends(get_job_repository)],
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
    idempotency: Annotated[IdempotencyRepository, Depends(get_idempotency_repository)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> JSONResponse:
    if not idempotency_key:
        raise ProblemException(
            status_code=400,
            code="idempotency_key_required",
            title="Idempotency key required",
            detail="Create-job requests require an Idempotency-Key header.",
        )

    fingerprint = _fingerprint(request_body)
    try:
        replay, result = idempotency.check_or_set(
            session_hash,
            "create_job",
            idempotency_key,
            fingerprint,
        )
    except IdempotencyConflictError as exc:
        raise ProblemException(
            status_code=409,
            code="idempotency_conflict",
            title="Idempotency key conflict",
            detail="This Idempotency-Key was already used with different job creation input.",
        ) from exc

    if replay and result is not None:
        return JSONResponse(result, status_code=status.HTTP_201_CREATED)

    job = jobs.public_create_job(
        session_hash,
        request_body.display_filename,
        request_body.declared_size_bytes,
    )
    upload_expires_at = datetime.now(UTC) + timedelta(seconds=settings.upload_reservation_seconds)
    jobs.update_job(
        job.job_id,
        declared_media_type=request_body.declared_media_type,
        upload_expires_at=to_timestamp(upload_expires_at),
    )
    jobs.set_expiration(job.job_id, upload_expires_at)
    sessions.grant_job(session_hash, job.job_id)

    result = {
        "job_id": job.job_id,
        "state": JobState.UPLOADING.value,
        "upload_expires_at": to_timestamp(upload_expires_at),
        "links": {
            "upload": f"/api/v1/jobs/{job.job_id}/source",
            "status": f"/api/v1/jobs/{job.job_id}",
        },
    }
    idempotency.record_result(session_hash, "create_job", idempotency_key, result)
    return JSONResponse(result, status_code=status.HTTP_201_CREATED)


@router.post("/jobs/{job_id}/source", status_code=status.HTTP_202_ACCEPTED)
async def upload_source(
    job_id: str,
    job: Annotated[Job, Depends(get_job_authorized)],
    settings: Annotated[Settings, Depends(get_settings_dependency)],
    jobs: Annotated[JobRepository, Depends(get_job_repository)],
    storage: Annotated[S3StorageClient, Depends(get_storage_client)],
    file: Annotated[UploadFile, File()],
) -> dict[str, str]:
    if job.state != JobState.UPLOADING:
        raise ProblemException(
            status_code=409,
            code="job_state_conflict",
            title="Job state conflict",
            detail="The source can only be uploaded while the job is in the uploading state.",
        )

    byte_count, digest = await _copy_upload_to_quarantine(
        file,
        storage,
        quarantine_source_key(job_id),
        settings,
    )

    try:
        jobs.transition(
            job_id,
            JobState.UPLOADING,
            JobState.ANALYZING,
            source_object_key=quarantine_source_key(job_id),
            source_size_bytes=byte_count,
            source_sha256=digest,
            source_uploaded_at=to_timestamp(datetime.now(UTC)),
        )
    except JobConflictError as exc:
        storage.delete_object(quarantine_source_key(job_id))
        raise ProblemException(
            status_code=409,
            code="job_state_conflict",
            title="Job state conflict",
            detail="The job state changed before the source upload could be committed.",
        ) from exc

    tasks.enqueue_source_analysis(job_id)
    return {"job_id": job_id, "state": JobState.ANALYZING.value}


@router.get("/jobs/{job_id}")
def get_job_status(job_id: str, job: Annotated[Job, Depends(get_job_authorized)]) -> dict[str, Any]:
    return _status_response(job_id, job)


@router.get("/jobs/{job_id}/preview")
def stream_preview(
    job_id: str,
    job: Annotated[Job, Depends(get_job_authorized)],
    storage: Annotated[S3StorageClient, Depends(get_storage_client)],
) -> StreamingResponse:
    _ensure_not_expired(job)
    preview_object_key = job.get("preview_object_key") or preview_key(job_id)
    if not storage.object_exists(preview_object_key):
        raise _not_found()
    return StreamingResponse(
        BytesIO(storage.download_object(preview_object_key)),
        media_type="image/webp",
        headers={"Cache-Control": "private, max-age=300"},
    )


@router.post("/jobs/{job_id}/conversion", status_code=status.HTTP_202_ACCEPTED)
def submit_conversion(
    job_id: str,
    request_body: SubmitConversionRequest,
    session_hash: Annotated[str, Depends(get_session_hash)],
    job: Annotated[Job, Depends(get_job_authorized)],
    settings: Annotated[Settings, Depends(get_settings_dependency)],
    jobs: Annotated[JobRepository, Depends(get_job_repository)],
    idempotency: Annotated[IdempotencyRepository, Depends(get_idempotency_repository)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> JSONResponse:
    if not idempotency_key:
        raise ProblemException(
            status_code=400,
            code="idempotency_key_required",
            title="Idempotency key required",
            detail="Conversion submission requires an Idempotency-Key header.",
        )

    validated = _validated_conversion_payload(request_body, job, settings)
    fingerprint = _fingerprint_payload({"job_id": job_id, **validated})
    try:
        replay, result = idempotency.check_or_set(
            session_hash,
            f"submit_conversion:{job_id}",
            idempotency_key,
            fingerprint,
        )
    except IdempotencyConflictError as exc:
        raise ProblemException(
            status_code=409,
            code="idempotency_conflict",
            title="Idempotency key conflict",
            detail="This Idempotency-Key was already used with different conversion input.",
        ) from exc

    if replay and result is not None:
        return JSONResponse(result, status_code=status.HTTP_202_ACCEPTED)
    if job.state != JobState.READY_FOR_CONFIGURATION:
        raise ProblemException(
            status_code=409,
            code="job_state_conflict",
            title="Job state conflict",
            detail="Conversion can only be submitted after source analysis completes.",
        )

    try:
        jobs.update_job(
            job_id,
            validated_configuration_json=json.dumps(
                validated,
                sort_keys=True,
                separators=(",", ":"),
            ),
            configuration_hash="sha256:" + fingerprint,
        )
        jobs.transition(job_id, JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)
    except JobConflictError as exc:
        raise ProblemException(
            status_code=409,
            code="job_state_conflict",
            title="Job state conflict",
            detail="The job state changed before conversion could be queued.",
        ) from exc

    tasks.enqueue_conversion(job_id)
    result = {
        "job_id": job_id,
        "state": JobState.QUEUED.value,
        "variant_count": len(validated["formats"]) * len(validated["widths"]),
    }
    idempotency.record_result(session_hash, f"submit_conversion:{job_id}", idempotency_key, result)
    return JSONResponse(result, status_code=status.HTTP_202_ACCEPTED)


@router.post("/jobs/{job_id}/cancel")
def cancel_job(
    job_id: str,
    job: Annotated[Job, Depends(get_job_authorized)],
    jobs: Annotated[JobRepository, Depends(get_job_repository)],
) -> dict[str, Any]:
    _ensure_not_expired(job)
    if job.state == JobState.PACKAGING:
        raise ProblemException(
            status_code=409,
            code="packaging_underway",
            title="Packaging is already underway",
            detail="Packaging is already underway.",
        )
    if job.state not in {
        JobState.UPLOADING,
        JobState.ANALYZING,
        JobState.READY_FOR_CONFIGURATION,
        JobState.QUEUED,
        JobState.PROCESSING,
    }:
        raise ProblemException(
            status_code=409,
            code="job_state_conflict",
            title="Job state conflict",
            detail="This job can no longer be cancelled.",
        )

    jobs.request_cancellation(job_id)
    active_job = jobs.get_job(job_id) or job
    if active_job.state in {
        JobState.UPLOADING,
        JobState.READY_FOR_CONFIGURATION,
        JobState.QUEUED,
    }:
        try:
            active_job = jobs.transition(
                job_id,
                active_job.state,
                JobState.CANCELLED,
                cancelled_at=to_timestamp(datetime.now(UTC)),
            )
        except JobConflictError:
            active_job = jobs.get_job(job_id) or job
    return {
        "job_id": job_id,
        "state": active_job.state.value,
        "cancellation_requested": True,
    }


@router.post("/jobs/{job_id}/retry", status_code=status.HTTP_202_ACCEPTED)
def retry_job(
    job_id: str,
    session_hash: Annotated[str, Depends(get_session_hash)],
    job: Annotated[Job, Depends(get_job_authorized)],
    jobs: Annotated[JobRepository, Depends(get_job_repository)],
    storage: Annotated[S3StorageClient, Depends(get_storage_client)],
    idempotency: Annotated[IdempotencyRepository, Depends(get_idempotency_repository)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> JSONResponse:
    if not idempotency_key:
        raise ProblemException(
            status_code=400,
            code="idempotency_key_required",
            title="Idempotency key required",
            detail="Retry requests require an Idempotency-Key header.",
        )
    _ensure_not_expired(job)
    if (
        job.state != JobState.FAILED
        or job.get("failure_retryable", "false") != "true"
        or not job.get("validated_configuration_json")
    ):
        raise ProblemException(
            status_code=409,
            code="job_state_conflict",
            title="Job state conflict",
            detail="This failed job is not retryable.",
        )
    if not storage.object_exists(quarantine_source_key(job_id)):
        raise _not_found()
    attempt_count = int(job.get("attempt_count", "0") or "0")
    if attempt_count >= 3:
        raise ProblemException(
            status_code=409,
            code="retry_budget_exhausted",
            title="Retry budget exhausted",
            detail="This job has reached its retry limit.",
        )

    fingerprint = _fingerprint_payload(
        {
            "job_id": job_id,
            "configuration_hash": job.get("configuration_hash", ""),
            "attempt_count": attempt_count,
        }
    )
    try:
        replay, result = idempotency.check_or_set(
            session_hash,
            f"retry_job:{job_id}",
            idempotency_key,
            fingerprint,
        )
    except IdempotencyConflictError as exc:
        raise ProblemException(
            status_code=409,
            code="idempotency_conflict",
            title="Idempotency key conflict",
            detail="This Idempotency-Key was already used with different retry input.",
        ) from exc
    if replay and result is not None:
        return JSONResponse(result, status_code=status.HTTP_202_ACCEPTED)

    try:
        jobs.transition(job_id, JobState.FAILED, JobState.QUEUED, retry_authorized=True)
    except JobConflictError as exc:
        raise ProblemException(
            status_code=409,
            code="job_state_conflict",
            title="Job state conflict",
            detail="The job state changed before retry could be queued.",
        ) from exc

    tasks.enqueue_conversion(job_id)
    result = {"job_id": job_id, "state": JobState.QUEUED.value}
    idempotency.record_result(session_hash, f"retry_job:{job_id}", idempotency_key, result)
    return JSONResponse(result, status_code=status.HTTP_202_ACCEPTED)


@router.get("/jobs/{job_id}/manifest")
def get_manifest(
    job: Annotated[Job, Depends(get_job_authorized)],
    storage: Annotated[S3StorageClient, Depends(get_storage_client)],
) -> dict[str, Any]:
    _ensure_completed_and_available(job)
    manifest_ref = job.get("manifest_object_ref") or ""
    if not manifest_ref:
        raise _not_found()
    return _public_manifest(json.loads(storage.download_object(manifest_ref)))


@router.post("/jobs/{job_id}/code")
def preview_code(
    request_body: CodePreviewRequest,
    job: Annotated[Job, Depends(get_job_authorized)],
    storage: Annotated[S3StorageClient, Depends(get_storage_client)],
) -> dict[str, Any]:
    _ensure_completed_and_available(job)
    manifest_ref = job.get("manifest_object_ref") or ""
    if not manifest_ref:
        raise _not_found()
    manifest = json.loads(storage.download_object(manifest_ref))
    code = generate_code(
        manifest,
        {
            "asset_path_prefix": request_body.asset_path,
            "alt_text": request_body.alt_text,
            "decorative": request_body.decorative,
            "sizes": request_body.sizes or manifest["configuration"]["sizes"],
        },
    )
    return {"job_id": job.job_id, "code": code}


@router.post("/jobs/{job_id}/downloads")
def request_download(
    request_body: DownloadRequest,
    job: Annotated[Job, Depends(get_job_authorized)],
    storage: Annotated[S3StorageClient, Depends(get_storage_client)],
) -> dict[str, str]:
    _ensure_completed_and_available(job)
    manifest_ref = job.get("manifest_object_ref") or ""
    if not manifest_ref:
        raise _not_found()
    manifest = json.loads(storage.download_object(manifest_ref))
    if request_body.kind == "package":
        package = manifest.get("package") or {}
        key = str(package.get("storage_ref") or job.get("package_object_ref") or "")
        filename = str(package.get("filename") or "image-package.zip")
    else:
        if not request_body.asset_id:
            raise ProblemException(
                status_code=422,
                code="invalid_request",
                title="Invalid request",
                detail="asset_id is required when kind is asset.",
                field="asset_id",
            )
        asset = _asset_by_id(manifest, request_body.asset_id)
        if asset is None:
            raise _not_found()
        key = str(asset["storage_ref"])
        filename = str(asset["filename"])
    if not key:
        raise _not_found()
    return {
        "url": storage.generate_signed_url(key, filename, SIGNED_DOWNLOAD_TTL_SECONDS),
        "filename": filename,
        "expires_at": to_timestamp(
            datetime.now(UTC) + timedelta(seconds=SIGNED_DOWNLOAD_TTL_SECONDS)
        ),
    }


def _status_response(job_id: str, job: Job) -> dict[str, Any]:
    state = JobState.EXPIRED if _is_expired(job) else job.state
    body: dict[str, Any] = {
        "job_id": job_id,
        "state": state.value,
        "ui_stage": _ui_stage(state),
        "polling": POLLING_INTERVALS_SECONDS,
    }

    if state == JobState.READY_FOR_CONFIGURATION:
        body.update(
            {
                "source": _loads_json(job.get("analysis_json")),
                "recommendations": _loads_json(job.get("recommendations_json")),
                "preview": {"href": f"/api/v1/jobs/{job_id}/preview"},
            }
        )
    elif state in {JobState.ANALYZING, JobState.QUEUED, JobState.PROCESSING, JobState.PACKAGING}:
        body.update(
            {
                "progress": _progress(job),
                "can_cancel": state in {JobState.QUEUED, JobState.PROCESSING},
                "retrying": {
                    "active": False,
                    "message": None,
                },
            }
        )
    elif state == JobState.COMPLETED:
        body.update(
            {
                "progress": {"completed_units": 1, "total_units": 1, "percent": 100},
                "completed_at": job.get("completed_at"),
                "expires_at": job.get("expires_at"),
                "warnings": _loads_json(job.get("warnings_json")) or [],
                "links": {
                    "manifest": f"/api/v1/jobs/{job_id}/manifest",
                    "code": f"/api/v1/jobs/{job_id}/code",
                    "downloads": f"/api/v1/jobs/{job_id}/downloads",
                },
            }
        )
    elif state == JobState.FAILED:
        category = job.get("failure_category", "processing_failed") or "processing_failed"
        body.update(
            {
                "failure_category": category,
                "failure_retryable": job.get("failure_retryable", "false") == "true",
                "message": _safe_failure_message(category),
            }
        )
    elif state == JobState.CANCELLED:
        body["message"] = "The job was cancelled."
    elif state == JobState.EXPIRED:
        body["message"] = "This job has expired and its temporary files are no longer available."

    return body


def _validated_conversion_payload(
    request_body: SubmitConversionRequest,
    job: Job,
    settings: Settings,
) -> dict[str, Any]:
    analysis = _loads_json(job.get("analysis_json"))
    source_width = int(analysis.get("source_width", 0) or 0)
    has_transparency = bool(analysis.get("has_alpha") or analysis.get("meaningful_transparency"))
    formats = sorted(
        set(request_body.formats),
        key=lambda output_format: FORMAT_ORDER[output_format],
    )
    widths = sorted(set(request_body.widths))

    if len(widths) > settings.max_output_widths:
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail=f"At most {settings.max_output_widths} unique widths are allowed.",
            field="widths",
        )
    if any(width > settings.max_width for width in widths):
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail=f"Output widths must be less than or equal to {settings.max_width}px.",
            field="widths",
        )
    variant_count = len(formats) * len(widths)
    if variant_count > settings.max_variants:
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail=f"At most {settings.max_variants} generated variants are allowed.",
            field="formats",
        )

    quality = _normalized_quality(request_body.quality, formats, settings)
    if (
        "jpeg" in formats
        and has_transparency
        and (
            not request_body.jpeg_background
            or not HEX_COLOR_PATTERN.match(request_body.jpeg_background)
        )
    ):
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail=(
                "jpeg_background must be a hex color when JPEG is selected for a "
                "transparent source."
            ),
            field="jpeg_background",
        )

    upscaled_widths = [width for width in widths if source_width and width > source_width]
    confirmed = sorted(set(request_body.confirmed_upscaled_widths))
    unconfirmed = [width for width in upscaled_widths if width not in confirmed]
    if unconfirmed:
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail="Upscaled widths must be explicitly confirmed.",
            field="confirmed_upscaled_widths",
        )

    largest_width = max(widths)
    return {
        "configuration_schema_version": request_body.configuration_schema_version,
        "formats": formats,
        "widths": widths,
        "quality": quality,
        "jpeg_background": request_body.jpeg_background,
        "confirmed_upscaled_widths": confirmed,
        "image_role": request_body.image_role,
        "sizes": request_body.sizes or f"(max-width: {largest_width}px) 100vw, {largest_width}px",
        "asset_path": request_body.asset_path,
        "alt_text": request_body.alt_text,
        "decorative": request_body.decorative,
        "include_preload": request_body.include_preload,
        "code_targets": list(dict.fromkeys(request_body.code_targets)),
    }


def _normalized_quality(
    requested: dict[str, int],
    formats: list[OutputFormat],
    settings: Settings,
) -> dict[str, int | str]:
    allowed = set(SUPPORTED_OUTPUT_FORMATS)
    for output_format, value in requested.items():
        if output_format not in allowed:
            raise ProblemException(
                status_code=422,
                code="invalid_conversion_configuration",
                title="Invalid conversion configuration",
                detail=f"Unsupported quality format: {output_format}.",
                field=f"quality.{output_format}",
            )
        if not 1 <= int(value) <= 100:
            raise ProblemException(
                status_code=422,
                code="invalid_conversion_configuration",
                title="Invalid conversion configuration",
                detail="Quality values must be integers from 1 through 100.",
                field=f"quality.{output_format}",
            )

    quality: dict[str, int | str] = {}
    defaults = {
        "avif": settings.default_avif_quality,
        "webp": settings.default_webp_quality,
        "jpeg": settings.default_jpeg_quality,
    }
    for output_format in formats:
        if output_format == "png":
            quality[output_format] = "lossless"
        else:
            quality[output_format] = requested.get(output_format, defaults[output_format])
    return quality


def _public_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    public_manifest = dict(manifest)
    public_manifest.pop("configuration_hash", None)
    public_manifest["assets"] = [
        {key: value for key, value in asset.items() if key != "storage_ref"}
        for asset in manifest.get("assets", [])
    ]
    package = manifest.get("package")
    if isinstance(package, dict):
        public_manifest["package"] = {
            key: value for key, value in package.items() if key != "storage_ref"
        }
    return public_manifest


def _asset_by_id(manifest: dict[str, Any], asset_id: str) -> dict[str, Any] | None:
    for asset in manifest.get("assets", []):
        if asset.get("asset_id") == asset_id:
            return cast(dict[str, Any], asset)
    return None


def _progress(job: Job) -> dict[str, int | None]:
    completed = _optional_int(job.get("progress_completed_units"))
    total = _optional_int(job.get("progress_total_units"))
    percent = _optional_int(job.get("progress_percent"))
    return {
        "completed_units": completed,
        "total_units": total,
        "percent": percent if percent is not None else None,
    }


def _optional_int(value: str | None) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def _ui_stage(state: JobState) -> str:
    if state in {JobState.UPLOADING, JobState.ANALYZING}:
        return "upload"
    if state == JobState.READY_FOR_CONFIGURATION:
        return "configure"
    if state in {JobState.QUEUED, JobState.PROCESSING, JobState.PACKAGING}:
        return "process"
    if state == JobState.COMPLETED:
        return "download"
    return "error"


def _safe_failure_message(category: str) -> str:
    return {
        "animated_image": "Animated images are not supported.",
        "unsupported_format": "This image format is not supported.",
        "source_unreadable": "The uploaded image could not be read.",
        "source_too_large": "The uploaded image exceeds the active service limits.",
        "conversion_configuration_invalid": "The conversion settings are invalid.",
        "conversion_failed": "The image could not be converted.",
        "output_limit": "The generated output exceeds the active service limits.",
        "packaging_failed": "The download package could not be created.",
        "temporary_worker": "A temporary processing issue occurred. Retrying may help.",
    }.get(category, "The job could not be completed.")


def _ensure_completed_and_available(job: Job) -> None:
    _ensure_not_expired(job)
    if job.state != JobState.COMPLETED:
        raise ProblemException(
            status_code=409,
            code="job_state_conflict",
            title="Job state conflict",
            detail="This operation is only available for completed jobs.",
        )


def _ensure_not_expired(job: Job) -> None:
    if _is_expired(job):
        raise _not_found()


def _is_expired(job: Job) -> bool:
    expires_at = job.get("expires_at")
    if not expires_at:
        return job.state == JobState.EXPIRED
    return _parse_timestamp(expires_at) <= datetime.now(UTC) or job.state == JobState.EXPIRED


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def _loads_json(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    loaded = json.loads(value)
    return loaded if isinstance(loaded, dict) else {}


def _not_found() -> ProblemException:
    return ProblemException(
        status_code=404,
        code="job_not_found",
        title="Job not found",
        detail="The job does not exist or is no longer available.",
    )


def _fingerprint_payload(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _code_targets(public_targets: list[str]) -> list[CodeTarget]:
    mapped: list[CodeTarget] = []
    for target in public_targets:
        if target == "html":
            mapped.extend(["picture_html", "responsive_img_html", "preload_html"])
        elif target == "react":
            mapped.append("react")
        elif target == "nextjs":
            mapped.append("next_image")
        elif target == "tailwind":
            mapped.extend(["tailwind_html", "tailwind_react"])
    return list(dict.fromkeys(mapped))


async def _copy_upload_to_quarantine(
    upload: UploadFile,
    storage: S3StorageClient,
    key: str,
    settings: Settings,
) -> tuple[int, str]:
    byte_count = 0
    digest = hashlib.sha256()
    content_type = upload.content_type or "application/octet-stream"

    with SpooledTemporaryFile(max_size=settings.upload_spool_memory_bytes, mode="w+b") as spool:
        while True:
            chunk = await upload.read(UPLOAD_CHUNK_SIZE)
            if not chunk:
                break
            byte_count += len(chunk)
            if byte_count > settings.max_upload_bytes:
                raise ProblemException(
                    status_code=413,
                    code="file_too_large",
                    title="File exceeds size limit",
                    detail=(
                        f"The uploaded file exceeds the {settings.max_upload_bytes} byte limit."
                    ),
                )
            digest.update(chunk)
            spool.write(chunk)

        spool.seek(0)
        storage.upload_fileobj(key, cast(BinaryIO, spool), content_type)

    return byte_count, digest.hexdigest()


def _fingerprint(request_body: CreateJobRequest) -> str:
    payload: dict[str, Any] = request_body.model_dump(mode="json")
    return _fingerprint_payload(payload)
