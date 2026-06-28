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

## 2026-06-26 — Prompt 05: Source Analysis Worker

- Added the Celery source-analysis task registered as `web_image_optimizer.analysis.analyze_source`.
- Added analysis lease acquisition and stale-lease guarding before writing analysis results or failure state.
- Added quarantine-source download into worker temporary storage and pyvips-based static JPEG, PNG, and WebP decoding.
- Added container-level animated/unsupported detection before the supported-static-format gate, including animated GIF/WebP/APNG handling and static GIF rejection.
- Added source validation for decoded dimensions and pixel limits.
- Added canonical source analysis fields: decoded format, width, height, aspect ratio, alpha presence, meaningful transparency, color profile marker, and animation flag.
- Added bounded WebP preview generation and upload to `jobs/{job_id}/preview/preview.webp`.
- Added deterministic recommendation engine for source classification, format defaults, responsive widths, quality defaults, reason codes, and user-facing recommendation messages.
- Added failed-analysis handling for `animated_image`, `unsupported_format`, `source_unreadable`, and `source_too_large`, including cleanup scheduling metadata.
- Updated the worker to register the real analysis task instead of the Prompt 04 placeholder.
- Updated the conversion pipeline file loader to support random-access loading for analysis paths that need repeated reads.
- Added unit tests for recommendation rules, width examples, classification, quality defaults, and messages.
- Added integration tests for successful JPEG analysis, transparent PNG recommendations, corrupt source failure, animated GIF/WebP failure, static GIF rejection, and preview creation.
- Verified recommendation unit tests pass: `10 passed`.
- Verified the local full test suite passes: `153 passed, 4 skipped` where skipped tests require native host libvips.
- Rebuilt the Docker API and worker images and verified source analysis end-to-end inside the worker container against Redis and MinIO.

## 2026-06-26 — Prompt 06: Conversion Worker

- Added the Celery conversion task registered as `web_image_optimizer.conversion.run_conversion`.
- Added immutable conversion-configuration loading from the job record, including formats, widths, quality, JPEG background, upscaling confirmations, image role, and sizes.
- Added conversion lease acquisition and stale-lease checks before state commits.
- Added resource-limit validation for maximum unique widths and format-width variants.
- Added queued-to-processing transition, progress tracking, and generated-image byte tracking.
- Added source download from quarantine storage and canonical pyvips loading with orientation applied.
- Added format × width processing where every resize derives from the canonical source image.
- Added deterministic asset IDs from job ID, configuration hash, format, and width.
- Added safe output filename generation and S3 upload to `jobs/{job_id}/outputs/{asset_id}/{safe-filename}`.
- Added output verification for object existence, positive byte size, decodability, expected dimensions, and expected format signature.
- Added cooperative cancellation before processing and before packaging, with partial-output cleanup.
- Added generated-image byte-limit failure handling with partial-output and manifest cleanup.
- Added manifest builder utilities for fallback selection, default asset selection, asset ordering, and progress calculations.
- Added canonical internal manifest draft upload to `jobs/{job_id}/manifest/manifest.json`.
- Added a packaging interface that intentionally reports `packaging_not_implemented` until Prompt 07 implements ZIP packaging and final completion.
- Added unit tests for fallback selection, asset ordering, and progress calculation.
- Added integration tests for JPEG conversion, transparent PNG-to-JPEG flattening, cancellation, resource-limit rejection, and output-limit failure.
- Verified manifest unit tests pass: `4 passed`.
- Verified the local full test suite passes: `157 passed, 5 skipped` where skipped tests require native host libvips.
- Rebuilt the Docker API and worker images and verified conversion end-to-end inside the worker container against Redis and MinIO.

## 2026-06-26 — Prompt 07: Code Generation & ZIP Packaging

