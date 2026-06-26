from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from web_image_optimizer.config import Settings, get_settings
from web_image_optimizer.jobs.repository import Job, JobConflictError, JobRepository, to_timestamp
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.storage.s3 import (
    S3StorageClient,
    manifest_key,
    preview_key,
    quarantine_source_key,
)
from web_image_optimizer.worker import celery_app

RUN_CONVERSION_TASK_NAME = "web_image_optimizer.conversion.run_conversion"


@dataclass
class CleanupSummary:
    expired_completed: int = 0
    terminal_cleaned: int = 0
    abandoned_uploads: int = 0
    abandoned_analyzed: int = 0
    stale_requeued: int = 0
    stale_failed: int = 0
    skipped_locked: int = 0
    errors: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "expired_completed": self.expired_completed,
            "terminal_cleaned": self.terminal_cleaned,
            "abandoned_uploads": self.abandoned_uploads,
            "abandoned_analyzed": self.abandoned_analyzed,
            "stale_requeued": self.stale_requeued,
            "stale_failed": self.stale_failed,
            "skipped_locked": self.skipped_locked,
            "errors": self.errors,
        }


@celery_app.task(name="web_image_optimizer.cleanup.run_cleanup")  # type: ignore[untyped-decorator]
def run_cleanup() -> dict[str, Any]:
    return run_cleanup_once().as_dict()


@celery_app.task(name="web_image_optimizer.cleanup.reconcile_stale_jobs")  # type: ignore[untyped-decorator]
def reconcile_stale_jobs() -> dict[str, Any]:
    settings = get_settings()
    summary = CleanupSummary()
    _reconcile_stale_jobs(
        JobRepository(),
        settings=settings,
        summary=summary,
        now=datetime.now(UTC),
    )
    return summary.as_dict()


