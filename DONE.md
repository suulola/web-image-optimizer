# Done Log

This file records what has been completed after each implementation iteration. Keep entries concise, factual, and tied to the prompt or task that was completed.

## 2026-06-25 — Prompt 01: Project Scaffolding

- Created the monorepo structure for the web app, API, worker, shared Python package, Docker support, prompts, docs, and tests.
- Added the Next.js frontend app, FastAPI backend app, Celery worker service, Redis, and MinIO/S3-compatible local storage wiring.
- Added Python and frontend dependency/tooling setup.
- Added Docker Compose services for web, API, worker, Redis, MinIO, and MinIO initialization.
- Added baseline health checks and verified the local Docker stack can start.
- Added `AGENTS.md` to mirror `CLAUDE.md` for Codex conventions.
- Updated `README.md` with the backend stack component summary.

## 2026-06-25 — Prompt 02: Image Processing Core

- Added the shared image conversion package for source analysis, encoding, responsive output planning, and deterministic naming.
- Added pyvips-based conversion support for JPEG, PNG, WebP, and AVIF outputs.
- Added encoder verification and connected it to API and worker readiness checks.
- Updated Docker images with native image-processing dependencies needed for AVIF/WebP/JPEG/PNG support.
- Added unit tests for analysis, encoder behavior, naming, and conversion pipeline behavior.
- Fixed the Python exception syntax issue in `analysis.py`.
- Verified worker-container conversion tests pass.

## 2026-06-25 — Prompt 03: Storage & Job Model

- Added the Redis-backed job state machine and transition validation.
- Added the Redis job repository with atomic transitions, leases, cancellation, retries, expiration discovery, cleanup discovery, and completed-job finalization.
- Added anonymous session ownership support with hashed session identifiers and job grants.
- Added idempotency-key support for safe replay of duplicate API requests.
- Added the processed-image counter repository with cached public reads.
- Added the S3/MinIO storage client and object-key helpers for source, preview, output, manifest, and package objects.
- Added unit and integration tests for job states, Redis job behavior, sessions, idempotency, counters, and S3 storage behavior.
- Verified Prompt 3 focused tests pass: `131 passed`.
- Verified the full test suite passes: `135 passed, 3 skipped`.

## 2026-06-26 — Prompt 04: Upload & Validation API

- Added the FastAPI application structure with `/api/v1` versioned routes, request ID handling, mutation `Cache-Control: no-store`, CORS middleware, and RFC 7807 problem responses.
- Moved health checks into API health routes and kept `/health/live` and `/health/ready` outside the versioned API prefix.
- Added anonymous session creation/refresh at `POST /api/v1/session` with the `wio_session` HTTP-only cookie.
- Added `GET /api/v1/config` so the frontend can discover active supported formats, limits, width presets, retention, and quality defaults.
- Added job creation at `POST /api/v1/jobs` with required session authorization, idempotency-key handling, upload reservation expiry, and session job grants.
- Added streaming/spooled source upload at `POST /api/v1/jobs/{job_id}/source`, enforcing `MAX_UPLOAD_BYTES`, writing to quarantine S3 storage, recording byte count and digest, transitioning to `analyzing`, and dispatching the analysis task boundary.
- Added a placeholder Celery analysis task name for Prompt 05 to replace with the real analyzer.
- Added environment-backed settings for upload limits, generated-artifact limits, retention, session age, cookie security, and upload reservation TTL.
- Added API integration tests for session, config, valid upload, oversize upload, nonexistent/unauthorized jobs, duplicate upload conflict, and health endpoints.
- Added `httpx2` as a dev dependency required by the current Starlette/FastAPI test client.
- Verified Prompt 4 API integration tests pass: `8 passed`.
- Verified the full test suite passes: `143 passed, 3 skipped`.
- Rebuilt the Docker stack and verified live `/health/ready` and `/api/v1/config`.