- Added the pure code generation module for HTML `<picture>`, responsive `<img>`, preload, React, Next.js Image, Tailwind HTML, and Tailwind React examples.
- Added HTML and JSX escaping helpers and deterministic suggested `sizes` generation.
- Added role-aware loading attributes for hero/LCP, above-fold, below-fold, and logo/icon use cases.
- Added ZIP packaging that includes generated images, example code, and `README.txt`, excludes the original upload, validates entry paths, detects duplicates, and enforces the package artifact limit.
- Added package metadata to the final manifest: filename, size, storage reference, and ZIP entries.
- Integrated packaging into the conversion worker so successful conversion now finalizes jobs as `completed`.
- Preserved duplicate finalization idempotency and trusted synthetic job behavior so public counters are not over-counted.
- Removed the Prompt 06 placeholder packaging module.
- Added code generation, README, package-limit, ZIP-content, duplicate-finalization, and synthetic-job tests.
- Verified Prompt 6 before starting Prompt 7: Ruff, mypy, manifest unit tests, and worker task registration passed.
- Verified Prompt 7: codegen unit tests pass (`10 passed`), full local test suite passes (`167 passed, 5 skipped`), Ruff check/format check pass, mypy passes, `git diff --check` passes, live API readiness passes, worker task registration passes, and container conversion-to-ZIP packaging smoke passes.

## 2026-06-26 — Prompt 08: Job Lifecycle API

- Added sanitized job status polling at `GET /api/v1/jobs/{job_id}` with state-specific response shapes, UI stage mapping, and polling interval constants.
- Added preview streaming at `GET /api/v1/jobs/{job_id}/preview` using the generated WebP preview only.
- Added conversion submission at `POST /api/v1/jobs/{job_id}/conversion` with server-side validation, normalization, idempotency, immutable configuration storage, configuration hashing, and conversion task enqueueing.
- Added cancellation at `POST /api/v1/jobs/{job_id}/cancel` with state guards and packaging rejection.
- Added retry at `POST /api/v1/jobs/{job_id}/retry` for retryable failed jobs with source-existence, expiration, budget, idempotency, and enqueue checks.
- Added public manifest retrieval at `GET /api/v1/jobs/{job_id}/manifest` with storage references and internal hashes removed.
- Added code preview rendering at `POST /api/v1/jobs/{job_id}/code` using the canonical Prompt 07 generator without persisting preview inputs.
- Added signed download URL issuance at `POST /api/v1/jobs/{job_id}/downloads` for individual assets and ZIP packages.
- Carried asset path, alt text, decorative flag, preload preference, and code targets through validated conversion configuration into manifests and ZIP example generation.
- Added integration tests for ready status/preview, conversion idempotency/conflict, width/variant validation, transparent JPEG background validation, cancel guards, retry, public manifest sanitization, code preview, signed downloads, expiration, and cross-session authorization.
- Verified Prompt 7 before starting Prompt 8: codegen unit tests passed (`10 passed`) and Ruff passed.
- Verified Prompt 8: lifecycle API integration tests pass (`9 passed`), full local test suite passes (`176 passed, 5 skipped`), Ruff check/format check pass, mypy passes, `git diff --check` passes, Docker API/worker rebuild succeeds, live API readiness passes, and worker task registration passes.

## 2026-06-26 — Prompt 09: Cleanup, Retention & Counter

- Added the cleanup worker module with Celery tasks for artifact cleanup and stale-job reconciliation.
- Added Celery Beat schedules for cleanup every 5 minutes and stale-job reconciliation every 1 minute.
- Added a Docker `beat` service and configured its schedule file under `/tmp` for the non-root container user.
- Added cleanup retention settings for failed artifacts, abandoned analyzed jobs, tombstones, cleanup locks, stale queued jobs, and max processing attempts.
- Added repository cleanup helpers for safe job iteration, per-job cleanup locks, sensitive-field removal, and minimal expired tombstone replacement.
- Added cleanup behavior for expired completed jobs, failed/cancelled jobs due for cleanup, abandoned uploads, abandoned analyzed jobs, stale queued jobs, and stale processing jobs.
- Added the public processed-image counter endpoint at `GET /api/v1/stats/images-processed`.
- Updated expired job status copy to return the Prompt 09 safe message without asset details or download links.
- Added MinIO best-effort 72-hour lifecycle rules for `quarantine/` and `jobs/` prefixes and documented the object-storage lifecycle policy.
- Added integration tests for completed-job cleanup, failed-job cleanup, abandoned uploads, cleanup idempotency, stale processing requeue, stats endpoint success/failure isolation, and public synthetic-flag protection.
- Verified Prompt 8 before starting Prompt 9: lifecycle API integration tests passed (`9 passed`) and Ruff passed.
- Verified Prompt 9: cleanup/counter integration tests pass (`6 passed`), full local test suite passes (`182 passed, 5 skipped`), Ruff check/format check pass, mypy passes, `git diff --check` passes, Docker API/worker/beat rebuild succeeds, live API readiness passes, stats endpoint responds, and cleanup task registration passes.

