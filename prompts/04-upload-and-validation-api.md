# Prompt 04: Upload & Validation API

## Context

The monorepo has a working image processing core (pyvips pipeline), Redis job state machine with atomic transitions, S3 storage layer, and anonymous session model. Docker Compose runs all services.

## What to Build

Build the FastAPI endpoints for session creation, product configuration, job creation, and source upload with streaming validation.

### Module: `python/web_image_optimizer/api/`

#### `app.py` — FastAPI application

Create the FastAPI app with:
- `/api/v1` prefix for all routes
- JSON responses with `application/json`
- Error responses with `application/problem+json` format
- `X-Request-ID` header handling (accept from client, generate if absent, return in response)
- `Cache-Control: no-store` on all mutation responses
- CORS middleware (configured for same-origin; cross-origin settings deferred to prompt 15)
- Health endpoints outside the versioned prefix

#### `health.py` — Health checks

```
GET /health/live   → 200 if the event loop responds
GET /health/ready  → 200 if Redis is reachable, config is loaded, and S3 credentials work
```

Worker readiness (checked separately) also requires libvips encoders.

#### `routes/session.py` — Session management

```
POST /api/v1/session
```

- Create or refresh an anonymous session.
- Set the cookie: `wio_session=<random>; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=172800`
- In development, allow `Secure=False` for localhost.
- Response: `{ "session_expires_at": "..." }`
- Idempotent if a valid session cookie already exists.

#### `routes/config.py` — Product configuration

```
GET /api/v1/config
```

Return the active server configuration so the frontend doesn't hardcode limits:

```json
{
  "api_version": "v1",
  "configuration_schema_version": 1,
  "supported_inputs": ["jpeg", "png", "webp"],
  "supported_outputs": ["avif", "webp", "jpeg", "png"],
  "limits": {
    "max_upload_bytes": 26214400,
    "max_width": 12000,
    "max_height": 12000,
    "max_pixels": 80000000,
    "max_output_widths": 8,
    "max_variants": 32,
    "max_generated_image_bytes": 268435456,
    "max_job_artifact_bytes": 536870912
  },
  "width_presets": [400, 800, 1200, 1600],
  "retention_seconds": 86400,
  "quality_defaults": { "avif": 50, "webp": 75, "jpeg": 80 }
}
```

All values from environment config, not hardcoded.

#### `routes/jobs.py` — Job creation and upload

**Create job:**
```
POST /api/v1/jobs
Idempotency-Key: <uuid>
```

Request body: `{ "display_filename": "...", "declared_size_bytes": ..., "declared_media_type": "..." }`

- Require a valid session (cookie).
- Create a job in `uploading` state.
- Grant the job to the session.
- Response 201 with `job_id`, `state`, `upload_expires_at`, and link to the upload endpoint.

**Upload source:**
```
POST /api/v1/jobs/{job_id}/source
Content-Type: multipart/form-data
```

- Require session grant for this job.
- Require job is in `uploading` state.
- Use FastAPI `UploadFile` or an equivalent bounded spool, then copy to S3 in chunks. Do NOT read the full file into application memory.
- Enforce `max_upload_bytes` while reading — abort if exceeded.
- Stream into quarantine S3: `quarantine/{job_id}/source`.
- Record actual byte count.
- Transition job to `analyzing`.
- Queue the analysis Celery task through a declared task name or typed wrapper. Add a minimal placeholder/import boundary if Prompt 05 has not implemented the task yet; the API test can mock task dispatch.
- Response 202 with `job_id` and `state: "analyzing"`.

**Validation during upload:**
- If the file exceeds the byte limit, return 413 with a problem response.
- If multipart parsing fails, return 400.
- If the job is not in `uploading` state, return 409.
- If the session doesn't have a grant for this job, return 404 (same as nonexistent).

#### `dependencies.py` — Shared FastAPI dependencies

- `get_session_hash(request) -> str` — extract and validate the session cookie, return the hash. Raise 401 if invalid/missing.
- `get_job_authorized(job_id, session_hash) -> Job` — load the job and verify the session has a grant. Return 404 for missing or unauthorized (same response shape).
- `get_request_id(request) -> str` — extract or generate `X-Request-ID`.

#### `errors.py` — Problem response handler

Standardize error responses as RFC 7807 Problem JSON:

```json
{
  "type": "https://optimizer.example.com/problems/file-too-large",
  "title": "File exceeds size limit",
  "status": 413,
  "detail": "The file is 30 MB. The maximum is 25 MB.",
  "code": "file_too_large",
  "request_id": "req_..."
}
```

Never include stack traces, storage paths, or internal hostnames.

#### `config.py` — Application configuration

Use Pydantic Settings to load all environment variables:
- `REDIS_URL`, `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`
- `MAX_UPLOAD_BYTES`, `MAX_WIDTH`, `MAX_HEIGHT`, `MAX_PIXELS`
- `MAX_OUTPUT_WIDTHS`, `MAX_VARIANTS`, `MAX_GENERATED_IMAGE_BYTES`, `MAX_JOB_ARTIFACT_BYTES`
- `RETENTION_SECONDS`, `SESSION_MAX_AGE`, `COOKIE_SECURE`
- `ENVIRONMENT` (development/staging/production)

Validate at startup — fail fast if required values are missing.

### Tests

- Integration test: `POST /api/v1/session` sets the cookie and returns expiration.
- Integration test: `GET /api/v1/config` returns limits matching the environment.
- Integration test: Create job → upload valid small JPEG → job transitions to `analyzing`.
- Integration test: Upload exceeding byte limit returns 413.
- Integration test: Upload to a nonexistent job returns 404.
- Integration test: Upload to a job owned by a different session returns 404 (same shape as nonexistent).
- Integration test: Duplicate upload to an `analyzing` job returns 409.
- Test that health endpoints report correctly.

## Reference Documentation

- `docs/technical-system-specification.md` §7 (session model), §8 (API conventions), §9 (public config API), §10.1–10.2 (job creation, upload)
- `docs/conversion-and-recommendation-rules.md` §5.1–5.2 (upload limits, validation rules)

## Technical Constraints

- The API must stream or spool uploads in bounded memory — never buffer the full 25 MiB file as a Python `bytes` value.
- The session cookie value must not appear in logs. Only the hash is stored in Redis.
- Unauthorized and nonexistent jobs must return identical 404 responses.
- Declared MIME type from the client is not trusted — real validation happens in the analysis worker.
- The API must not perform CPU-heavy image decoding — that's the worker's job.

## Acceptance Criteria

1. `POST /api/v1/session` returns a Set-Cookie header with HttpOnly and SameSite=Lax.
2. `GET /api/v1/config` returns the active limits from environment variables.
3. A valid JPEG can be uploaded and the job transitions to `analyzing` state.
4. Uploading a file larger than the limit returns 413 through edge or application enforcement without retaining a completed source object.
5. Accessing another session's job returns 404 (not 403).
6. `GET /health/ready` returns 200 when Redis and S3 are available.
7. All integration tests pass.
