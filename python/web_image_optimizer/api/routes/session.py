from __future__ import annotations

from datetime import UTC
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from web_image_optimizer.api.dependencies import (
    SESSION_COOKIE_NAME,
    get_session_repository,
    get_settings_dependency,
)
from web_image_optimizer.api.schemas import SessionResponse
from web_image_optimizer.config import Settings
from web_image_optimizer.jobs.repository import to_timestamp
from web_image_optimizer.jobs.session import SessionRepository

router = APIRouter(tags=["Session"])


@router.post("/session", status_code=status.HTTP_201_CREATED)
def create_session(
    request: Request,
    response: Response,
    settings: Annotated[Settings, Depends(get_settings_dependency)],
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> SessionResponse:
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    expires_at = None

    if session_id:
        session_hash = sessions.hash_session_id(session_id)
        expires_at = sessions.refresh_session(session_hash)

    if expires_at is None:
        session_id, session_hash = sessions.create_session()
        expires_at = sessions.get_session_expires_at(session_hash)

    if expires_at is None:  # pragma: no cover - defensive guard
        raise RuntimeError("Session was created without an expiration timestamp")
    if session_id is None:  # pragma: no cover - defensive guard
        raise RuntimeError("Session cookie value is missing")

    response.set_cookie(
        SESSION_COOKIE_NAME,
        session_id,
        max_age=settings.session_max_age,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return SessionResponse(session_expires_at=to_timestamp(expires_at.astimezone(UTC)))