## 2026-06-26 — Prompt 10: Frontend Landing & Upload Page

- Added the shared frontend API client at `apps/web/lib/api.ts` for session creation, config, processed-image stats, job creation, upload with progress, and status polling.
- Added upload UI components: `UploadZone`, `ProgressBar`, `ErrorMessage`, and `PrivacyStatement`.
- Replaced the placeholder landing page with the full upload flow: hero content, active backend limits, counter, drag/drop upload, file picker, local validation, upload progress, cancellation, analysis polling, and navigation to `/jobs/{jobId}/configure`.
- Added client-side validation for multiple files, SVG, unsupported client-reported types, upload byte limits, and local image dimensions.
- Added accessible live-region messaging, error focus handling, keyboard-accessible file picker, visible privacy statement, and mobile-first layout.
- Updated the root layout with the minimal application shell: header, descriptor, footer, and no account controls.
- Applied a distinct editorial/natural visual direction using warm paper tones, emerald accents, rounded surfaces, and focused upload-area hierarchy.
- Verified Prompt 10: frontend Prettier check passes, ESLint passes, Next production build passes, backend Ruff check passes, browser smoke confirms hero/upload/privacy/steps/limits/counter render through the live `/api` rewrite.

## 2026-06-26 — Prompt 10 Follow-up: Design Token Refactor

- Moved frontend visual constants into Tailwind v4 CSS-first `@theme` tokens and reusable component classes in `apps/web/app/globals.scss`.
- Replaced hardcoded brand colors, shadows, gradients, radii, focus rings, and repeated surface styles in the landing page, shell, upload, progress, error, and privacy components.
- Kept one-off layout structure in JSX while centralizing reusable design decisions in the stylesheet.
- Added the frontend styling convention to `AGENTS.md` and `CLAUDE.md` so future agents avoid inline and hardcoded visual styling.
- Verified the refactor: frontend Prettier check passes, ESLint passes, and Next production build passes.

## 2026-06-26 — API Docs Versioning and Swagger Cleanup

- Moved FastAPI Swagger UI and OpenAPI JSON to versioned paths: `/api/v1/docs`, `/api/v1/redoc`, and `/api/v1/openapi.json`.
- Kept infrastructure health endpoints unversioned at `/health/live` and `/health/ready`.
- Added explicit OpenAPI route tags for Health, Session, Configuration, Jobs, and Statistics so Swagger no longer groups endpoints under `default`.
- Added a regression test that verifies versioned docs paths and OpenAPI tag grouping.
- Verified the cleanup: API docs test passes, upload API test slice passes, and Ruff check passes.

## 2026-06-26 — Frontend Upload Structure and Polling Cleanup

- Split landing upload orchestration out of `apps/web/app/page.tsx` into `apps/web/hooks/useUploadIntake.ts`.
- Moved upload validation, upload error mapping, shared upload types, and number/byte formatting into focused `apps/web/lib` modules.
- Reduced the landing page component to layout/composition while preserving the Prompt 10 upload flow.
- Made analysis polling abort-aware so polling stops on unmount or upload cancellation and avoids stale aborts resetting newer upload state.
- Verified the cleanup: frontend Prettier check passes, ESLint passes, and Next production build passes.

## 2026-06-26 — API Response Model Cleanup

- Added explicit Pydantic response models for health, session, config, stats, job creation, upload, job status, conversion submission, cancellation, retry, manifest, code preview, and signed downloads.
- Updated FastAPI route decorators and return annotations so OpenAPI references named response schemas instead of generic object schemas.
- Tightened job route handler return types so routes return concrete response models instead of `dict[str, Any]` service dictionaries.
- Preserved existing response payload shapes by excluding `None` fields from state-dependent job status responses.
- Extended the API docs regression test to assert versioned docs, route tags, and named response schema references for key endpoints.
- Verified the cleanup: Ruff check passes, mypy passes, and the full pytest suite passes with expected host-libvips skips.

