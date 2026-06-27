from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Header, Request, Response, UploadFile, status
from fastapi.responses import EventSourceResponse, StreamingResponse
from fastapi.sse import ServerSentEvent
from pydantic import BaseModel, Field, field_validator
from redis.exceptions import RedisError

from web_image_optimizer.api.dependencies import (
    get_idempotency_repository,
    get_job_authorized,
    get_job_repository,
    get_session_hash,
    get_session_repository,
    get_settings_dependency,
    get_storage_client,
)
from web_image_optimizer.api.responses.job_responses import build_status_response
from web_image_optimizer.api.schemas import (
    CancelJobResponse,
    CodePreviewResponse,
    ConversionQueuedResponse,
    CreateJobResponse,
    DownloadResponse,
    JobStatusResponse,
    PublicManifestResponse,
    RetryJobResponse,
    UploadSourceResponse,
)
from web_image_optimizer.api.services.conversion_service import ConversionService
from web_image_optimizer.api.services.download_service import DownloadService
from web_image_optimizer.api.services.job_service import (
    JobService,
    ensure_not_expired,
    require_idempotency_key,
)
from web_image_optimizer.config import Settings
from web_image_optimizer.conversion.pipeline import OutputFormat
from web_image_optimizer.jobs.idempotency import IdempotencyRepository
from web_image_optimizer.jobs.repository import Job, JobRepository
from web_image_optimizer.jobs.session import SessionRepository
from web_image_optimizer.storage.s3 import S3StorageClient

router = APIRouter(tags=["Jobs"])

SUPPORTED_IMAGE_ROLES = {"hero_lcp", "above_fold", "below_fold", "logo_icon"}
PUBLIC_CODE_TARGETS = {"html", "react", "nextjs", "tailwind"}
TERMINAL_JOB_STATES = {"completed", "failed", "cancelled", "expired"}
SSE_RECONNECT_MS = 3000
SSE_IDLE_REFRESH_SECONDS = 30.0
SSE_PUBSUB_TIMEOUT_SECONDS = 15.0


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# Service dependency — wired through FastAPI DI so test overrides propagate
# ---------------------------------------------------------------------------


def get_job_service(
    jobs: Annotated[JobRepository, Depends(get_job_repository)],
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
    idempotency: Annotated[IdempotencyRepository, Depends(get_idempotency_repository)],
    storage: Annotated[S3StorageClient, Depends(get_storage_client)],
    settings: Annotated[Settings, Depends(get_settings_dependency)],
) -> JobService:
    return JobService(
        jobs=jobs,
        sessions=sessions,
        idempotency=idempotency,
        storage=storage,
        settings=settings,
    )


def get_conversion_service(
    jobs: Annotated[JobRepository, Depends(get_job_repository)],
    idempotency: Annotated[IdempotencyRepository, Depends(get_idempotency_repository)],
    settings: Annotated[Settings, Depends(get_settings_dependency)],
) -> ConversionService:
    return ConversionService(
        jobs=jobs,
        idempotency=idempotency,
        settings=settings,
    )


def get_download_service(
    storage: Annotated[S3StorageClient, Depends(get_storage_client)],
) -> DownloadService:
    return DownloadService(storage=storage)


# ---------------------------------------------------------------------------
# Route handlers — thin delegation to services
# ---------------------------------------------------------------------------


