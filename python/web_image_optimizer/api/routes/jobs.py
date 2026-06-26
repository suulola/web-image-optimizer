from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from tempfile import SpooledTemporaryFile
from typing import Annotated, Any, BinaryIO, cast

from fastapi import APIRouter, Depends, File, Header, UploadFile, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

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
from web_image_optimizer.config import Settings
from web_image_optimizer.jobs.idempotency import (
    IdempotencyConflictError,
    IdempotencyRepository,
)
from web_image_optimizer.jobs.repository import Job, JobConflictError, JobRepository, to_timestamp
from web_image_optimizer.jobs.session import SessionRepository
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.storage.s3 import S3StorageClient, quarantine_source_key

router = APIRouter()
UPLOAD_CHUNK_SIZE = 1024 * 1024


class CreateJobRequest(BaseModel):
    display_filename: str = Field(min_length=1, max_length=255)
    declared_size_bytes: int = Field(ge=0)
    declared_media_type: str = Field(min_length=1, max_length=255)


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
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