## 2026-06-26 — Claude Design Landing Implementation

- Implemented the supplied `Web Image Optimizer.dc.html` direction for the landing/upload screen.
- Replaced the previous shell header with a floating island navigation that includes app identity, docs/how-it-works links, and the processed-image counter.
- Reworked the hero into an editorial layout with DM Serif Display and Manrope typography, output format pills, compact privacy messaging, redesigned upload card, workflow stepper, and simplified footer.
- Preserved the existing upload intake behavior, validation, progress, cancellation, analysis polling, accessibility live region, and backend API integration.
- Kept visual styling in SCSS stylesheet classes and theme tokens instead of inline JSX styles or Tailwind arbitrary-value classes.
- Verified the implementation: frontend Prettier check passes, ESLint passes, Next production build passes, and a local render smoke check on port 3001 confirms the new landing elements render.

## 2026-06-26 — Frontend Stylesheet SCSS Migration

- Renamed the frontend global stylesheet from `apps/web/app/globals.css` to `apps/web/app/globals.scss`.
- Updated the Next root layout to import the SCSS file and switched the Tailwind entrypoint to SCSS-native `@use "tailwindcss"`.
- Added `sass` as a direct web workspace development dependency.
- Updated `AGENTS.md` and `CLAUDE.md` styling guidance to reference `globals.scss`.
- Verified the migration: frontend Prettier check passes, ESLint passes, Next production build passes, and no stale `globals.css` references remain.

## 2026-06-26 — SCSS-Native Stylesheet Cleanup

- Refactored `apps/web/app/globals.scss` from plain CSS-in-SCSS into SCSS-native structure.
- Added shared SCSS variables, breakpoint mixins, reusable shape/stack mixins, and an output-pill map that generates the format variant classes.
- Nested component selectors by UI block for navigation, output pills, privacy, upload, file state, errors, buttons, workflow, and progress styles.
- Removed duplicated `error-badge` color declaration while preserving the rendered design intent.
- Verified the cleanup: frontend Prettier check passes, ESLint passes, and Next production build passes.

## 2026-06-26 — Prompt 11: Frontend Configure Page

- Added the `/jobs/[jobId]/configure` route and a client Configure screen with six progressive sections: output formats, responsive sizes, quality, image role, code preferences, and review/convert.
- Added typed frontend conversion API support and configure-state helpers for defaults, validation, autosave, restoration, section summaries, and conversion payload construction.
- Preselects source recommendations, restores compatible local settings, revalidates restored values, and avoids storing image bytes, signed URLs, credentials, or EXIF values.
- Implemented format warnings, transparent-source JPEG background confirmation, responsive width limits, variant-count validation, custom width entry, upscaling confirmation dialog, quality presets/advanced values, loading-role behavior previews, code preferences, grouped warnings, and focused error summary behavior.
- Added SCSS-native configure-page styles in `globals.scss` while keeping visual decisions out of JSX.
- Included safe `display_filename` and `size_bytes` in ready job status responses so the Configure sidebar can show required source metadata.
- Verified Prompt 11: frontend Prettier check passes, ESLint passes, Next production build passes, lifecycle API integration tests pass (`9 passed`), Ruff check passes for touched backend files, `git diff --check` passes, and no unsupported hardcoded TSX styling was introduced.

## 2026-06-26 — Prompt 11 Follow-up: React Query and Configure Refactor

- Added TanStack React Query and a root `QueryClientProvider` for frontend server state.
- Moved Configure API loading and conversion submission into `useConfigureJob`.
- Moved Configure draft state, autosave, progressive section state, width handling, sizes recalculation, and validation orchestration into `useConfigureForm`.
- Split the former monolithic `ConfigurePage` into focused configure components for the source summary, live summary, section shell, format, width, quality, role, code preferences, review, and upscaling dialog.
- Fixed the upscaling dialog so native dialog close/Escape synchronizes React state.
- Fixed width removal so stale confirmed-upscaled markers are removed from local state.
- Fixed server validation field routing so `formats` errors return to the formats section instead of widths.
- Added `sizesEdited` tracking so default `sizes` updates when widths or role change, while preserving manually edited `sizes`.
- Rechecked frontend source sizes; no page/component remains in the previous 1,000+ line range.
- Verified the refactor: frontend Prettier check passes, ESLint passes, Next production build passes, lifecycle API integration tests pass (`9 passed`), Ruff check passes for touched backend files, `git diff --check` passes, and no unsupported hardcoded TSX styling was introduced.

