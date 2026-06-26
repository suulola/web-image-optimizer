# Prompt 01: Project Scaffolding

## Context

This is a greenfield project. The `docs/` folder contains the reviewed MVP baseline and index in `docs/README.md`. No application code exists yet.

## What to Build

Scaffold a monorepo for the Web Image Optimizer — a web app that converts large raster images into optimized, responsive website asset packages.

### Repository Structure

```
web-image-optimizer/
├── apps/
│   ├── web/                 # Next.js frontend (TypeScript)
│   └── api/                 # FastAPI application (Python)
├── services/
│   └── worker/              # Celery worker entrypoint
├── python/
│   └── web_image_optimizer/
│       ├── __init__.py
│       ├── analysis/        # Source analysis module
│       ├── api/             # FastAPI routes and dependencies
│       ├── codegen/         # Code generation (HTML, React, etc.)
│       ├── conversion/      # Image conversion pipeline
│       ├── jobs/            # Job state machine and lifecycle
│       ├── manifests/       # Manifest construction
│       ├── recommendations/ # Format/width/quality recommendation engine
│       ├── security/        # Session, authorization, validation
│       └── storage/         # S3 and Redis abstraction
├── tests/
│   ├── fixtures/images/     # Test images (added later)
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── docker/
│   ├── Dockerfile.api
│   ├── Dockerfile.worker
│   └── Dockerfile.web
├── docs/                    # Already exists
├── prompts/                 # Already exists
├── docker-compose.yml
├── pyproject.toml
├── CLAUDE.md
└── .gitignore
```

### Docker Compose

Set up local development with:
- **Redis** (persistent, not ephemeral cache) — port 6379
- **MinIO** (S3-compatible object storage) — port 9000, console on 9001
- **API** (FastAPI with uvicorn) — port 8000
- **Worker** (Celery worker)
- **Web** (Next.js dev server) — port 3000

Create a default MinIO bucket called `web-image-optimizer` on startup.

### Python Setup (pyproject.toml)

Use `uv` or `pip` with a `pyproject.toml`. Key dependencies:
- `fastapi` + `uvicorn[standard]`
- `pyvips` (requires system libvips with AVIF/WebP/JPEG/PNG support)
- `celery[redis]`
- `boto3` (S3 client)
- `redis`
- `python-multipart`
- `pydantic-settings`

Dev dependencies:
- `pytest`, `pytest-asyncio`
- `ruff` (linting + formatting)
- `mypy` (type checking)

### Next.js Setup

Initialize `apps/web/` with:
- Next.js (latest stable) with TypeScript
- App Router
- Tailwind CSS
- ESLint + Prettier

Use one Node package manager consistently (prefer npm workspaces unless the repository already standardizes another). Pin the resolved Next.js and Node-compatible dependency versions in the lockfile and record the selected Node and Python versions in `.tool-versions`, `.nvmrc`, or equivalent.

### CLAUDE.md

Create a `CLAUDE.md` at the project root with:
- Project description (one paragraph)
- How to start the dev environment (`docker compose up`)
- How to run Python tests (`pytest`)
- How to run frontend dev server
- How to lint/format (`ruff check`, `ruff format`, `npm run lint`)
- Key architecture: FastAPI API + Celery worker + Next.js frontend + Redis + S3
- Note that `docs/` contains the full product specification
- Link to `docs/README.md` as the documentation entry point

### .gitignore

Include standard ignores for Python (`__pycache__`, `.venv`, `*.pyc`), Node (`node_modules`, `.next`), environment files (`.env`), and IDE files.

## Reference Documentation

- `docs/technical-system-specification.md` §3 (technology decisions), §6 (deployment topology), §27 (repository structure)
- `docs/mvp-scope-and-future-features.md` §6 (technical boundary)

## Technical Constraints

- The API and worker must be separate processes — never combined in production.
- Redis must be persistent (not `allkeys-lru`).
- MinIO bucket must be private (no public access).
- The Dockerfile for the worker must include libvips with AVIF, WebP, JPEG, and PNG encoder support.
- API and worker images must run as non-root users.
- Redis must use a persistent volume and `noeviction` policy for authoritative state.
- Python formatting uses `ruff`. No `black` or `isort` separately.

## Acceptance Criteria

1. `docker compose up` starts all 5 services without errors.
2. FastAPI responds on `http://localhost:8000/health/live` with a 200.
3. Next.js dev server serves on `http://localhost:3000`.
4. MinIO console is accessible at `http://localhost:9001` and the bucket exists.
5. Redis is reachable from the API container.
6. `ruff check python/` runs without errors on the empty package.
7. `pytest` runs (with zero tests passing is fine at this stage).
8. `CLAUDE.md` exists and documents the dev workflow.
9. Exact Python, Node, Python-package, and frontend-package versions are recorded in committed configuration and lockfiles.
