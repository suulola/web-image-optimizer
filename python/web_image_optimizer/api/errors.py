from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette import status
from starlette.exceptions import HTTPException

PROBLEM_BASE_URL = "https://optimizer.example.com/problems"


@dataclass(frozen=True)
class ProblemException(Exception):
    status_code: int
    code: str
    title: str
    detail: str
    field: str | None = None

    @property
    def type_url(self) -> str:
        return f"{PROBLEM_BASE_URL}/{self.code.replace('_', '-')}"


def problem_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    title: str,
    detail: str,
    field: str | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": f"{PROBLEM_BASE_URL}/{code.replace('_', '-')}",
        "title": title,
        "status": status_code,
        "detail": detail,
        "code": code,
        "request_id": _request_id(request),
    }
    if field is not None:
        body["field"] = field
    return JSONResponse(
        body,
        status_code=status_code,
        media_type="application/problem+json",
    )


async def problem_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, ProblemException):  # pragma: no cover - Starlette dispatch guard
        raise exc
    return problem_response(
        request,
        status_code=exc.status_code,
        code=exc.code,
        title=exc.title,
        detail=exc.detail,
        field=exc.field,
    )


async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, HTTPException):  # pragma: no cover - Starlette dispatch guard
        raise exc
    status_code = int(exc.status_code)
    title, code = _status_title_and_code(status_code)
    detail = exc.detail if isinstance(exc.detail, str) else title
    return problem_response(
        request,
        status_code=status_code,
        code=code,
        title=title,
        detail=detail,
    )


async def validation_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):  # pragma: no cover - Starlette dispatch guard
        raise exc
    first_error = exc.errors()[0] if exc.errors() else {}
    location = first_error.get("loc", ())
    field = ".".join(str(part) for part in location if part not in {"body", "query", "path"})
    return problem_response(
        request,
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        code="invalid_request",
        title="Invalid request",
        detail="The request body or parameters did not match the expected schema.",
        field=field or None,
    )


def _status_title_and_code(status_code: int) -> tuple[str, str]:
    return {
        400: ("Malformed request", "malformed_request"),
        401: ("Anonymous session required", "session_required"),
        404: ("Job not found", "job_not_found"),
        409: ("Job state conflict", "job_state_conflict"),
        413: ("File exceeds size limit", "file_too_large"),
        415: ("Unsupported media type", "unsupported_media_type"),
        422: ("Invalid request", "invalid_request"),
        429: ("Rate limit exceeded", "rate_limit_exceeded"),
        503: ("Service unavailable", "service_unavailable"),
    }.get(status_code, ("Internal server error", "internal_error"))


def _request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    return str(value) if value else "req_unknown"