def run_cleanup_once(
    *,
    jobs: JobRepository | None = None,
    storage: S3StorageClient | None = None,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> CleanupSummary:
    repository = jobs or JobRepository()
    storage_client = storage or S3StorageClient()
    active_settings = settings or get_settings()
    active_now = now or datetime.now(UTC)
    summary = CleanupSummary()

    for job in repository.iter_jobs():
        try:
            _cleanup_job_if_due(
                job,
                jobs=repository,
                storage=storage_client,
                settings=active_settings,
                now=active_now,
                summary=summary,
            )
        except Exception as exc:  # pragma: no cover - exercised by failure injection
            summary.errors.append(f"{job.job_id}:{exc.__class__.__name__}")

    _reconcile_stale_jobs(repository, settings=active_settings, summary=summary, now=active_now)
    return summary


def _cleanup_job_if_due(
    job: Job,
    *,
    jobs: JobRepository,
    storage: S3StorageClient,
    settings: Settings,
    now: datetime,
    summary: CleanupSummary,
) -> None:
    if job.state == JobState.COMPLETED and _timestamp_due(job.get("expires_at"), now):
        if _acquire_cleanup_lock(job.job_id, jobs, settings=settings, summary=summary):
            try:
                _delete_all_job_artifacts(job, storage=storage)
                jobs.replace_with_expired_tombstone(
                    job.job_id,
                    expires_at=job.get("expires_at"),
                    ttl_seconds=settings.tombstone_retention_seconds,
                )
                summary.expired_completed += 1
            finally:
                jobs.release_cleanup_lock(job.job_id)
        return

    if job.state in {JobState.FAILED, JobState.CANCELLED} and _timestamp_due(
        job.get("cleanup_due_at"), now
    ):
        if _acquire_cleanup_lock(job.job_id, jobs, settings=settings, summary=summary):
            try:
                _delete_all_job_artifacts(job, storage=storage)
                jobs.replace_with_expired_tombstone(
                    job.job_id,
                    expires_at=to_timestamp(now),
                    ttl_seconds=settings.tombstone_retention_seconds,
                )
                summary.terminal_cleaned += 1
            finally:
                jobs.release_cleanup_lock(job.job_id)
        return

    if job.state == JobState.UPLOADING and _age_exceeds(
        job.get("created_at"),
        now,
        timedelta(seconds=settings.upload_reservation_seconds),
    ):
        if _acquire_cleanup_lock(job.job_id, jobs, settings=settings, summary=summary):
            try:
                _delete_all_job_artifacts(job, storage=storage)
                jobs.replace_with_expired_tombstone(
                    job.job_id,
                    expires_at=to_timestamp(now),
                    ttl_seconds=settings.tombstone_retention_seconds,
                )
                summary.abandoned_uploads += 1
            finally:
                jobs.release_cleanup_lock(job.job_id)
        return

    if job.state == JobState.READY_FOR_CONFIGURATION and _age_exceeds(
        job.get("created_at"),
        now,
        timedelta(seconds=settings.abandoned_analyzed_seconds),
    ):
        if not _acquire_cleanup_lock(job.job_id, jobs, settings=settings, summary=summary):
            return
        try:
            _delete_all_job_artifacts(job, storage=storage)
            jobs.replace_with_expired_tombstone(
                job.job_id,
                expires_at=to_timestamp(now),
                ttl_seconds=settings.tombstone_retention_seconds,
            )
            summary.abandoned_analyzed += 1
        finally:
            jobs.release_cleanup_lock(job.job_id)


def _acquire_cleanup_lock(
    job_id: str,
    jobs: JobRepository,
    *,
    settings: Settings,
    summary: CleanupSummary,
) -> bool:
    if not jobs.acquire_cleanup_lock(job_id, settings.cleanup_lock_ttl_ms):
        summary.skipped_locked += 1
        return False
    return True


def _delete_all_job_artifacts(job: Job, *, storage: S3StorageClient) -> None:
    job_id = job.job_id
    storage.delete_object(quarantine_source_key(job_id))
    storage.delete_object(job.get("preview_object_key") or preview_key(job_id))
    storage.delete_object(job.get("manifest_object_ref") or manifest_key(job_id))
    package_ref = job.get("package_object_ref")
    if package_ref:
        storage.delete_object(package_ref)
    storage.delete_prefix(f"jobs/{job_id}/outputs/")
    storage.delete_prefix(f"jobs/{job_id}/package/")
    storage.delete_prefix(f"jobs/{job_id}/manifest/")
    storage.delete_prefix(f"jobs/{job_id}/preview/")


def _reconcile_stale_jobs(
    jobs: JobRepository,
    *,
    settings: Settings,
    summary: CleanupSummary,
    now: datetime,
) -> None:
    for job_id in jobs.find_stale_nonterminal_jobs(now):
        job = jobs.get_job(job_id)
        if job is None:
            continue
        if job.state == JobState.QUEUED:
            if not _age_exceeds(
                job.get("stale_reenqueued_at") or job.get("updated_at"),
                now,
                timedelta(seconds=settings.stale_queued_seconds),
            ):
                continue
            celery_app.send_task(RUN_CONVERSION_TASK_NAME, args=[job_id])
            jobs.update_job(job_id, stale_reenqueued_at=to_timestamp(now))
            summary.stale_requeued += 1
            continue
        if job.state == JobState.PROCESSING:
            if int(job.get("attempt_count", "0") or "0") >= settings.max_processing_attempts:
                try:
                    jobs.transition(
                        job_id,
                        JobState.PROCESSING,
                        JobState.FAILED,
                        failure_category="temporary_worker",
                        failure_retryable=False,
                        failed_at=to_timestamp(now),
                        cleanup_due_at=to_timestamp(
                            now + timedelta(seconds=settings.failed_artifact_retention_seconds)
                        ),
                    )
                    summary.stale_failed += 1
                except JobConflictError:
                    continue
                continue
            try:
                jobs.transition(
                    job_id,
                    JobState.PROCESSING,
                    JobState.QUEUED,
                    retry_authorized=True,
                    stale_reenqueued_at=to_timestamp(now),
                )
            except JobConflictError:
                continue
            celery_app.send_task(RUN_CONVERSION_TASK_NAME, args=[job_id])
            summary.stale_requeued += 1


def _timestamp_due(timestamp: str | None, now: datetime) -> bool:
    if not timestamp:
        return False
    return _parse_timestamp(timestamp) <= now


def _age_exceeds(timestamp: str | None, now: datetime, max_age: timedelta) -> bool:
    if not timestamp:
        return False
    return _parse_timestamp(timestamp) <= now - max_age


def _parse_timestamp(timestamp: str) -> datetime:
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(UTC)
