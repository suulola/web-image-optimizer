# Developer Guide

This guide helps new contributors get productive quickly. It covers project structure, architecture, how to run things, and where to find what.

## What this project does

Web Image Optimizer takes one uploaded image (JPEG, PNG, or WebP) and converts it into an optimized set of responsive website assets — multiple formats (AVIF, WebP, JPEG, PNG), multiple widths, plus ready-to-paste HTML/React/Next.js/Tailwind code and a downloadable ZIP package.

There are no user accounts. Everything is temporary and automatically deleted after 24 hours.

## Architecture overview

```
Browser
  │
  ├── Next.js frontend (apps/web/)         ← UI pages
  │     talks to ↓ via /api/v1/*
  │
  ├── FastAPI API (apps/api/)              ← HTTP endpoints
  │     │
  │     ├── Services (api/services/)       ← Business logic
  │     │     calls ↓
  │     ├── Repositories (jobs/)           ← Redis state management
  │     └── Storage (storage/)             ← S3 file operations
  │
  ├── Redis                                ← Job state, queue, sessions, counter
  │
  ├── Celery Worker (services/worker/)     ← Image processing (runs separately)
  │     │
  │     ├── Analysis task                  ← Decode, classify, preview
  │     ├── Conversion task                ← Resize, encode, package
  │     └── Cleanup task                   ← Delete expired files
  │
  └── MinIO / S3                           ← File storage (source, outputs, ZIP)
```

**Key rule:** The API never does CPU-heavy image work. That always runs in the Celery worker.

## Request lifecycle

Here's what happens when a user uploads and converts an image:

1. **Browser** → `POST /api/v1/session` → gets an HttpOnly cookie
2. **Browser** → `POST /api/v1/jobs` → creates a job in `uploading` state
3. **Browser** → `POST /api/v1/jobs/{id}/source` → streams the file to S3 quarantine
4. **API** queues a Celery task → **Worker** decodes, validates, classifies the image
5. Job moves to `ready_for_configuration` with analysis + recommendations
6. **Browser** → `POST /api/v1/jobs/{id}/conversion` → validates settings, queues conversion
7. **Worker** processes every format × width combination, builds manifest, creates ZIP
8. **Worker** atomically finalizes → job becomes `completed`, counter increments
9. **Browser** polls `GET /api/v1/jobs/{id}` until completed, then shows results
10. **Browser** → `POST /api/v1/jobs/{id}/downloads` → gets a signed S3 URL

After 24 hours, the cleanup task deletes everything.

## Project structure

```
web-image-optimizer/
├── apps/
│   ├── web/                    Next.js frontend (TypeScript, Tailwind)
│   └── api/                    FastAPI entrypoint (imports from python/)
├── services/
│   └── worker/                 Celery worker entrypoint
├── python/
│   └── web_image_optimizer/    Shared Python package
│       ├── api/
│       │   ├── routes/         HTTP route handlers (thin — delegate to services)
│       │   ├── services/       Business logic layer
│       │   ├── responses/      Response formatting and sanitization
│       │   ├── dependencies.py FastAPI dependency injection
│       │   ├── errors.py       RFC 7807 Problem JSON responses
│       │   └── tasks.py        Celery task enqueueing
│       ├── analysis/           Source analysis Celery task
│       ├── conversion/         Image processing pipeline + Celery task
│       ├── codegen/            HTML/React/Next.js/Tailwind code generator + ZIP
│       ├── jobs/               Redis state machine, sessions, idempotency, cleanup
│       ├── manifests/          Output manifest construction
│       ├── recommendations/    Format/width/quality recommendation engine
│       ├── storage/            S3 client abstraction
│       ├── config.py           Pydantic Settings (environment variables)
│       └── worker.py           Celery app configuration + Beat schedule
├── tests/
│   ├── unit/                   Pure logic tests (no Docker needed)
│   ├── integration/            Tests against real Redis + MinIO
│   └── e2e/                    Browser tests (Playwright)
├── docker/                     Dockerfiles for API, worker, web
├── docs/                       Product specifications and lifecycle policy
├── prompts/                    Implementation prompts (16 steps)
└── docker-compose.yml          Local dev environment
```