## 2026-06-26 — Frontend API State React Query Alignment

- Migrated Landing/Upload config loading, processed-image counter loading, job creation, and analysis status polling to React Query queries/mutations.
- Kept the centralized API client as the transport layer; React Query now owns frontend server-state orchestration while `fetch` remains encapsulated in `apps/web/lib/api.ts`.
- Kept `XMLHttpRequest` for source upload transport because the upload UI requires progress events.
- Verified the alignment: frontend Prettier check passes, ESLint passes, Next production build passes, and source scan shows frontend API calls are routed through React Query hooks except the explicit upload-progress transport.

## 2026-06-26 — Prompt 12: Frontend Processing Page

- Added the `/jobs/[jobId]/processing` route with a client Processing screen for queued, processing, and packaging states.
- Added React Query job polling with 1.5-second active-state polling, bounded jittered retry backoff for temporary failures, terminal-state stop behavior, and lost-access navigation.
- Added factual stage labels, determinate progress only when backend work units exist, indeterminate stage progress otherwise, source preview, safe filename, requested formats, widths, total asset count, and server-continuation reassurance.
- Added cancellation behavior for queued and processing states, including a native confirmation dialog for active processing and disabled cancellation messaging during packaging.
- Extended process-state status responses with safe source metadata, preview link, and sanitized conversion summary so browser refresh can restore the Processing screen without local state.
- Verified Prompt 12: frontend Prettier check passes, ESLint passes, Next production build passes, lifecycle API integration tests pass (`9 passed`), and Ruff check passes for touched backend files.

## 2026-06-26 — Prompt 12 Cleanup: Processing Helpers

- Moved processing stage constants, process-state type guard, progress/stage labels, preview URL formatting, output summary formatting, dimensions formatting, and cancellation error mapping into `apps/web/lib/processing.ts`.
- Kept `ProcessingPage` focused on rendering, routing side effects, mutation calls, and dialog state.
- Verified the cleanup: frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-26 — Prompt 12 Update: SSE Processing Status

- Replaced active Processing-page interval polling with an SSE-first status stream at `GET /api/v1/jobs/{job_id}/events`.
- Added Redis Pub/Sub job-change notifications from client-visible job mutations so active streams wake on real state/progress changes instead of every browser polling repeatedly.
- Kept `GET /api/v1/jobs/{job_id}` as the restore/fallback endpoint for refresh, reconnect recovery, unsupported EventSource clients, and non-stream status reads.
- Added a frontend `useJobStatusStream` hook that performs one initial React Query status fetch, subscribes with `EventSource`, updates the React Query cache from `status` events, and falls back to 1.5-second polling only when EventSource is unavailable.
- Added low-frequency SSE heartbeat/refresh behavior so missed best-effort Pub/Sub events self-heal without reverting to high-frequency polling.
- Verified the update: frontend Prettier check passes, ESLint passes, Next production build passes, lifecycle/storage integration test slices pass (`19 passed`), and Ruff check passes for touched backend files.

## 2026-06-26 — Prompt 13: Frontend Results Page

- Added the `/jobs/[jobId]/results` route and a structured Results screen for completed jobs.
- Added typed frontend support for public manifest retrieval, code preview rendering, and signed asset/package downloads.
- Added completion header, exact expiration messaging, output metrics, persistent warnings, grouped generated-asset table/cards, per-row download actions, and package download action.
- Added server-rendered implementation-code tabs for HTML, React, Next.js, and Tailwind with editable asset path, alt text/decorative state, and `sizes` values that debounce through the canonical code endpoint.
- Added accessible tablist keyboard behavior, selectable scrollable code blocks, copy-to-clipboard feedback with live-region announcement, and manual-copy fallback messaging.
- Added results helper logic for precise byte display, per-asset savings labels, smallest-at-width detection, warning derivation, localized dates, and code tab mapping.
- Verified Prompt 13: frontend Prettier check passes, ESLint passes, Next production build passes, lifecycle API integration tests pass (`10 passed`), Git whitespace checks pass, and no unsupported hardcoded TSX styling was introduced.

