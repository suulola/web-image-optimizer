from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from tempfile import SpooledTemporaryFile
from typing import Any, BinaryIO, cast

from fastapi import UploadFile

from web_image_optimizer.api import tasks
from web_image_optimizer.api.errors import ProblemException
from web_image_optimizer.api.responses.job_responses import is_expired
from web_image_optimizer.config import Settings
from web_image_optimizer.jobs.idempotency import IdempotencyConflictError, IdempotencyRepository
from web_image_optimizer.jobs.repository import Job, JobConflictError, JobRepository, to_timestamp
from web_image_optimizer.jobs.session import SessionRepository
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.storage.s3 import S3StorageClient, quarantine_source_key

UPLOAD_CHUNK_SIZE = 1024 * 1024


class JobService:
    """Orchestrates job creation, source upload, cancellation, and retry.

    This is the main service layer between route handlers and repositories.
    Route handlers delegate here; this class coordinates idempotency checks,
    state transitions, session grants, and task enqueueing.
    """

    def __init__(
        self,
        jobs: JobRepository,
        sessions: SessionRepository,
        idempotency: IdempotencyRepository,
        storage: S3StorageClient,
        settings: Settings,
    ) -> None:
        self.jobs = jobs
        self.sessions = sessions
        self.idempotency = idempotency
        self.storage = storage
        self.settings = settings

    def create_job(
        self,
        session_hash: str,
        display_filename: str,
        declared_size_bytes: int,
        declared_media_type: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        fingerprint = fingerprint_payload(
            {
                "display_filename": display_filename,
                "declared_size_bytes": declared_size_bytes,
                "declared_media_type": declared_media_type,
            }
        )
        replay, result = self._check_idempotency(
            session_hash, "create_job", idempotency_key, fingerprint
        )
        if replay and result is not None:
            return result

        job = self.jobs.public_create_job(session_hash, display_filename, declared_size_bytes)
        upload_expires_at = datetime.now(UTC) + timedelta(
            seconds=self.settings.upload_reservation_seconds
        )
        self.jobs.update_job(
            job.job_id,
            declared_media_type=declared_media_type,
            upload_expires_at=to_timestamp(upload_expires_at),
        )
        self.jobs.set_expiration(job.job_id, upload_expires_at)
        self.sessions.grant_job(session_hash, job.job_id)

        result = {
            "job_id": job.job_id,
            "state": JobState.UPLOADING.value,
            "upload_expires_at": to_timestamp(upload_expires_at),
            "links": {
                "upload": f"/api/v1/jobs/{job.job_id}/source",
                "status": f"/api/v1/jobs/{job.job_id}",
            },
        }
        self.idempotency.record_result(session_hash, "create_job", idempotency_key, result)
        return result

    async def upload_source(self, job_id: str, job: Job, file: UploadFile) -> dict[str, str]:
        if job.state != JobState.UPLOADING:
            raise ProblemException(
                status_code=409,
                code="job_state_conflict",
                title="Job state conflict",
                detail="The source can only be uploaded while the job is in the uploading state.",
            )

        byte_count, digest = await self._stream_to_quarantine(file, quarantine_source_key(job_id))

        try:
            self.jobs.transition(
                job_id,
                JobState.UPLOADING,
                JobState.ANALYZING,
                source_object_key=quarantine_source_key(job_id),
                source_size_bytes=byte_count,
                source_sha256=digest,
                source_uploaded_at=to_timestamp(datetime.now(UTC)),
            )
        except JobConflictError as exc:
            self.storage.delete_object(quarantine_source_key(job_id))
            raise ProblemException(
                status_code=409,
                code="job_state_conflict",
                title="Job state conflict",
                detail="The job state changed before the source upload could be committed.",
            ) from exc

        tasks.enqueue_source_analysis(job_id)
        return {"job_id": job_id, "state": JobState.ANALYZING.value}

    def cancel_job(self, job_id: str, job: Job) -> dict[str, Any]:
        ensure_not_expired(job)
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

        self.jobs.request_cancellation(job_id)
        active_job = self.jobs.get_job(job_id) or job
        if active_job.state in {
            JobState.UPLOADING,
            JobState.READY_FOR_CONFIGURATION,
            JobState.QUEUED,
        }:
            try:
                active_job = self.jobs.transition(
                    job_id,
                    active_job.state,
                    JobState.CANCELLED,
                    cancelled_at=to_timestamp(datetime.now(UTC)),
                )
            except JobConflictError:
                active_job = self.jobs.get_job(job_id) or job
        return {
            "job_id": job_id,
            "state": active_job.state.value,
            "cancellation_requested": True,
        }

    def retry_job(
        self, job_id: str, job: Job, session_hash: str, idempotency_key: str
    ) -> dict[str, Any]:
        ensure_not_expired(job)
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
        if not self.storage.object_exists(quarantine_source_key(job_id)):
            raise not_found()
        attempt_count = int(job.get("attempt_count", "0") or "0")
        if attempt_count >= 3:
            raise ProblemException(
                status_code=409,
                code="retry_budget_exhausted",
                title="Retry budget exhausted",
                detail="This job has reached its retry limit.",
            )

        fingerprint = fingerprint_payload(
            {
                "job_id": job_id,
                "configuration_hash": job.get("configuration_hash", ""),
                "attempt_count": attempt_count,
            }
        )
        replay, result = self._check_idempotency(
            session_hash, f"retry_job:{job_id}", idempotency_key, fingerprint
        )
        if replay and result is not None:
            return result

        try:
            self.jobs.transition(job_id, JobState.FAILED, JobState.QUEUED, retry_authorized=True)
        except JobConflictError as exc:
            raise ProblemException(
                status_code=409,
                code="job_state_conflict",
                title="Job state conflict",
                detail="The job state changed before retry could be queued.",
            ) from exc

        tasks.enqueue_conversion(job_id)
        result = {"job_id": job_id, "state": JobState.QUEUED.value}
        self.idempotency.record_result(session_hash, f"retry_job:{job_id}", idempotency_key, result)
        return result

    def _check_idempotency(
        self, session_hash: str, operation: str, key: str, fingerprint: str
    ) -> tuple[bool, dict[str, Any] | None]:
        try:
            return self.idempotency.check_or_set(session_hash, operation, key, fingerprint)
        except IdempotencyConflictError as exc:
            raise ProblemException(
                status_code=409,
                code="idempotency_conflict",
                title="Idempotency key conflict",
                detail=f"This Idempotency-Key was already used with different {operation} input.",
            ) from exc

    async def _stream_to_quarantine(self, upload: UploadFile, key: str) -> tuple[int, str]:
        byte_count = 0
        digest = hashlib.sha256()
        content_type = upload.content_type or "application/octet-stream"

        with SpooledTemporaryFile(
            max_size=self.settings.upload_spool_memory_bytes, mode="w+b"
        ) as spool:
            while True:
                chunk = await upload.read(UPLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                byte_count += len(chunk)
                if byte_count > self.settings.max_upload_bytes:
                    raise ProblemException(
                        status_code=413,
                        code="file_too_large",
                        title="File exceeds size limit",
                        detail=(
                            f"The uploaded file exceeds the "
                            f"{self.settings.max_upload_bytes} byte limit."
                        ),
                    )
                digest.update(chunk)
                spool.write(chunk)

            spool.seek(0)
            self.storage.upload_fileobj(key, cast(BinaryIO, spool), content_type)

        return byte_count, digest.hexdigest()


def ensure_not_expired(job: Job) -> None:
    if is_expired(job):
        raise not_found()


def ensure_completed_and_available(job: Job) -> None:
    ensure_not_expired(job)
    if job.state != JobState.COMPLETED:
        raise ProblemException(
            status_code=409,
            code="job_state_conflict",
            title="Job state conflict",
            detail="This operation is only available for completed jobs.",
        )


def require_idempotency_key(operation: str, key: str | None) -> str:
    if not key:
        raise ProblemException(
            status_code=400,
            code="idempotency_key_required",
            title="Idempotency key required",
            detail=f"{operation} requests require an Idempotency-Key header.",
        )
    return key


def not_found() -> ProblemException:
    return ProblemException(
        status_code=404,
        code="job_not_found",
        title="Job not found",
        detail="The job does not exist or is no longer available.",
    )


def fingerprint_payload(payload: dict[str, Any]) -> str:
    from json import dumps

    encoded = dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