## Code layers (separation of concerns)

The API follows a layered pattern:

```
Route handler (routes/)
  → thin: parse request, call service, return response
  → ~10-15 lines per endpoint

Service (services/)
  → business logic: validation, orchestration, idempotency
  → raises ProblemException for client errors

Repository (jobs/)
  → data access: Redis reads/writes, atomic Lua scripts
  → raises JobConflictError for state conflicts

Storage (storage/)
  → file operations: S3 upload/download/delete/sign
```

**Example:** Creating a job goes through:
- `routes/jobs.py:create_job()` → parses request, calls service
- `services/job_service.py:JobService.create_job()` → checks idempotency, creates job, grants session, sets expiration
- `jobs/repository.py:JobRepository.create_job()` → writes Redis hash
- `jobs/session.py:SessionRepository.grant_job()` → adds to Redis set

## Getting started

### Prerequisites

- Docker and Docker Compose
- Python 3.14+ with `uv` (for local linting/testing)
- Node.js 24+ (for frontend development)

### Start the environment

```bash
docker compose up --build
```

This starts the local application stack:
- **API** at http://localhost:8000 (health check: /health/live)
- **Worker** (Celery, no HTTP port)
- **Beat** (Celery scheduler, no HTTP port)
- **Web** at http://localhost:3000
- **Redis** at localhost:6379
- **MinIO** at localhost:9000 (console: http://localhost:9001, login: web-image-optimizer / local-development-only)
- **MinIO init** as a one-shot setup container

### Run tests

```bash
# Unit tests (no Docker needed for most, except pyvips tests)
uv run pytest tests/unit/ -v

# Integration tests (requires Docker services running)
uv run pytest tests/integration/ -v

# pyvips tests (run inside the worker container)
docker compose run --rm --no-deps --user root --entrypoint /bin/sh \
  -v $(pwd)/tests:/app/tests:ro \
  worker \
  -c 'UV_CACHE_DIR=/tmp/uv-cache uv sync --frozen && pytest tests/unit/test_conversion/ -v'
```

### Linting and type checking

```bash
uv run ruff check python/ apps/api services/worker tests
uv run ruff format --check python/ apps/api services/worker tests
uv run mypy
```

## Key concepts

### Job states

Every job moves through these states:

```
uploading → analyzing → ready_for_configuration → queued → processing → packaging → completed → expired
                                                                          ↓
Any cancellable state ──────────────────────────────────────────────→ cancelled → expired
Any failing state ──────────────────────────────────────────────────→ failed → expired (or retry → queued)
```

State transitions are atomic (Redis Lua scripts). Terminal states (completed, cancelled, expired) are immutable.

### Anonymous sessions

No user accounts. The API creates an HttpOnly cookie (`wio_session`) and stores a keyed HMAC hash in Redis. Job access is controlled by session → job grants. The raw cookie value never appears in Redis keys or logs.

### Idempotency

All mutation endpoints require an `Idempotency-Key` header. Same key + same payload = cached response. Same key + different payload = 409 conflict.

### The counter

`stats:images_processed` is a persistent Redis integer. It increments exactly once per completed source job via an atomic Lua script that also sets the completed state — preventing double-counting even under duplicate Celery delivery.

### Leases

Workers acquire a Redis lease (`SET NX PX`) before processing. This prevents duplicate work when Celery delivers a task twice. The lease has a TTL and must be renewed during long processing.

## Where to find things

| I want to... | Look at... |
|---|---|
| Add an API endpoint | `api/routes/` → `api/services/` |
| Change business validation | `api/services/conversion_service.py` |
| Change image processing | `conversion/pipeline.py` |
| Change recommendation logic | `recommendations/engine.py` |
| Change generated code output | `codegen/generator.py` |
| Change job state transitions | `jobs/states.py` (transition table) |
| Change Redis data model | `jobs/repository.py` |
| Change S3 key layout | `storage/s3.py` (key helper functions at the bottom) |
| Change environment config | `config.py` (Pydantic Settings) |
| Understand the full product spec | `docs/` (start with docs/README.md) |
| See the implementation prompts | `prompts/README.md` |