## 2026-06-26 — Prompt 14: Frontend Error and Expired States

- Added the `/jobs/[jobId]/error` route and a shared job error screen for retryable failures, terminal failures, cancelled jobs, expired jobs, lost access, and service-unavailable states.
- Made the error screen fetch authoritative job status and derive content from server state, failure category, and retryability instead of trusting query parameters.
- Added frontend retry support through `POST /api/v1/jobs/{job_id}/retry`, with successful retries returning the user to Processing.
- Updated Configure and Results stale-state handling so terminal, expired, lost-access, and unavailable states route to the shared error page; active/completed states redirect to their authoritative screen.
- Added a Configure preview fallback placeholder so missing preview images do not block configuration.
- Preserved Landing's config-failure behavior: upload remains disabled until active service limits load, with an inline retry action.
- Verified Prompt 14: frontend Prettier check passes, ESLint passes, Next production build passes, lifecycle API integration tests pass (`10 passed`), Git whitespace checks pass, and no unsupported hardcoded TSX styling was introduced.

## 2026-06-26 — Configure Header Layout Cleanup

- Reworked the Configure page header so navigation/actions are grouped in a top action row and the title/subtitle read as one aligned copy block.
- Moved the reset button sizing into SCSS with the existing button token class instead of keeping stable visual sizing in JSX.
- Verified the cleanup: frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-26 — Configure Step Progression Cleanup

- Changed Configure section progression into a guided accordion: advancing from a step closes the current section and opens the next section.
- Removed forced scroll-on-focus during step advancement to avoid the visible layout jump when sections collapse and expand.
- Replaced generic `Continue` buttons with contextual next-step labels such as `Next: responsive sizes` and `Next: review and convert`.
- Moved the step action button sizing into SCSS instead of keeping stable visual sizing in JSX.
- Verified the cleanup: frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-26 — Configure Code Preferences Layout Cleanup

- Changed Code preferences from a responsive multi-column grid to a single-column form stack so `sizes`, asset path, alt text, and decorative checkbox each occupy their own row.
- Kept the Quality section's responsive multi-column input layout unchanged.
- Prevented checkbox inputs inside form grids from inheriting text-input border and padding styles.
- Verified the cleanup: frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-26 — Configure Fixed Workspace Revert

- Reverted the desktop fixed-workspace layout because it made the Configure screen feel cramped and caused poor clipping/stacking behavior.
- Restored normal document scrolling with the source summary sidebar using the prior sticky behavior.
- Kept the header grouping, guided accordion progression, and Code preferences row layout changes.

## 2026-06-26 — Configure Confirmation Dialogs and Review Edit Fix

- Fixed `Edit a section` in the Review step so it opens and scrolls to the first section with a warning/error, falling back to Output formats when there is nothing specific to fix.
- Added an in-page confirmation dialog for converting the image, resetting settings, and choosing a different image.
- Replaced `Reset to recommendations` action wording with `Reset to defaults`.
- Removed native browser confirmation from Configure reset/leave flows in favor of the shared modal.
- Verified the cleanup: frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-26 — Browser-Reachable Download URLs

- Added `S3_PUBLIC_ENDPOINT_URL` so S3/MinIO operations can keep using Docker's internal `http://minio:9000` endpoint while browser-facing presigned download URLs use a reachable public endpoint.
- Configured Docker Compose local development to return download URLs with `http://localhost:9000`.
- Added a focused unit test that verifies presigned URLs use the configured public endpoint.
- Verified the fix: focused storage/API tests pass where local services are available (`9 passed, 4 skipped`), Ruff check passes, Ruff format check passes, and Git whitespace checks pass.

## 2026-06-27 — Configure Confirmation Modal Centering

- Centered the Configure confirmation dialog in the viewport using explicit native-dialog positioning.
- Added viewport-height bounds and internal overflow handling so long modal content remains usable.
- Verified the fix: frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — Upload Layout Stability and Privacy Link

- Reserved space for the upload status area so file selection, upload progress, and analysis messaging do not shift the upload card layout as they appear.
- Changed the privacy pill's `Learn more` text from non-interactive text into a real anchor.
- Added a privacy details card as the `Learn more` destination.
- Verified the fix: frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — Production Docker Compose Deployment Files

