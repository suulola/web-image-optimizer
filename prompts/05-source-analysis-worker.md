# Prompt 05: Source Analysis Worker

## Context

The monorepo has a working image processing core, Redis job state machine, S3 storage, anonymous sessions, and FastAPI upload API. Uploading a valid image creates a job and transitions it to `analyzing` state. The analysis Celery task is queued but not yet implemented.

## What to Build

Implement the Celery analysis task that decodes, validates, classifies, and previews a source image, then builds format/width recommendations.

### Module: `python/web_image_optimizer/analysis/`

#### `tasks.py` — Celery analysis task

Register a Celery task `analyze_source` that:

1. **Acquires a processing lease** on the job (Redis `SET NX PX`). If another worker already holds it, skip.
2. **Downloads or spools** the source from quarantine S3 (`quarantine/{job_id}/source`) into bounded worker storage rather than requiring one large Python byte string.
3. **Inspects format and animation before applying the supported-static-format gate.** Animated GIF/WebP/APNG receives `animated_image`; static GIF and other unsupported formats receive `unsupported_format`.
4. **Decodes** supported static JPEG, PNG, or WebP content using pyvips.
5. **Validates:**
   - Not animated (reject with `animated_image` failure category)
   - Width and height within limits (reject with `source_too_large`)
   - Total decoded pixels within limit (reject with `source_too_large`)
   - Successfully decodes (reject with `source_unreadable` if corrupt)
6. **Applies EXIF orientation** to determine canonical display dimensions.
7. **Analyzes:**
   - Canonical width and height
   - Aspect ratio
   - Alpha channel presence
   - Meaningful transparency (any non-fully-opaque pixel)
   - Color profile name (if available)
   - Content classification (see below)
8. **Generates a preview:** Resize to a bounded size (e.g., max 800px wide, max 200 KB), encode as WebP with metadata stripped, upload to `jobs/{job_id}/preview/preview.webp`.
9. **Builds recommendations** using the recommendation engine (see below), respecting the configured maximum of eight unique widths.
10. **Stores** the analysis result and recommendations as JSON in the job record.
11. **Transitions** the job from `analyzing` to `ready_for_configuration`.

On failure:
- Transition the job to `failed` with the appropriate failure category.
- Schedule cleanup of the quarantine source.

### Module: `python/web_image_optimizer/recommendations/`

#### `engine.py` — Recommendation engine

Implement the deterministic recommendation rules:

**Format recommendations** (apply the first matching rule):

| Source condition | Preselected formats |
|---|---|
| Meaningful transparency | AVIF, WebP, PNG |
| Likely photograph, no transparency | AVIF, WebP, JPEG |
| Likely graphic/screenshot, no transparency | WebP, PNG |
| Unknown opaque JPEG | AVIF, WebP, JPEG |
| Unknown opaque PNG | WebP, PNG |
| Unknown opaque WebP | WebP (offer others with guidance) |

**Content classification** (rule-based, not AI):

- JPEG source → strong `likely_photograph` signal
- Meaningful transparency → strong graphic/transparency signal (but not proof of non-photographic)
- PNG alone is not sufficient to classify as graphic
- WebP alone is not sufficient to classify
- May also sample color complexity and edge characteristics if feasible, but keep it simple for MVP
- If confidence threshold not met → `unknown`
- The classification is advisory and must never block a valid format choice

**Width recommendations:**

1. Include every preset (400, 800, 1200, 1600) that is ≤ `source_width`.
2. Include `source_width` as the maximum if not already a preset.
3. If `source_width` is within 10% of the largest included preset, keep `source_width` and remove that preset.
4. Deduplicate and sort ascending.
5. If source is narrower than 400px, recommend only `source_width`.

**Quality defaults:** AVIF 50, WebP 75, JPEG 80, PNG lossless.

#### `messages.py` — Recommendation messages

Each recommendation includes:
- A stable reason code (e.g., `photo_modern_with_fallback`, `transparency_preserved`, `classification_uncertain`)
- A short user-facing explanation
- A severity: `info`, `recommended`, `warning`, `confirmation_required`, or `blocking`

The recommendations JSON stored in the job record should look like:

```json
{
  "rule_version": "1",
  "formats": ["avif", "webp", "jpeg"],
  "widths": [400, 800, 1200, 1600, 2400],
  "quality": { "avif": 50, "webp": 75, "jpeg": 80 },
  "classification": "likely_photograph",
  "reason_codes": ["photo_modern_with_fallback"],
  "messages": [
    {
      "code": "photo_modern_with_fallback",
      "text": "Recommended because the image appears photographic and does not use transparency.",
      "severity": "recommended"
    }
  ]
}
```

### Tests

- Unit test all 6 format recommendation rules with matching source conditions.
- Unit test width recommendation examples from the docs:
  - 320px source → [320]
  - 800px → [400, 800]
  - 850px → [400, 850]
  - 1000px → [400, 800, 1000]
  - 2400px → [400, 800, 1200, 1600, 2400]
- Unit test content classification (JPEG → likely_photograph, transparent PNG → not auto-classified as graphic).
- Integration test: Upload a valid JPEG → analysis task runs → job transitions to `ready_for_configuration` with populated analysis and recommendations.
- Integration test: Upload a corrupt file → job transitions to `failed` with `source_unreadable`.
- Integration test: Animated GIF and animated WebP → `animated_image`; static GIF → `unsupported_format`.
- Integration test: Preview exists in S3 after successful analysis.

## Reference Documentation

- `docs/conversion-and-recommendation-rules.md` §4 (evaluation order), §5 (validation), §6 (classification), §7 (format recommendations), §8 (width recommendations), §9 (quality), §17 (messages)
- `docs/technical-system-specification.md` §15 (analysis pipeline), §5.3 (worker responsibilities)

## Technical Constraints

- The analysis task must be idempotent — re-running it for the same source produces equivalent results without creating duplicates.
- Classification must use explainable signals, not remote AI services.
- The preview must not expose the original source — it's a generated, bounded, metadata-stripped derivative.
- A stale worker (lost lease) must not overwrite a newer terminal state.
- Raw EXIF values must not be stored in the recommendations or returned to the frontend.

## Acceptance Criteria

1. Uploading a 2400×1600 JPEG triggers analysis and the job reaches `ready_for_configuration` with correct dimensions, format, and `likely_photograph` classification.
2. A transparent PNG gets AVIF, WebP, PNG recommendations (not JPEG).
3. Width recommendations for an 850px source produce `[400, 850]`.
4. A corrupt file results in a `failed` job with `source_unreadable` category.
5. Animated GIF/WebP input results in `animated_image`; static unsupported input results in `unsupported_format`.
6. The preview is a small WebP in S3, viewable and metadata-free.
7. All unit and integration tests pass.
