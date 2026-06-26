# Prompt 16: Testing & Launch Prep

## Context

The full MVP is built and security-hardened: upload, analyze, configure, convert, package, download, cleanup, counter, all frontend screens, error handling, rate limiting, and web security headers. What remains is comprehensive test coverage and launch preparation.

## What to Build

Build the test suite, test fixtures, and launch-readiness verification. This prompt covers creating the test-image matrix, writing integration and end-to-end tests, accessibility checks, and ensuring the release gates from the test plan can pass.

### Test Fixtures: `tests/fixtures/images/`

Create or generate the complete canonical fixture matrix from `docs/test-plan-and-test-image-matrix.md` §9. The abbreviated tables below are the minimum starting set, not the full release matrix. Use pyvips or ImageMagick in a setup script and do NOT use real personal photos.

#### Valid source fixtures

| Fixture ID | File | Properties |
|---|---|---|
| `IMG-JPEG-PHOTO-01` | `valid/jpeg/photo-landscape.jpg` | 2400×1600, sRGB, opaque, baseline JPEG |
| `IMG-JPEG-SMALL-01` | `valid/jpeg/photo-small.jpg` | 320×213, opaque |
| `IMG-JPEG-850-01` | `valid/jpeg/photo-850.jpg` | 850×567, opaque (near-preset test) |
| `IMG-PNG-ALPHA-01` | `valid/png/graphic-alpha.png` | 1200×800, RGBA with meaningful transparency |
| `IMG-PNG-OPAQUE-01` | `valid/png/graphic-opaque.png` | 1200×800, RGB, sharp edges |
| `IMG-WEBP-LOSSY-01` | `valid/webp/photo-lossy.webp` | 1600×1000, opaque |
| `IMG-WEBP-ALPHA-01` | `valid/webp/graphic-alpha.webp` | 800×600, with transparency |

#### Orientation fixtures

Generate one asymmetric image (e.g., 400×300 with different colored corners) and save 8 versions with EXIF orientations 1–8.

| Fixture ID | Orientation | Expected transform |
|---|---|---|
| `IMG-ORIENT-01` through `IMG-ORIENT-08` | 1–8 | As defined in the test plan |

#### Edge case fixtures

| Fixture ID | File | Purpose |
|---|---|---|
| `IMG-JPEG-META-01` | JPEG with synthetic GPS/device EXIF | Metadata stripping test |
| `IMG-CORR-TRUNCATED-01` | Truncated JPEG | Corrupt file rejection |
| `IMG-CORR-ZERO-01` | Zero-byte file | Corrupt file rejection |
| `IMG-UNSUP-SVG-01` | Simple SVG file | Unsupported format rejection |
| `IMG-ANIM-GIF-01` | Animated GIF (2 frames) | Animation rejection |

Also implement the documented release fixtures for:

- JPEG progressive, grayscale, CMYK, ICC, and metadata cases
- PNG screenshot, opaque alpha, palette, grayscale, 16-bit, interlaced, and metadata cases
- WebP lossless and metadata cases
- Animated WebP and APNG
- Static GIF, HEIC, TIFF, PDF, PSD, renamed text/executable, polyglot, random, corrupt PNG/WebP, excessive metadata, and decompression-bomb cases
- Exact upload byte, dimension, pixel, 8-width, 32-variant, generated-byte, and total-artifact boundaries

#### Filename test cases

Test the safe filename generator with inputs:
- `"Hero Photo.JPG"` → `"hero-photo"`
- `"../../secret.jpg"` → `"secret"`
- `"résumé image.png"` → normalized safe base
- `"---.webp"` → `"image"`
- 100-character filename → truncated to 80
- `"<script>alert('xss')</script>.jpg"` → safe, no script tags

Create a `tests/fixtures/images/manifest.json` documenting each fixture with its ID, path, SHA-256, and expected properties.

### Integration Tests: `tests/integration/`

#### Full pipeline test

```
test_full_pipeline.py
```

- Upload `IMG-JPEG-PHOTO-01` → analyze → submit conversion (AVIF, WebP, JPEG; widths 400, 800, 1200) → poll until completed → verify:
  - 9 assets exist in S3
  - Manifest has 9 entries with correct dimensions and formats
  - ZIP exists and contains all images + examples + README
  - Counter incremented by exactly 1
  - Generated HTML validates (parseable, correct source ordering)
  - Job expiration is set correctly

#### Transparency test

- Upload `IMG-PNG-ALPHA-01` → verify AVIF, WebP, PNG recommended (not JPEG) → submit with JPEG + background `#ffffff` → verify flattened JPEG, preserved alpha in others, manifest records both.

#### Width recommendation test

- Upload `IMG-JPEG-850-01` → verify recommended widths are `[400, 850]` (10% near-source deduplication).
- Upload `IMG-JPEG-SMALL-01` → verify recommended widths are `[320]` only.

#### Cancellation test

