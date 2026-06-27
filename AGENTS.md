# Web Image Optimizer

Web Image Optimizer is a Next.js, FastAPI, Celery, Redis, and S3-compatible application that converts one static JPEG, PNG, or WebP source into optimized responsive image assets, generated integration code, and a temporary downloadable package.

## Development workflow

- Start the complete environment: `docker compose up --build`
- Run Python tests: `uv run pytest`
- Run pyvips tests (need libvips): `docker compose run --rm --no-deps --user root --entrypoint /bin/sh -v $(pwd)/tests:/app/tests:ro worker -c 'UV_CACHE_DIR=/tmp/uv-cache uv sync --frozen && pytest tests/'`
- Run the frontend locally: `npm run dev`
- Lint Python: `uv run ruff check python/ apps/api services/worker tests`
- Format Python: `uv run ruff format python/ apps/api services/worker tests`
- Lint the frontend: `npm run lint`
- Format the frontend: `npm run format`

## Iteration tracking

- After completing each prompt or implementation iteration, update `DONE.md`.
- Each entry should include the date, prompt/task name, completed work, and validation performed.
- Keep `DONE.md` factual and concise; it is the project handoff log for future agents and maintainers.

## Frontend styling

- Use the Tailwind v4 CSS-first token setup in `apps/web/app/globals.scss` for design tokens and reusable component classes.
- Keep brand colors, semantic colors, gradients, shadows, radii, focus rings, typography patterns, and repeated surface/button styles out of JSX.
- Do not add hardcoded hex/rgb values, arbitrary visual classes, or inline style values for stable design decisions in components.
- JSX may keep layout-only utilities such as grid, flex, spacing, sizing, and responsive column rules when they are local to the component structure.
- Inline `style` is acceptable only for truly dynamic runtime values, such as progress width or calculated geometry.

## Architecture

- `apps/web`: Next.js App Router frontend
- `apps/api`: FastAPI process; public HTTP API only
- `services/worker`: separate Celery worker process
- `python/web_image_optimizer`: shared Python application package
- Redis: persistent job state, grants, queue, leases, and durable counter
- MinIO/S3: private temporary source and output objects

The API follows a layered pattern: **routes** (thin HTTP handlers) → **services** (business logic) → **repositories** (Redis/S3 data access). See [CONTRIBUTING.md](CONTRIBUTING.md) for the full developer guide with architecture diagrams, request lifecycle, and "where to find things" reference.

The API must never run CPU-heavy image conversion. Workers must not expose public routes.

The authoritative product specification is in `docs/`. Start with [docs/README.md](docs/README.md) for document precedence and the MVP baseline. Run implementation prompts from [prompts/README.md](prompts/README.md) in order.
