from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from web_image_optimizer.api.errors import ProblemException
from web_image_optimizer.config import Settings, get_settings
from web_image_optimizer.jobs.counter import CounterRepository
from web_image_optimizer.jobs.idempotency import IdempotencyRepository
from web_image_optimizer.jobs.repository import Job, JobRepository
from web_image_optimizer.jobs.session import SessionRepository
from web_image_optimizer.storage.s3 import S3StorageClient

SESSION_COOKIE_NAME = "wio_session"


def get_settings_dependency() -> Settings:
    return get_settings()


def get_job_repository() -> JobRepository:
    return JobRepository()


def get_session_repository() -> SessionRepository:
    return SessionRepository()


def get_idempotency_repository() -> IdempotencyRepository:
    return IdempotencyRepository()


def get_counter_repository() -> CounterRepository:
    return CounterRepository()


def get_storage_client() -> S3StorageClient:
    return S3StorageClient()


def get_request_id(request: Request) -> str:
    request_id = getattr(request.state, "request_id", None)
    return str(request_id) if request_id else ""


def get_session_hash(
    request: Request,
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> str:
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    if not session_id:
        raise ProblemException(
            status_code=401,
            code="session_required",
            title="Anonymous session required",
            detail="Create a session before using this endpoint.",
        )
    session_hash = sessions.hash_session_id(session_id)
    if not sessions.validate_session(session_hash):
        raise ProblemException(
            status_code=401,
            code="session_required",
            title="Anonymous session required",
            detail="The anonymous session is missing or expired.",
        )
    return session_hash


def get_job_authorized(
    job_id: str,
    session_hash: Annotated[str, Depends(get_session_hash)],
    jobs: Annotated[JobRepository, Depends(get_job_repository)],
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> Job:
    job = jobs.get_job(job_id)
    if job is None or not sessions.has_grant(session_hash, job_id):
        raise ProblemException(
            status_code=404,
            code="job_not_found",
            title="Job not found",
            detail="The job does not exist or is no longer available.",
        )
    return job
