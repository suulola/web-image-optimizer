# Web Image Optimizer MVP Documentation

**Status:** Implementation baseline  
**Reviewed:** June 25, 2026

This folder is the authoritative MVP specification for Web Image Optimizer.

## Document map

1. [Product Requirements](./product-requirements.md) — product problem, goals, users, value, and acceptance summary
2. [MVP Scope and Future Features](./mvp-scope-and-future-features.md) — release boundary, exclusions, milestones, and roadmap
3. [User Flows](./user-flows.md) — end-to-end journeys, alternate paths, recovery, and job states
4. [Functional and Non-Functional Requirements](./functional-and-non-functional-requirements.md) — 241 testable requirements
5. [User Stories and Acceptance Criteria](./user-stories-and-acceptance-criteria.md) — 42 implementation stories
6. [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md) — deterministic image, format, width, quality, fallback, and code rules
7. [Screen-Level UX Specification](./screen-level-ux-specification.md) — screen content, interaction, responsive, validation, and accessibility behavior
8. [Technical System Specification](./technical-system-specification.md) — architecture, APIs, processing, storage, authorization, security, retention, and operations
9. [Test Plan and Test-Image Matrix](./test-plan-and-test-image-matrix.md) — fixtures, verification strategy, release evidence, and launch gates
10. [Storage Lifecycle Policy](./storage-lifecycle-policy.md) — application cleanup and object-storage defense-in-depth retention rules

## MVP baseline

- One static JPEG, PNG, or WebP source per job
- AVIF, WebP, JPEG, and PNG output
- Responsive widths with defaults of at most 8 unique widths and 32 generated variants
- 25 MiB upload, 12,000-pixel dimension, and 80-megapixel defaults
- 256 MiB cumulative generated-image and 512 MiB total temporary-artifact defaults
- Metadata removal, orientation correction, transparency preservation, and explicit JPEG flattening
- HTML, React, Next.js, and Tailwind code generation
- Private S3-compatible storage and on-demand signed downloads
- Next.js frontend, FastAPI API, Celery workers, Redis state/queue, and pyvips/libvips
- Anonymous HTTP-only browser sessions with server-side job grants
- 24-hour completed-job retention and automated cleanup
- Truthful processed-source counter with internal-only synthetic-test exclusion
- WCAG 2.2 AA target

## Conflict resolution

If documents appear to conflict:

1. The MVP scope document controls what is included or excluded.
2. Stable functional and non-functional requirement IDs control release obligations.
3. Conversion rules control deterministic product logic.
4. The UX specification controls user-facing interaction.
5. The technical specification controls implementation contracts.
6. The test plan controls release evidence.

A more specific document may clarify a general one, but it must not silently expand MVP scope. Any intentional scope change must update all affected documents and requirement traceability.

## Evidence-dependent values

These do not block scaffolding or feature development, but must be fixed through implementation benchmarks or provider selection before production launch:

- Exact package versions and production container base
- S3-compatible and managed Redis providers
- libvips and AVIF codec build
- Worker CPU, memory, concurrency, and final timeouts
- Final quality defaults and classification thresholds
- Production rate limits and autoscaling thresholds
- Exact object-storage lifecycle and backup configuration

## Build entry point

Implementation should begin with:

1. Repository and local infrastructure scaffolding
2. Conversion and codec proof
3. Versioned schemas and state machine
4. Upload, analysis, and recommendation API
5. Async conversion, manifest, package, and cleanup pipeline
6. Frontend workflow
7. Hardening and release verification

Tests and fixture creation are part of each slice, not a final phase.
