# Implementation Prompts

Feed these prompts to Claude Code or Codex **one at a time, in order**. Each prompt builds on the output of the previous ones.

| # | Prompt | What it builds |
|---|---|---|
| 01 | [Project Scaffolding](01-project-scaffolding.md) | Monorepo, Docker Compose, dependencies, tooling |
| 02 | [Image Processing Core](02-image-processing-core.md) | pyvips pipeline: decode, resize, encode, metadata strip |
| 03 | [Storage & Job Model](03-storage-and-job-model.md) | Redis state machine, S3 storage layer, session model |
| 04 | [Upload & Validation API](04-upload-and-validation-api.md) | Job creation, streaming upload, content validation |
| 05 | [Source Analysis Worker](05-source-analysis-worker.md) | Analysis task: classify, preview, recommendations |
| 06 | [Conversion Worker](06-conversion-worker.md) | Conversion task: process all outputs, manifest |
| 07 | [Code Generation & Packaging](07-code-generation-and-packaging.md) | HTML/React/Next.js/Tailwind generators, ZIP |
| 08 | [Job Lifecycle API](08-job-lifecycle-api.md) | Status polling, cancel, retry, downloads |
| 09 | [Cleanup & Counter](09-cleanup-and-counter.md) | Expiration, deletion, processed-image counter |
| 10 | [Frontend: Landing & Upload](10-frontend-landing-upload.md) | Landing page, upload flow, trust messaging |
| 11 | [Frontend: Configure](11-frontend-configure.md) | Progressive config sections, autosave |
| 12 | [Frontend: Processing](12-frontend-processing.md) | Processing page, polling, cancellation |
| 13 | [Frontend: Results](13-frontend-results.md) | Results page, code tabs, downloads |
| 14 | [Frontend: Errors & Expired](14-frontend-errors-expired.md) | Error states, expired, lost access |
| 15 | [Security & Hardening](15-security-and-hardening.md) | Rate limiting, CSRF, headers, escaping |
| 16 | [Testing & Launch Prep](16-testing-and-launch-prep.md) | Test fixtures, integration tests, e2e, a11y |

All prompts reference the `docs/` folder for detailed specifications. Start with `docs/README.md`, which defines document precedence and the implementation baseline.

## Execution rules

- Run prompts one at a time and complete their tests before continuing.
- Read the referenced documentation sections before editing code.
- Preserve earlier behavior unless the current prompt explicitly changes it.
- Pin exact resolved dependency versions and commit lockfiles; do not leave floating production dependencies.
- When a prompt exposes a new configuration value or schema field, update shared schemas, environment examples, and documentation generated from code.
- Tests and fixture work ship with each prompt; Prompt 16 expands and verifies coverage rather than adding all tests for the first time.
