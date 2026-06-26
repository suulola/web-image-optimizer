# Prompt 08: Job Lifecycle API

## Context

The backend can now: create jobs, upload sources, analyze them, run conversions, generate code, and package ZIPs. Jobs transition through all 10 states. The manifest and package are stored in S3. What's missing are the API endpoints that let the frontend poll status, submit conversions, cancel jobs, retry, get manifests, preview code, and download files.

## What to Build

Complete the remaining FastAPI endpoints for the full job lifecycle.

### `routes/jobs.py` — Additional job endpoints

#### Get job status
```
GET /api/v1/jobs/{job_id}
```

Return the sanitized job status. The response shape varies by state:

- **`ready_for_configuration`**: Include source analysis, recommendations, preview link.
- **`queued` / `processing` / `packaging`**: Include progress (`completed_units`, `total_units`, `percent` when meaningful), `can_cancel`, and a safe `retrying` boolean/message when an automatic retry is active. Do not expose raw exception text or internal attempt details.
- **`completed`**: Include progress/result summary, warnings, expiration time, and stable API endpoint links for manifest/code/download operations. Do not persist or return long-lived signed object-storage URLs.
- **`failed`**: Include `failure_category`, `failure_retryable`, safe error message. No stack traces.
- **`cancelled`**: Include safe status message.
- **`expired`**: Include expiration explanation.

**Never return:** internal storage keys, content digests, signed URLs, raw EXIF values, worker attempt data.

Map internal states to a `ui_stage` field: `upload`, `configure`, `process`, `download`, `error`.

#### Stream preview
```
GET /api/v1/jobs/{job_id}/preview
```

- Require session grant.
- Stream the generated preview image (not the original source).
- Set appropriate `Content-Type` (image/webp) and cache headers.
- Return 404 after expiration or if preview doesn't exist.

#### Submit conversion
```
POST /api/v1/jobs/{job_id}/conversion
Idempotency-Key: <uuid>
```

Request body:
```json
{
  "configuration_schema_version": 1,
  "formats": ["avif", "webp", "jpeg"],
  "widths": [400, 800, 1200, 1600, 2400],
  "quality": { "avif": 50, "webp": 75, "jpeg": 80 },
  "jpeg_background": null,
  "confirmed_upscaled_widths": [],
  "image_role": "hero_lcp",
  "sizes": "(max-width: 2400px) 100vw, 2400px",
  "asset_path": "/images/",
  "alt_text": "",
  "decorative": false,
  "include_preload": false,
  "code_targets": ["html", "react", "nextjs", "tailwind"]
}
```

**Server-side validation** (do NOT trust client-only validation):
- Job must be in `ready_for_configuration` state.
- At least one format selected from the supported set.
- At least one width, all positive integers within limits.
- At most the configured unique-width limit (default 8).
- At most the configured format×width variant limit (default 32).
- Quality values are integers 1-100 for lossy formats.
- If source has transparency and JPEG is selected, `jpeg_background` must be a valid hex color.
- Upscaled widths (> source width) must appear in `confirmed_upscaled_widths`.
- `image_role` must be one of: `hero_lcp`, `above_fold`, `below_fold`, `logo_icon`.

On validation pass:
- Normalize formats/widths (dedupe, sort).
- Compute configuration hash.
- Store the immutable validated configuration in the job record.
- Transition to `queued`.
- Enqueue the conversion Celery task.
- Response 202 with `job_id`, `state`, `variant_count`.

Idempotency: Same key + same fingerprint → return original result. Same key + different payload → 409.

#### Cancel job
```
POST /api/v1/jobs/{job_id}/cancel
```

- Allowed in: `uploading`, `analyzing`, `ready_for_configuration`, `queued`, `processing` (if safe).
- Rejected in `packaging` with 409 and message "packaging is already underway."
- Sets the cancellation flag in Redis. Does NOT immediately report as cancelled — wait for worker confirmation.
- Response includes `cancellation_requested: true` and current state.

#### Retry failed job
```
POST /api/v1/jobs/{job_id}/retry
Idempotency-Key: <uuid>
```

- Available only when: state is `failed`, `failure_retryable` is true, source still exists, job not expired, retry budget remains.
- Reuses the immutable validated configuration.
- Transitions from `failed` to `queued`.
- Re-enqueues the conversion task.

#### Get completed manifest
```
GET /api/v1/jobs/{job_id}/manifest
```

- Available only for `completed` and unexpired jobs.
- Returns the **public** manifest (no storage refs, no internal digests, no signed URLs).

#### Render code previews
```
POST /api/v1/jobs/{job_id}/code
```

Request: `{ "asset_path": "/images/", "alt_text": "...", "decorative": false, "sizes": "..." }`

- Uses the same canonical code generator from prompt 07.
- Does NOT persist or log the user-entered alt text, path, or sizes.
- Response includes generated code for each target.

#### Request download
```
POST /api/v1/jobs/{job_id}/downloads
```

Request: `{ "kind": "asset", "asset_id": "..." }` or `{ "kind": "package" }`

- Validates the job is `completed` and unexpired.
- Validates the asset_id exists in the manifest (or package exists).
- Generates a signed S3 URL with 5-minute expiry and correct Content-Disposition filename.
- Response: `{ "url": "...", "filename": "...", "expires_at": "..." }`
- Expired jobs cannot issue new URLs.

### Polling contract

Document the recommended polling intervals in a comment or constant:
- `analyzing`: 1 second
- `queued`, `processing`, `packaging`: 1.5 seconds
- Network failure: exponential backoff up to 10 seconds with jitter
- Stop on terminal states

### Tests

- Integration test: Full flow — upload → analyze → submit conversion → poll until completed → get manifest → download asset → download ZIP.
- Integration test: Submit conversion with invalid width → 422 with field-level error.
- Integration test: Nine unique widths or more than 32 variants under default configuration → 422 with the active limit.
- Integration test: Submit conversion for transparent source with JPEG but no background → 422.
- Integration test: Cancel a queued job → job becomes cancelled.
- Integration test: Cancel during packaging → 409.
- Integration test: Retry a retryable failed job → job re-enters queued.
- Integration test: Get manifest for expired job → 404.
- Integration test: Download for another session's job → 404.
- Integration test: Idempotent conversion submission (same key) → same result.
- Integration test: Different payload with same idempotency key → 409.
- Integration test: Code preview returns valid snippets matching manifest assets.

## Reference Documentation

- `docs/technical-system-specification.md` §10 (all job API endpoints), §11 (polling contract)
- `docs/conversion-and-recommendation-rules.md` §18 (revalidation and overrides)

## Technical Constraints

- The status endpoint must be cheap — read from Redis only, no S3 calls per poll.
- Signed URLs are never stored in Redis, the manifest, or logs.
- The public manifest excludes all internal storage references.
- Server-side validation must not trust client-side validation — re-validate everything.
- Unauthorized and nonexistent jobs always return identical 404 responses.
- Public request bodies must not accept `synthetic_test_job` or any counter-exclusion field.

## Acceptance Criteria

1. The complete flow works end-to-end: upload → analyze → configure → convert → poll → download.
2. Status endpoint returns appropriate data shapes for each state.
3. Conversion submission with invalid data returns 422 with specific field errors.
4. Cancel and retry work correctly with proper state guards.
5. Manifest endpoint returns clean public data with no internal references.
6. Download endpoint returns working signed S3 URLs.
7. Code preview endpoint returns valid snippets that match manifest assets.
8. All integration tests pass.