- Upload → analyze → submit conversion → immediately cancel → verify state is `cancelled`, no assets downloadable, counter not incremented.

#### Expiration test

- Complete a job with very short retention (override via env) → wait → verify expired state, S3 objects deleted, signed URL renewal fails, counter unchanged.

#### Error handling test

- Upload `IMG-CORR-TRUNCATED-01` → verify `failed` with `source_unreadable`.
- Upload `IMG-UNSUP-SVG-01` → verify `failed` with `unsupported_format`.
- Upload `IMG-ANIM-GIF-01` → verify `failed` with `animated_image`.

#### Authorization test

- Create a job with session A → attempt to access it with session B → verify 404 (not 403).
- Attempt to get manifest for a nonexistent job ID → verify 404 (same shape as unauthorized).

#### Idempotency test

- Submit conversion twice with the same idempotency key → verify same result returned, only one job queued.
- Submit with the same key but different payload → verify 409 conflict.

#### Resource-limit tests

- Verify 8 widths and 32 variants pass under defaults.
- Verify 9 widths and more than 32 variants fail before queueing.
- Verify generated-image and total-artifact byte limits fail safely with no successful partial package.

#### Worker-loss reconciliation test

- Terminate a worker after lease acquisition.
- Verify stale-job reconciliation requeues once within retry budget.
- Verify deterministic keys and atomic finalization prevent duplicate outputs and counter increments.

#### Synthetic counter-exclusion test

- Verify public clients cannot set the synthetic flag.
- Verify the authenticated internal smoke-test mechanism completes a job without incrementing the public count.

### End-to-End Browser Tests: `tests/e2e/`

Use Playwright consistently for browser automation.

#### E2E-01: Happy path

1. Navigate to `/`
2. Upload `IMG-JPEG-PHOTO-01` via file input
3. Verify upload progress and analysis
4. Verify Configure page shows recommendations
5. Accept defaults, click "Convert image"
6. Verify Processing page shows progress
7. Wait for completion
8. Verify Results page shows assets, code tabs, download buttons
9. Copy HTML code and verify clipboard content
10. Download the ZIP

#### E2E-02: Transparent image flow

1. Upload `IMG-PNG-ALPHA-01`
2. Verify JPEG is not preselected
3. Select JPEG, verify background color required
4. Enter `#ffffff`, confirm
5. Convert and verify results include flattening warning

#### E2E-03: Error recovery

1. Upload `IMG-UNSUP-SVG-01`
2. Verify error message mentions SVG is not supported
3. Verify "Choose another image" action works

#### E2E-04: Responsive test

1. Set viewport to 375px width
2. Complete the happy path
3. Verify all screens are usable (no horizontal scrolling, buttons reachable)

### Accessibility Checks

Run automated accessibility checks (e.g., `@axe-core/playwright` or `jest-axe`) on:
- Landing page (initial, uploading, error states)
- Configure page (each section)
- Processing page
- Results page
- Error page (each state)

Verify no critical or serious violations.

### Code Quality Checks

Ensure CI can run:
- `ruff check python/` — Python linting
- `ruff format --check python/` — Python formatting
- `mypy python/` — Python type checking
- `pytest tests/` — all Python tests
- `npm run lint` in `apps/web/` — ESLint
- `npm run build` in `apps/web/` — Next.js production build (catches type errors)
- Verify generated Next.js examples use the pinned-version API and contain no deprecated `priority` prop for Next.js 16+.

### CLAUDE.md update

Update `CLAUDE.md` with:
- How to run the full test suite
- How to run just unit/integration/e2e tests
- How to generate test fixtures
- How to run accessibility checks
- Current test coverage summary

## Reference Documentation

- `docs/test-plan-and-test-image-matrix.md` — all sections, especially §9 (test-image matrix), §10 (output matrix), §11 (verification), §16 (E2E scenarios), §32 (release gates)

## Technical Constraints

- Test fixtures must be generated or public-domain — no personal photos.
- Metadata fixtures use synthetic sentinel values (not real GPS or device data).
- Integration tests run against real Redis and MinIO (in Docker).
- E2E tests run against the full stack (API + worker + frontend).
- Tests must not increment the production counter — use test markers or isolated environments.
- Fixture digests should be recorded and verified in CI.

## Acceptance Criteria

1. All test fixtures are generated and documented in the fixture manifest.
2. Orientation fixtures 1–8 all produce correctly oriented output.
3. The full pipeline integration test passes end-to-end.
4. Cancellation, expiration, and error handling tests pass.
5. Authorization tests confirm no information leakage.
6. At least one E2E browser test completes the full happy path.
7. Automated accessibility checks report no critical violations.
8. All linting, formatting, and type checks pass in CI.
9. `CLAUDE.md` documents how to run everything.
10. The test suite covers the core release gates from the test plan.
11. The requirement traceability report covers all 241 current requirement IDs.
12. Stale-worker recovery, storage-version retention, security headers, synthetic counter exclusion, and per-job resource limits pass.
