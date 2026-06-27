from __future__ import annotations

from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware

from web_image_optimizer.api.errors import (
    ProblemException,
    http_exception_handler,
    problem_exception_handler,
    validation_exception_handler,
)
from web_image_optimizer.api.health import liveness as liveness
from web_image_optimizer.api.health import readiness as readiness
from web_image_optimizer.api.health import router as health_router
from web_image_optimizer.api.routes.config import router as config_router
from web_image_optimizer.api.routes.jobs import router as jobs_router
from web_image_optimizer.api.routes.session import router as session_router
from web_image_optimizer.api.routes.stats import router as stats_router

API_V1_PREFIX = "/api/v1"

OPENAPI_TAGS = [
    {"name": "Health", "description": "Unversioned infrastructure health checks."},
    {"name": "Session", "description": "Anonymous session creation and refresh."},
    {"name": "Configuration", "description": "Public runtime limits and defaults."},
    {"name": "Jobs", "description": "Image upload, processing, conversion, and downloads."},
    {"name": "Statistics", "description": "Public product counters."},
]

app = FastAPI(
    title="Web Image Optimizer API",
    version="0.1.0",
    docs_url=f"{API_V1_PREFIX}/docs",
    redoc_url=f"{API_V1_PREFIX}/redoc",
    openapi_url=f"{API_V1_PREFIX}/openapi.json",
    openapi_tags=OPENAPI_TAGS,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Idempotency-Key", "X-Request-ID"],
)

app.add_exception_handler(ProblemException, problem_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, _exc: Exception) -> Response:
    from web_image_optimizer.api.errors import problem_response

    return problem_response(
        request,
        status_code=500,
        code="internal_error",
        title="Internal server error",
        detail="The server could not complete the request.",
    )


app.add_exception_handler(404, http_exception_handler)
app.add_exception_handler(405, http_exception_handler)


@app.middleware("http")
async def request_id_and_cache_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    request_id = _resolve_request_id(request.headers.get("X-Request-ID"))
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        response.headers["Cache-Control"] = "no-store"
    return response


api_v1 = APIRouter(prefix=API_V1_PREFIX)
api_v1.include_router(session_router)
api_v1.include_router(config_router)
api_v1.include_router(jobs_router)
api_v1.include_router(stats_router)

app.include_router(health_router)
app.include_router(api_v1)

__all__ = ["app", "liveness", "readiness"]


def _resolve_request_id(header_value: str | None) -> str:
    if header_value:
        safe_value = "".join(
            char for char in header_value.strip() if char.isalnum() or char in {"_", "-"}
        )
        if safe_value:
            return safe_value[:128]
    return f"req_{uuid4().hex}"