@router.post(
    "/jobs",
    status_code=status.HTTP_201_CREATED,
    response_model=CreateJobResponse,
)
def create_job(
    request_body: CreateJobRequest,
    session_hash: Annotated[str, Depends(get_session_hash)],
    service: Annotated[JobService, Depends(get_job_service)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> CreateJobResponse:
    key = require_idempotency_key("Create-job", idempotency_key)
    result = service.create_job(
        session_hash=session_hash,
        display_filename=request_body.display_filename,
        declared_size_bytes=request_body.declared_size_bytes,
        declared_media_type=request_body.declared_media_type,
        idempotency_key=key,
    )
    return CreateJobResponse.model_validate(result)


@router.post(
    "/jobs/{job_id}/source",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=UploadSourceResponse,
)
async def upload_source(
    job_id: str,
    job: Annotated[Job, Depends(get_job_authorized)],
    service: Annotated[JobService, Depends(get_job_service)],
    file: Annotated[UploadFile, File()],
) -> UploadSourceResponse:
    return UploadSourceResponse.model_validate(await service.upload_source(job_id, job, file))


@router.get(
    "/jobs/{job_id}",
    response_model=JobStatusResponse,
    response_model_exclude_none=True,
)
def get_job_status(
    job_id: str,
    job: Annotated[Job, Depends(get_job_authorized)],
) -> JobStatusResponse:
    return JobStatusResponse.model_validate(build_status_response(job_id, job))


@router.get(
    "/jobs/{job_id}/events",
    response_class=EventSourceResponse,
    response_model=None,
)
async def stream_job_events(
    request: Request,
    response: Response,
    job_id: str,
    job: Annotated[Job, Depends(get_job_authorized)],
    jobs: Annotated[JobRepository, Depends(get_job_repository)],
) -> AsyncIterator[ServerSentEvent]:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Accel-Buffering"] = "no"
    async for event in job_status_events(request, job_id, job, jobs):
        yield event


@router.get("/jobs/{job_id}/preview")
def stream_preview(
    job_id: str,
    job: Annotated[Job, Depends(get_job_authorized)],
    downloads: Annotated[DownloadService, Depends(get_download_service)],
) -> StreamingResponse:
    ensure_not_expired(job)
    content, media_type = downloads.get_preview(job_id, job)
    return StreamingResponse(
        content,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=300"},
    )


@router.post(
    "/jobs/{job_id}/conversion",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=ConversionQueuedResponse,
)
def submit_conversion(
    job_id: str,
    request_body: SubmitConversionRequest,
    session_hash: Annotated[str, Depends(get_session_hash)],
    job: Annotated[Job, Depends(get_job_authorized)],
    service: Annotated[ConversionService, Depends(get_conversion_service)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ConversionQueuedResponse:
    key = require_idempotency_key("Conversion submission", idempotency_key)
    result = service.submit_conversion(
        job_id=job_id,
        job=job,
        session_hash=session_hash,
        idempotency_key=key,
        formats=request_body.formats,
        widths=request_body.widths,
        quality=request_body.quality,
        jpeg_background=request_body.jpeg_background,
        confirmed_upscaled_widths=request_body.confirmed_upscaled_widths,
        image_role=request_body.image_role,
        sizes=request_body.sizes,
        asset_path=request_body.asset_path,
        alt_text=request_body.alt_text,
        decorative=request_body.decorative,
        include_preload=request_body.include_preload,
        code_targets=request_body.code_targets,
        configuration_schema_version=request_body.configuration_schema_version,
    )
    return ConversionQueuedResponse.model_validate(result)


@router.post("/jobs/{job_id}/cancel", response_model=CancelJobResponse)
def cancel_job(
    job_id: str,
    job: Annotated[Job, Depends(get_job_authorized)],
    service: Annotated[JobService, Depends(get_job_service)],
) -> CancelJobResponse:
    return CancelJobResponse.model_validate(service.cancel_job(job_id, job))


@router.post(
    "/jobs/{job_id}/retry",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=RetryJobResponse,
)
def retry_job(
    job_id: str,
    session_hash: Annotated[str, Depends(get_session_hash)],
    job: Annotated[Job, Depends(get_job_authorized)],
    service: Annotated[JobService, Depends(get_job_service)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> RetryJobResponse:
    key = require_idempotency_key("Retry", idempotency_key)
    result = service.retry_job(job_id, job, session_hash, key)
    return RetryJobResponse.model_validate(result)


@router.get("/jobs/{job_id}/manifest", response_model=PublicManifestResponse)
def get_manifest(
    job: Annotated[Job, Depends(get_job_authorized)],
    downloads: Annotated[DownloadService, Depends(get_download_service)],
) -> PublicManifestResponse:
    return PublicManifestResponse.model_validate(downloads.get_public_manifest(job))


@router.post("/jobs/{job_id}/code", response_model=CodePreviewResponse)
def preview_code(
    request_body: CodePreviewRequest,
    job: Annotated[Job, Depends(get_job_authorized)],
    downloads: Annotated[DownloadService, Depends(get_download_service)],
) -> CodePreviewResponse:
    code = downloads.render_code_preview(
        job,
        asset_path=request_body.asset_path,
        alt_text=request_body.alt_text,
        decorative=request_body.decorative,
        sizes=request_body.sizes,
    )
    return CodePreviewResponse(job_id=job.job_id, code=code)


@router.post("/jobs/{job_id}/downloads", response_model=DownloadResponse)
def request_download(
    request_body: DownloadRequest,
    job: Annotated[Job, Depends(get_job_authorized)],
    downloads: Annotated[DownloadService, Depends(get_download_service)],
) -> DownloadResponse:
    return DownloadResponse.model_validate(
        downloads.create_signed_download(job, request_body.kind, request_body.asset_id)
    )


async def job_status_events(
    request: Request,
    job_id: str,
    initial_job: Job,
    jobs: JobRepository,
) -> AsyncIterator[ServerSentEvent]:
    """Yield job status updates over SSE.

    The job hash remains authoritative. Redis Pub/Sub wakes active streams when
    the job changes; occasional idle refreshes cover missed best-effort events
    without reverting to high-frequency client polling.
    """

    last_event_id: str | None = None
    last_refresh_at = asyncio.get_running_loop().time()

    initial_event, last_event_id = status_event(job_id, initial_job, last_event_id)
    yield initial_event
    if is_terminal_event(initial_event):
        return

    pubsub = jobs.redis.pubsub(ignore_subscribe_messages=True)
    channel = jobs.job_events_channel(job_id)
    try:
        await asyncio.to_thread(pubsub.subscribe, channel)
        while not await request.is_disconnected():
            message = await asyncio.to_thread(
                pubsub.get_message,
                timeout=SSE_PUBSUB_TIMEOUT_SECONDS,
            )
            now = asyncio.get_running_loop().time()
            if message and message.get("type") == "message":
                job = jobs.get_job(job_id)
                if job is None:
                    yield ServerSentEvent(
                        data={"job_id": job_id, "state": "expired", "ui_stage": "error"},
                        event="status",
                        id="expired",
                        retry=SSE_RECONNECT_MS,
                    )
                    return
                event, last_event_id = status_event(job_id, job, last_event_id)
                if event is not None:
                    yield event
                    if is_terminal_event(event):
                        return
                last_refresh_at = now
                continue

            if now - last_refresh_at >= SSE_IDLE_REFRESH_SECONDS:
                job = jobs.get_job(job_id)
                if job is not None:
                    event, last_event_id = status_event(job_id, job, last_event_id)
                    if event is not None:
                        yield event
                        if is_terminal_event(event):
                            return
                last_refresh_at = now
            yield ServerSentEvent(comment="ping")
    except RedisError:
        yield ServerSentEvent(
            data={"message": "Event stream interrupted. Reconnect or use status polling."},
            event="stream_error",
            retry=SSE_RECONNECT_MS,
        )
    finally:
        try:
            await asyncio.to_thread(pubsub.unsubscribe, channel)
            await asyncio.to_thread(pubsub.close)
        except RedisError:
            pass


def status_event(
    job_id: str,
    job: Job,
    previous_event_id: str | None,
) -> tuple[ServerSentEvent | None, str | None]:
    body = build_status_response(job_id, job)
    event_id = f"{body['state']}:{job.get('updated_at') or body.get('completed_at') or ''}"
    if event_id == previous_event_id and body["state"] not in TERMINAL_JOB_STATES:
        return None, previous_event_id
    return (
        ServerSentEvent(
            data=body,
            event="status",
            id=event_id,
            retry=SSE_RECONNECT_MS,
        ),
        event_id,
    )


def is_terminal_event(event: ServerSentEvent) -> bool:
    data = event.data
    return isinstance(data, dict) and data.get("state") in TERMINAL_JOB_STATES