- Added a production Next.js Dockerfile that builds the web app and runs `next start` instead of the local development server.
- Added a production Docker Compose file for Caddy, web, API, worker, beat, Redis, MinIO, and MinIO bucket initialization.
- Added a Caddyfile example with separate app and files domains for app traffic and browser-reachable signed downloads.
- Added a production environment example and Hetzner deployment guide.
- Verified the production Compose config parses and the production web Docker image builds and serves the app.

## 2026-06-27 — Production API Rewrite Build Fix

- Passed `API_ORIGIN` and `NEXT_PUBLIC_API_BASE_URL` into the production web image at build time so Next.js rewrites target the API container instead of `localhost`.
- Added matching build args to the production Docker Compose web service.
- Verified the production Compose config parses, the production web Docker image builds, and Git whitespace checks pass.

## 2026-06-27 — Dedicated Privacy Page

- Added a dedicated `/privacy` page covering uploaded files, temporary retention, download links, session cookies, and MVP data-handling limits.
- Removed the inline privacy detail card from the homepage upload column.
- Updated the homepage privacy pill and global footer to link to `/privacy`.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — How It Works and Roadmap Pages

- Added a dedicated `/how-it-works` page explaining the upload, analysis, configuration, conversion, packaging, and retention flow.
- Added a dedicated `/roadmap` page listing planned product, workflow, export, and production-hardening improvements beyond the MVP.
- Updated the homepage navigation and global footer to link to the new pages.
- Added reusable information-page SCSS classes for process rails, roadmap grids, and informational panels.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — Roadmap Page Simplification

- Simplified `/roadmap` from grouped grid cards into a single planned-additions list.
- Removed the “Deliberately not in the MVP” section.
- Removed now-unused roadmap grid styling.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — Roadmap Copy Cleanup

- Rewrote the `/roadmap` hero heading and lede to use simpler product language.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — Roadmap Suggestion Note

- Added checkmarks beside each planned roadmap item.
- Added a feature-suggestion note with a mail link to `oluwaseyisuulola@gmail.com`.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — Confirmation Dialog Opaque Surface

- Changed the Configure confirmation dialog surface from the shared translucent panel background to the solid surface token so underlying content no longer shows through the modal.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — Confirmation Dialog Cancel Action

- Changed the Configure confirmation dialog secondary action from “Keep current settings” to “Cancel” so each modal has one primary action and one clear close action.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — Processed Counter Display Baseline

- Changed the homepage processed-image counter display to start from a base of 100 while preserving the backend counter as the source of real increments.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — Architecture Page

- Added a dedicated `/architecture` page with concise C4 architecture notes and SVG diagrams.
- Added the architecture page link to the global footer only.
- Copied the C4 SVG diagrams into the web public assets folder for direct static serving.
- Updated the Level 3 API component diagram route labels to better match the current API shape.
- Kept PNG diagram exports in `docs/diagrams`; they are not referenced by the site and do not affect runtime website performance.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-27 — C4 Diagram Cleanup

- Simplified Level 2 connector labeling to remove overlapping text around Redis, object storage, worker, and cleanup relationships.
- Rerouted the Level 2 external destination arrow outside the application boundary so it no longer cuts through internal containers.
- Rerouted the Level 3 Celery queue relationship so it no longer crosses service text or repository labels.
- Synced the corrected SVG diagrams into the web public architecture assets.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-28 — Level 3 Diagram Simplification

- Removed the Level 3 support row for Dependencies, Error Handler, and Response Builder to reduce visual crowding.
- Rerouted the affected route arrow directly to the service layer.
- Synced the simplified Level 3 SVG into the web public architecture assets.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.

## 2026-06-28 — Unused Diagram Export Cleanup

- Removed unreferenced PNG exports from `docs/diagrams`; the architecture page serves the smaller SVG assets.
- Kept the SVG diagrams in both `docs/diagrams` and `apps/web/public/architecture` because the docs source and website runtime each need their own copy.
- Verified no remaining references to the removed PNG filenames exist.
- Verified the frontend Prettier check passes, ESLint passes, Next production build passes, and Git whitespace checks pass.
