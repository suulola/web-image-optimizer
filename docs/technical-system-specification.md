# Technical System Specification

## Web Image Optimizer

**Status:** Implementation baseline
**Version:** 0.1  
**Last updated:** June 25, 2026  
**System type:** Unauthenticated server-side web application  
**Related documents:**

- [Product Requirements Document](./product-requirements.md)
- [MVP Scope and Future Feature List](./mvp-scope-and-future-features.md)
- [User Flows](./user-flows.md)
- [Functional and Non-Functional Requirements](./functional-and-non-functional-requirements.md)
- [User Stories and Acceptance Criteria](./user-stories-and-acceptance-criteria.md)
- [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md)
- [Screen-Level UX Specification](./screen-level-ux-specification.md)
- [Test Plan and Test-Image Matrix](./test-plan-and-test-image-matrix.md)

## 1. Purpose

This document defines how the MVP is built and operated.

It combines:

- System architecture
- Processing and job lifecycle
- API specification
- Redis data model
- Object-storage model
- Output manifest and package design
- Anonymous job access
- Security and privacy controls
- File retention and cleanup
- Reliability, scalability, and observability
- Deployment and operational requirements

It is the technical contract shared by frontend, API, worker, infrastructure, and test implementations.

## 2. Architectural goals

| ID | Goal |
| --- | --- |
| TS-001 | CPU-heavy image work never runs in the public API process. |
| TS-002 | Uploaded and generated files remain private, temporary, and inaccessible without current job authorization. |
| TS-003 | The API, worker, queue, and storage components can scale independently. |
| TS-004 | Duplicate requests or task delivery cannot create duplicate visible outputs or counter increments. |
| TS-005 | A Completed job always has every requested output, a valid manifest, and a valid ZIP package. |
| TS-006 | The frontend receives only sanitized public data, never internal storage keys or backend secrets. |
| TS-007 | Recommendation, conversion, code-generation, and manifest schemas are versioned. |
| TS-008 | The MVP remains understandable and operable without PostgreSQL, accounts, WebSockets, or Kubernetes. |
| TS-009 | Resource limits protect the service from accidental and malicious image workloads. |
| TS-010 | Cleanup failures are observable, retryable, and backed by storage lifecycle safeguards. |

## 3. Recorded technology decisions

| Area | MVP decision | Rationale |
| --- | --- | --- |
| Frontend | Next.js with TypeScript | Supports the target developer audience and a responsive application UI. |
| API | FastAPI with Python | Strong validation, OpenAPI generation, and direct alignment with the selected learning goal. |
| Image engine | pyvips backed by libvips | Native, streaming-oriented image processing with required raster encoders. |
| Task queue | Celery with Redis as broker | Mature at-least-once task delivery, retries, worker controls, and operational tooling. |
| Job state | Redis | Short-lived jobs, atomic transitions, TTL support, and no account history requirement. |
| Durable counter | Persistent Redis | Atomic completion and counter update without introducing a relational database. |
| File storage | Private S3-compatible object storage | Separates API and workers while keeping files private and temporary. |
| Job updates | Polling | Sufficient for short-lived jobs and simpler than WebSockets or server-sent events. |
| Temporary access | Secure HTTP-only anonymous-session cookie plus job grants in Redis | Supports same-browser refresh and reopening without exposing a bearer capability in URLs. |
| Downloads | Short-lived signed URLs issued on demand | Keeps large downloads away from API processes and avoids persistent signed links. |
| Preview delivery | Authorized API streaming of a small generated preview | Avoids exposing the source or persistent preview links. |
| Packaging | Worker creates the manifest, examples, README, and ZIP in the same logical task | Preserves all-or-nothing completion and one canonical output contract. |
| Database | No PostgreSQL for MVP | Jobs are temporary; no accounts, billing, or durable project history exists. |
| Deployment | Containers with managed Redis and object storage; no Kubernetes requirement | Keeps the first deployment operationally small. |

Package versions must be pinned during implementation and updated through tested dependency changes. This specification intentionally does not freeze versions before the repository is scaffolded.

## 4. System context

```mermaid
flowchart LR
    U["Browser user"] -->|"HTTPS, same origin"| E["Edge / reverse proxy"]
    E --> F["Next.js frontend"]
    E --> A["FastAPI API"]
    A --> R["Persistent Redis"]
    A --> S["Private S3-compatible storage"]
    A --> Q["Celery queue in Redis"]
    Q --> W["Image worker"]
    W --> R
    W --> S
    C["Cleanup scheduler / worker"] --> R
    C --> S
    A --> O["Logs, metrics, error monitoring"]
    W --> O
    C --> O
```

### 4.1 Trust boundaries

1. The browser and all uploaded data are untrusted.
2. The edge accepts public traffic and enforces transport and request controls.
3. The API is public but has no direct image-encoding responsibility.
4. Redis, object storage, workers, and cleanup services are private infrastructure.
5. Workers process hostile image content and therefore run with restricted permissions and resources.
6. Monitoring systems receive operational metadata only, never image content or sensitive job access data.

## 5. Component responsibilities

### 5.1 Next.js frontend

Responsible for:

- Rendering the five primary screens
- Establishing the anonymous session
- Uploading source files with measurable progress
- Polling job state
- Local configuration autosave
- Client-side preliminary validation
- Rendering sanitized analysis and manifest data
- Requesting code previews and signed downloads
- Accessibility, responsive interaction, and browser recovery

The frontend must not:

- Trust browser MIME type as final validation
- Generate an authoritative manifest
- Store the anonymous session identifier or job credentials in local storage
- Receive internal object keys
- Mark jobs Completed based on inferred progress

### 5.2 FastAPI service

Responsible for:

- Anonymous-session creation and authorization
- Public configuration and limit discovery
- Job creation and job-grant assignment
- Streaming uploads into quarantine storage
- Server-side request and configuration validation
- Queueing analysis and conversion tasks
- Exposing sanitized job status and results
- Enforcing job state transitions
- Issuing signed download URLs
- Streaming generated previews
- Rendering code previews through the canonical code generator
- Rate limiting and safe error responses

The API must not execute CPU-heavy image conversion.

### 5.3 Celery worker

Responsible for:

- Source decode and validation
- Source analysis and preview generation
- Recommendation calculation
- Conversion of every requested format-and-width combination
- Output verification
- Manifest construction
- Code-example and README generation
- ZIP creation and verification
- Idempotent job finalization
- Safe cancellation checks
- Classified retries

### 5.4 Redis

Responsible for:

- Celery broker data
- Anonymous sessions and job grants
- Temporary job records
- Idempotency records
- Cancellation flags and processing leases
- Atomic state transitions
- Durable processed-image counter
- Short public-counter cache

Production Redis must be persistent and must not be configured as an expendable cache.

### 5.5 Object storage

Responsible for:

- Uploaded source objects
- Small generated previews
- Generated image assets
- Canonical internal manifest
- ZIP package

The bucket must be private with public listing and anonymous object access disabled.

### 5.6 Cleanup scheduler

Responsible for:

- Finding expired, failed, cancelled, abandoned, or incomplete jobs
- Detecting Queued or Processing jobs with expired leases and safely requeueing them within their retry budget
- Revoking access at expiration
- Deleting source, preview, output, package, and temporary objects
- Removing sensitive Redis fields
- Retrying transient cleanup failures
- Emitting cleanup metrics and alerts

The scheduler may use Celery Beat or an equivalent platform scheduler, but cleanup execution runs in a worker process.

## 6. Deployment topology

### 6.1 Same-origin public deployment

Recommended public layout:

```text
https://optimizer.example.com/          Next.js routes
https://optimizer.example.com/api/v1/   FastAPI routes
```

The edge or reverse proxy routes requests by path. Same-origin deployment simplifies cookie security, CORS, and CSRF defenses.

If frontend and API are deployed on different origins:

- CORS must use an explicit allowlist.
- Credentialed requests must never use wildcard origins.
- Cookie domain and SameSite behavior require a separate security review.

### 6.2 Network placement

- Only the edge or load balancer is directly public.
- API instances accept traffic from the edge.
- Redis accepts traffic only from API, worker, and scheduler networks.
- Object storage access is private where the provider supports private endpoints.
- Workers have no inbound public route.
- Worker outbound access is limited to Redis, object storage, monitoring, and required system services.

### 6.3 Initial environments

At minimum:

- Local development
- Automated test
- Staging
- Production

Staging must use the production container image and production-equivalent libvips codecs.

### 6.4 Container processes

Recommended separately deployed processes:

```text
web          Next.js
api          FastAPI ASGI service
worker       Celery image worker
scheduler    Celery Beat or platform scheduler
cleanup      Celery cleanup worker, or shared worker with isolated concurrency
```

The API and worker must not be combined into one production process.

## 7. Anonymous session and job authorization

### 7.1 Session model

The API creates a cryptographically random anonymous session.

The browser receives:

```text
Set-Cookie: wio_session=<opaque random value>;
  HttpOnly;
  Secure;
  SameSite=Lax;
  Path=/;
  Max-Age=172800
```

The cookie:

- Is not readable by JavaScript
- Is not a user account
- Contains no job data
- Authorizes only jobs granted to the corresponding server-side session
- Expires after 48 hours by default

The server stores only a keyed cryptographic hash of the cookie value. Raw session values must not appear in logs or Redis keys.

### 7.2 Job identifiers

Each job receives a random UUIDv4 or equivalent 128-bit random identifier.

The identifier:

- May appear in the URL
- Is not sufficient by itself to access a job
- Must be combined with the authorized session cookie
- Must not encode storage paths, timestamps, counters, or user information

### 7.3 Job grants

Redis stores a session-to-job grant when the session creates a job.

Authorization succeeds only when:

- The session is valid
- The job grant exists
- The grant has not expired
- The requested operation is valid for the job state

Unauthorized and nonexistent jobs return the same safe response shape.

### 7.4 Browser recovery

- Refresh works while the cookie and job grant remain valid.
- An unexpired completed job can reopen in the same browser.
- Clearing cookies removes access.
- Local configuration autosave never contains the session or grant.
- The MVP does not provide cross-device recovery.

### 7.5 CSRF and request origin

State-changing requests must:

- Use same-origin requests
- Reject absent or untrusted `Origin` values where browsers provide them
- Validate `Host` and forwarded-host configuration
- Use JSON or multipart content types expected by each endpoint
- Reject cross-site form-compatible mutation requests

SameSite cookies supplement but do not replace origin validation.

## 8. API conventions

### 8.1 Base path and media types

```text
/api/v1
```

- JSON requests and responses use `application/json`.
- Upload uses `multipart/form-data`.
- Errors use `application/problem+json`.
- Timestamps use UTC RFC 3339 strings.
- Byte sizes use integers.
- Widths and heights use positive integer pixels.
- Enum values use lowercase snake case.

### 8.2 Versioning

- Breaking API changes require a new API version.
- Configuration, recommendation, and manifest schemas carry independent version fields.
- Adding optional response fields is non-breaking.
- Clients must ignore unknown response fields.

### 8.3 Common headers

Requests should include:

```text
X-Request-ID: <client or edge generated id>
```

Mutation endpoints that may be retried include:

```text
Idempotency-Key: <random UUID>
```

Responses include:

```text
X-Request-ID: <resolved request id>
Cache-Control: no-store
```

Public immutable configuration or counter responses may define explicit short caching instead of `no-store`.

### 8.4 Internal synthetic-test marking

Production smoke tests may mark a job as synthetic only by sending a signed internal header through a non-public test path. The public edge must strip that header from ordinary client traffic, and the API must validate the signature with a dedicated service credential before setting `synthetic_test_job`.

Public JSON and multipart payloads never accept a synthetic-test field. Failed authentication creates a normal counted job or rejects the internal request according to deployment policy; it must never silently grant exclusion.

### 8.5 Problem response

Example:

```json
{
  "type": "https://optimizer.example.com/problems/invalid-width",
  "title": "Invalid responsive width",
  "status": 422,
  "detail": "The width must be a whole number between 1 and 12000 pixels.",
  "code": "invalid_width",
  "field": "widths[2]",
  "request_id": "req_..."
}
```

The response must not include stack traces, storage keys, dependency messages, or internal hostnames.

### 8.6 Status-code rules

| Status | Use |
| --- | --- |
| 200 | Successful read or idempotent mutation result |
| 201 | Session or job created |
| 202 | Upload accepted for analysis or conversion queued |
| 204 | Successful deletion with no response body |
| 400 | Malformed request |
| 401 | Anonymous session missing or invalid |
| 404 | Job unavailable, unauthorized, or nonexistent |
| 409 | Request conflicts with current job state |
| 413 | Upload exceeds byte limit |
| 415 | Unsupported media type |
| 422 | Valid request shape with invalid fields or image conditions |
| 429 | Rate limit exceeded |
| 500 | Unclassified server failure |
| 503 | Required service or encoder unavailable |

## 9. Public configuration API

### 9.1 Establish session

```http
POST /api/v1/session
```

Response:

```json
{
  "session_expires_at": "2026-06-27T18:00:00Z"
}
```

The response sets or refreshes the HTTP-only cookie. Repeating the request with a valid cookie is idempotent.

### 9.2 Get product configuration

```http
GET /api/v1/config
```

Response includes:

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
  "quality_defaults": {
    "avif": 50,
    "webp": 75,
    "jpeg": 80
  }
}
```

The UI must use this response rather than duplicate environment-dependent limits.

### 9.3 Get processed-image count

```http
GET /api/v1/stats/images-processed
```

Response:

```json
{
  "count": 5000,
  "as_of": "2026-06-25T18:00:00Z"
}
```

Rules:

- Exposes only the aggregate count.
- May be cached for 60 seconds.
- Counter-read failure does not affect conversion endpoints.

## 10. Job API

### 10.1 Create job

```http
POST /api/v1/jobs
Idempotency-Key: <uuid>
```

Request:

```json
{
  "display_filename": "Hero Photo.JPG",
  "declared_size_bytes": 7340032,
  "declared_media_type": "image/jpeg"
}
```

Response `201`:

```json
{
  "job_id": "9f044846-9fe8-4f0e-a604-128bc81f5cea",
  "state": "uploading",
  "upload_expires_at": "2026-06-25T18:30:00Z",
  "links": {
    "upload": "/api/v1/jobs/9f044846-9fe8-4f0e-a604-128bc81f5cea/source",
    "status": "/api/v1/jobs/9f044846-9fe8-4f0e-a604-128bc81f5cea"
  }
}
```

Creation does not trust the declared media type. It reserves a job and grants it to the current session.

### 10.2 Upload source

```http
POST /api/v1/jobs/{job_id}/source
Content-Type: multipart/form-data
```

Form field:

```text
file=<binary source>
```

Behavior:

1. Verify session grant and Uploading state.
2. Stream the request in bounded chunks.
3. Enforce byte limit while reading.
4. Upload into a private quarantine object.
5. Abort storage multipart state if the client disconnects or validation fails.
6. Record actual byte count and content digest.
7. Transition atomically to Analyzing.
8. Queue the analysis task.

Response `202`:

```json
{
  "job_id": "9f044846-9fe8-4f0e-a604-128bc81f5cea",
  "state": "analyzing"
}
```

The API must not read the entire maximum-size file into process memory.

### 10.3 Get job status

```http
GET /api/v1/jobs/{job_id}
```

Example ready response:

```json
{
  "job_id": "9f044846-9fe8-4f0e-a604-128bc81f5cea",
  "state": "ready_for_configuration",
  "ui_stage": "configure",
  "progress": null,
  "can_cancel": true,
  "retryable": false,
  "created_at": "2026-06-25T18:00:00Z",
  "expires_at": "2026-06-26T18:00:00Z",
  "source": {
    "display_filename": "hero-photo.jpg",
    "format": "jpeg",
    "size_bytes": 7340032,
    "width": 2400,
    "height": 1260,
    "aspect_ratio": 1.904762,
    "transparency": "none",
    "color_profile": "srgb",
    "classification": "likely_photograph"
  },
  "recommendations": {
    "rule_version": "1",
    "formats": ["avif", "webp", "jpeg"],
    "widths": [400, 800, 1200, 1600, 2400],
    "quality": {
      "avif": 50,
      "webp": 75,
      "jpeg": 80
    },
    "reason_codes": ["photo_modern_with_fallback"]
  },
  "links": {
    "preview": "/api/v1/jobs/9f044846-9fe8-4f0e-a604-128bc81f5cea/preview"
  }
}
```

Terminal state responses include a safe error category when applicable. Internal error details remain server-side.

### 10.4 Stream preview

```http
GET /api/v1/jobs/{job_id}/preview
```

Rules:

- Requires session grant.
- Streams only the generated bounded preview, never the original object.
- Uses an image content type and safe cache headers.
- Stops serving after expiration or access loss.
- Preview dimensions and byte size are capped by configuration.

### 10.5 Submit conversion

```http
POST /api/v1/jobs/{job_id}/conversion
Idempotency-Key: <uuid>
```

Request:

```json
{
  "configuration_schema_version": 1,
  "formats": ["avif", "webp", "jpeg"],
  "widths": [400, 800, 1200, 1600, 2400],
  "quality": {
    "avif": 50,
    "webp": 75,
    "jpeg": 80
  },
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

Behavior:

1. Authorize the session.
2. Require Ready for configuration state.
3. Validate against source analysis and current server configuration.
4. Normalize formats and widths.
5. Reject more than the configured unique-width or format-width variant limit.
6. Recalculate warnings and fallback.
7. Record an immutable validated configuration and hash.
8. Transition to Queued.
9. Enqueue the conversion task.

Response `202`:

```json
{
  "job_id": "9f044846-9fe8-4f0e-a604-128bc81f5cea",
  "state": "queued",
  "variant_count": 15
}
```

Repeated requests with the same idempotency key return the original result. A different configuration after queueing returns `409`.

### 10.6 Cancel job

```http
POST /api/v1/jobs/{job_id}/cancel
```

Rules:

- Uploading, Analyzing, Ready for configuration, Queued, and safely interruptible Processing jobs may accept cancellation.
- Packaging rejects cancellation with `409`.
- The endpoint sets a cancellation request; it does not claim cancellation until the worker confirms a safe stop.

Response:

```json
{
  "job_id": "9f044846-9fe8-4f0e-a604-128bc81f5cea",
  "state": "processing",
  "cancellation_requested": true
}
```

### 10.7 Retry failed job

```http
POST /api/v1/jobs/{job_id}/retry
Idempotency-Key: <uuid>
```

Available only when:

- State is Failed
- Failure category is retryable
- Source still exists
- Job has not expired
- Retry budget remains

The retry reuses the immutable validated configuration and logical job identity.

### 10.8 Get completed manifest

```http
GET /api/v1/jobs/{job_id}/manifest
```

Available only for Completed and unexpired jobs.

The public manifest excludes:

- Internal storage keys
- Content digests used only internally
- Raw EXIF values
- Signed URLs
- Worker attempt data
- Internal error details

### 10.9 Render code previews

```http
POST /api/v1/jobs/{job_id}/code
```

Request:

```json
{
  "asset_path": "/images/",
  "alt_text": "A product dashboard shown on a laptop",
  "decorative": false,
  "sizes": "(max-width: 768px) 100vw, 1200px"
}
```

Response:

```json
{
  "template_version": "1",
  "html_picture": "<picture>...</picture>",
  "html_img": "<img ... />",
  "html_preload": null,
  "react": "export function ResponsiveImage() { ... }",
  "nextjs": "import Image from \"next/image\"; ...",
  "tailwind_html": "<img class=\"h-auto max-w-full\" ... />",
  "tailwind_react": "export function ResponsiveImage() { ... }"
}
```

Rules:

- Uses the canonical server-side code generator.
- Does not persist or log user-entered alt text, paths, or `sizes`.
- Does not alter generated image assets.
- The ZIP retains the code preferences submitted with the conversion unless package regeneration is added later.

### 10.10 Request download

```http
POST /api/v1/jobs/{job_id}/downloads
```

Individual asset request:

```json
{
  "kind": "asset",
  "asset_id": "asset_01J..."
}
```

Package request:

```json
{
  "kind": "package"
}
```

Response:

```json
{
  "url": "https://storage.example/...signed...",
  "filename": "hero-photo-image-pack.zip",
  "expires_at": "2026-06-25T18:05:00Z"
}
```

Rules:

- Signed URL lifetime defaults to five minutes.
- URL is generated only after job authorization and object membership validation.
- URL is never written to application logs, analytics, Redis job records, or the manifest.
- Expired jobs cannot issue new URLs.
- Storage response uses attachment filename and safe content type.

### 10.11 Delete or abandon job

```http
DELETE /api/v1/jobs/{job_id}
```

Behavior:

- Requests cancellation or expiration where applicable.
- Revokes browser access immediately.
- Schedules artifact deletion.
- Does not decrement the historical processed-image counter.

Response `204`.

## 11. Polling contract

Recommended client behavior:

- Queued, Processing, Packaging: poll every 1.5 seconds.
- Analyzing: poll every 1 second.
- Temporary network failure: exponential backoff up to 10 seconds with jitter.
- Stop polling on Completed, Failed, Cancelled, Expired, unauthorized, or abandoned.
- Pause or reduce polling in background tabs when browser APIs permit, without delaying a visible foreground update beyond the product target.

The status endpoint must be inexpensive and must not contact object storage on every poll.

## 12. Job state machine

```mermaid
stateDiagram-v2
    [*] --> Uploading
    Uploading --> Analyzing: "Source upload committed"
    Uploading --> Cancelled: "Upload cancelled or abandoned"
    Uploading --> Failed: "Upload storage failure"
    Analyzing --> ReadyForConfiguration: "Analysis succeeds"
    Analyzing --> Failed: "Validation or analysis fails"
    Analyzing --> Cancelled: "Cancellation confirmed"
    ReadyForConfiguration --> Queued: "Validated conversion submitted"
    ReadyForConfiguration --> Cancelled: "Job abandoned"
    Queued --> Processing: "Worker lease acquired"
    Queued --> Cancelled: "Cancellation confirmed"
    Queued --> Failed: "Retry budget exhausted"
    Processing --> Packaging: "All assets verified"
    Processing --> Cancelled: "Safe-boundary cancellation"
    Processing --> Failed: "Terminal or exhausted retry"
    Packaging --> Completed: "Manifest, ZIP, and counter finalized"
    Packaging --> Failed: "Package or finalize failure"
    Completed --> Expired: "Retention ends"
    Failed --> Expired: "Tombstone retention ends"
    Cancelled --> Expired: "Tombstone retention ends"
```

### 12.1 Transition rules

- Only approved transitions are allowed.
- Transitions use an atomic Redis script or transaction.
- Every transition records `updated_at`.
- A worker attempt must hold a renewable processing lease before mutating processing state.
- Stale workers cannot overwrite a newer terminal state.
- Completed, Cancelled, and Expired are immutable.
- Failed may transition to Queued only through an authorized retry operation.

### 12.2 Progress representation

Job status contains:

```json
{
  "stage": "processing",
  "completed_units": 6,
  "total_units": 15,
  "percent": 40
}
```

Percentage is present only when work units are meaningful. Packaging may remain stage-only if byte progress is not reliable.

## 13. Redis data model

Logical key names below use a hashed session identifier and random job ID.

### 13.1 Anonymous session

```text
session:{session_hash}
```

Fields:

- `created_at`
- `last_seen_at`
- `expires_at`
- `schema_version`

TTL: 48 hours after the latest permitted refresh.

### 13.2 Session job grants

```text
session:{session_hash}:jobs
```

Set members:

- Random job IDs

Each job record also stores the owning session hash. Authorization verifies both sides or uses an atomic grant lookup.

### 13.3 Job record

```text
job:{job_id}
```

Logical fields:

- `schema_version`
- `job_id`
- `owner_session_hash`
- `state`
- `created_at`
- `updated_at`
- `analysis_completed_at`
- `processing_started_at`
- `completed_at`
- `expires_at`
- `cleanup_due_at`
- `source_display_filename`
- `source_object_ref`
- `source_digest`
- `source_analysis_json`
- `recommendations_json`
- `validated_configuration_json`
- `configuration_hash`
- `manifest_object_ref`
- `package_object_ref`
- `failure_category`
- `failure_public_code`
- `failure_retryable`
- `attempt_count`
- `cancellation_requested`
- `counter_incremented`
- `rule_version`
- `manifest_version`
- `template_version`

Sensitive fields are returned only through sanitized serializers.

### 13.4 Idempotency record

```text
idempotency:{session_hash}:{operation}:{key}
```

Value:

- Request fingerprint
- Result status
- Result reference
- Created timestamp

TTL: at least 24 hours.

Reusing a key with a different request fingerprint returns `409`.

### 13.5 Processing lease

```text
job:{job_id}:lease
```

Value:

- Worker attempt identifier

TTL:

- Shorter than the job hard timeout
- Renewed while processing

Lease acquisition uses `SET NX PX` or an equivalent atomic primitive.

### 13.6 Cancellation flag

```text
job:{job_id}:cancel
```

Workers check it:

- Before decode
- Before each format or width unit
- Before upload of each output
- Before entering Packaging

Cancellation is ignored after Packaging begins.

### 13.7 Processed-image counter

```text
stats:images_processed
```

Persistent integer with no TTL.

Finalization uses one atomic operation:

1. Verify state is Packaging.
2. Verify manifest and package references exist in the job record.
3. Verify `counter_incremented` is false.
4. Set state to Completed.
5. Set completion and expiration timestamps.
6. Set `counter_incremented` true.
7. Increment `stats:images_processed` unless the server-authorized `synthetic_test_job` flag is true.

A repeated finalization sees `counter_incremented` and does not increment again.

The `synthetic_test_job` flag can be set only by an authenticated internal smoke-test mechanism. It is not accepted in public job-creation or conversion payloads.

### 13.8 Persistence requirements

Production Redis must use:

- Persistence such as AOF with an appropriate durability policy, or managed equivalent
- Automated backups
- Encryption in transit
- Authentication
- Private network access
- Memory policy that does not evict job or counter keys silently

An `allkeys-lru` cache configuration is not acceptable for authoritative job state.

## 14. Object-storage model

### 14.1 Bucket policy

- Block public access.
- Disable anonymous listing.
- Require TLS.
- Enable provider-managed encryption at rest.
- Restrict API and worker roles by prefix and action.
- Disable public website hosting.
- Enable lifecycle safeguards.
- Disable object versioning and cross-region replication for the transient bucket, or configure deletion of current, noncurrent, replicated, and incomplete multipart objects within the documented retention period.

### 14.2 Internal key layout

```text
quarantine/{job_id}/source
jobs/{job_id}/preview/preview.webp
jobs/{job_id}/outputs/{asset_id}/{safe-filename}
jobs/{job_id}/manifest/manifest.json
jobs/{job_id}/package/{safe-package-name}.zip
```

The browser never receives these keys.

### 14.3 Quarantine

Uploaded objects remain under `quarantine/` until analysis succeeds.

Rules:

- No public or signed download access
- Only API, analyzer worker, and cleanup roles can access
- Failed analysis schedules deletion
- Successful analysis does not make the source public; it may remain in quarantine until conversion and cleanup

### 14.4 Output object metadata

Trusted metadata may include:

- Job ID
- Asset ID
- Format
- Width
- Height
- Manifest version
- Expiration timestamp

Do not include:

- Original filename
- EXIF values
- Session identifiers
- Alt text
- Signed URLs

### 14.5 Storage access roles

API role:

- Create source objects
- Read and stream previews
- Read manifest/package membership
- Generate signed GET URLs
- Delete job prefixes through cleanup operations where assigned

Worker role:

- Read source
- Write preview, outputs, manifest, and package
- Verify written objects
- No permission to create public ACLs

Cleanup role:

- List and delete only job/quarantine prefixes
- No permission to generate public access

## 15. Source upload and analysis pipeline

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant S as Object storage
    participant R as Redis
    participant W as Worker

    B->>A: Create job
    A->>R: Create Uploading job and grant
    A-->>B: job_id
    B->>A: Stream multipart source
    A->>S: Stream to quarantine object
    A->>R: Uploading -> Analyzing
    A->>R: Enqueue analysis task
    A-->>B: 202 Analyzing
    W->>R: Acquire analysis lease
    W->>S: Read quarantined source
    W->>W: Decode, validate, orient, analyze
    W->>S: Write bounded preview
    W->>R: Store analysis and recommendations
    W->>R: Analyzing -> Ready for configuration
    B->>A: Poll job
    A-->>B: Sanitized analysis and recommendations
```

### 15.1 Analysis checks

The worker must:

- Verify decoded type independently of extension and browser MIME type
- Reject unsupported and animated input
- Enforce width, height, and decoded-pixel limits before expensive processing
- Apply or interpret EXIF orientation for canonical dimensions
- Detect meaningful transparency
- Inspect color profile where available
- Produce rule-based classification when confidence permits
- Create a bounded preview with metadata removed

### 15.2 Analysis idempotency

Repeating analysis for the same source digest and job:

- Reuses or replaces the same preview key
- Does not create duplicate jobs
- Produces logically equivalent analysis for the same rule and decoder version
- Cannot transition a terminal job back to Ready

## 16. Conversion pipeline

```mermaid
flowchart TD
    A["Acquire job lease"] --> B["Load immutable configuration"]
    B --> C["Read and decode canonical source"]
    C --> D["Apply orientation and color normalization"]
    D --> E{"Cancellation requested?"}
    E -- "Yes" --> X["Confirm Cancelled and schedule cleanup"]
    E -- "No" --> F["Build pyvips processing graph"]
    F --> G["Generate next format-width asset"]
    G --> H["Verify decode, dimensions, format, and size"]
    H --> I["Upload deterministic output object"]
    I --> J{"More requested assets?"}
    J -- "Yes" --> E
    J -- "No" --> K["Enter Packaging; cancellation disabled"]
    K --> L["Build canonical manifest"]
    L --> M["Render code examples and README"]
    M --> N["Create and inspect ZIP"]
    N --> O["Upload manifest and ZIP"]
    O --> P["Atomically finalize job and counter"]
```

### 16.1 Processing graph

The worker:

1. Reads the source once per attempt where libvips permits.
2. Applies EXIF orientation.
3. Normalizes color handling where required.
4. Creates each requested size from the canonical oriented source, not a smaller generated variant.
5. Preserves transparency for AVIF, WebP, and PNG.
6. Flattens JPEG only with the validated background.
7. Applies versioned quality settings.
8. Removes unnecessary metadata.
9. Writes each asset to a deterministic object location.
10. Verifies the stored output before recording it.
11. Tracks cumulative generated-image bytes and total job artifact bytes against configured limits.

### 16.2 Encoder verification

API readiness and worker readiness must fail when required production support is missing for:

- JPEG decode and encode
- PNG decode and encode
- WebP decode and encode
- AVIF encode

The container build must run a smoke conversion for every supported output.

### 16.3 Deterministic output identity

Each asset ID derives from:

- Job ID
- Configuration hash
- Format
- Width

The display filename follows the conversion-rule naming convention. The object key uses the asset ID and cannot collide accidentally.

### 16.4 Output verification

Before Packaging, every output must:

- Exist in object storage
- Decode successfully
- Match requested format
- Match expected dimensions
- Respect transparency behavior
- Have a positive byte size
- Have the safe display filename recorded

Failure of any requested asset fails the all-or-nothing job.

If cumulative generated images exceed 256 MiB by default, or all temporary artifacts for the job would exceed 512 MiB by default, processing stops safely and no partial package is published.

## 17. Queue semantics, retries, and cancellation

### 17.1 Delivery model

Celery and Redis provide at-least-once delivery. Therefore every task must be idempotent.

Recommended worker settings:

- Late task acknowledgement
- Worker prefetch of one for image tasks
- Redis visibility timeout greater than the hard task timeout but short enough for timely lost-task recovery; start at five minutes for the initial 120-second hard timeout
- Configurable concurrency
- Graceful worker shutdown
- A nonzero Celery soft-shutdown window
- A periodic stale-job reconciler that does not depend solely on broker redelivery

Exact values require staging benchmarks.

### 17.2 Automatic retry policy

Default:

- Maximum three total attempts
- Exponential backoff with jitter
- Retry delay capped by the remaining job lifetime

Retryable categories:

- Temporary Redis or broker failure
- Object-storage timeout or server error
- Worker interruption before a terminal commit
- Temporary package upload failure
- Explicitly classified transient encoder-process failure

Non-retryable categories:

- Unsupported or corrupt input
- Dimension, pixel, time, or memory limit exceeded
- Missing required encoder at startup
- Invalid conversion configuration
- Deterministic decode or encode failure
- User cancellation
- Expired job

### 17.3 Safe cancellation

- Cancellation is cooperative, not process termination.
- The worker checks the cancellation flag at documented boundaries.
- A partially written object is deleted or overwritten only within the job's random prefix.
- Once Packaging begins, cancellation is rejected.
- Cancelled jobs never expose partial outputs.

### 17.4 Stale-job reconciliation

At least once per minute, the scheduler inspects nonterminal jobs:

- A Queued job with no live task or lease beyond the queue-age threshold is re-enqueued idempotently.
- A Processing job with an expired lease is re-enqueued when its attempt budget remains.
- A stale job with exhausted attempts becomes Failed with a safe retry classification.
- The reconciler uses the immutable configuration hash and deterministic object keys.
- A live lease or newer terminal state prevents reconciliation.

### 17.5 Timeouts

Initial configurable defaults:

| Timeout | Default |
| --- | --- |
| Upload reservation | 30 minutes |
| Source analysis soft limit | 15 seconds |
| Source analysis hard limit | 30 seconds |
| Conversion soft limit | 90 seconds |
| Conversion hard limit | 120 seconds |
| Signed download URL | 5 minutes |

The final conversion limits must be validated against the maximum accepted source and production-equivalent worker resources.

## 18. Manifest specification

### 18.1 Internal manifest

The canonical internal manifest is written after all assets verify.

Example:

```json
{
  "manifest_version": 1,
  "job_id": "9f044846-9fe8-4f0e-a604-128bc81f5cea",
  "rule_version": "1",
  "template_version": "1",
  "configuration_hash": "sha256:...",
  "source": {
    "display_filename": "hero-photo.jpg",
    "format": "jpeg",
    "size_bytes": 7340032,
    "width": 2400,
    "height": 1260,
    "transparency": "none",
    "classification": "likely_photograph"
  },
  "configuration": {
    "formats": ["avif", "webp", "jpeg"],
    "widths": [400, 800, 1200, 1600, 2400],
    "quality": {
      "avif": 50,
      "webp": 75,
      "jpeg": 80
    },
    "image_role": "hero_lcp",
    "sizes": "(max-width: 2400px) 100vw, 2400px",
    "fallback_format": "jpeg"
  },
  "assets": [
    {
      "asset_id": "asset_01J...",
      "filename": "hero-photo-400.avif",
      "format": "avif",
      "mime_type": "image/avif",
      "width": 400,
      "height": 210,
      "size_bytes": 18420,
      "quality": 50,
      "transparency": "not_applicable",
      "upscaled": false,
      "storage_ref": "internal-only-reference"
    }
  ],
  "default_asset_id": "asset_...",
  "warnings": [],
  "package": {
    "filename": "hero-photo-image-pack.zip",
    "size_bytes": 481920,
    "storage_ref": "internal-only-reference",
    "entries": ["images/...", "examples/...", "README.txt"]
  },
  "completed_at": "2026-06-25T18:00:30Z",
  "expires_at": "2026-06-26T18:00:30Z"
}
```

### 18.2 Public manifest

The API derives a sanitized public manifest and removes all storage references and internal digests.

The public manifest is the only manifest shape available to the frontend.

### 18.3 Manifest integrity

- Manifest is generated from verified stored assets.
- ZIP is generated from the same manifest.
- Results and code generation consume the same manifest.
- Package inspection verifies every declared file is present and no undeclared source file is included.
- Completed state requires manifest and package object metadata to match Redis.

## 19. Code generation and ZIP packaging

### 19.1 Canonical generator

A pure Python code-generation module accepts:

- Sanitized completed manifest
- Asset path
- Alt text/decorative state
- `sizes`
- Code target

It returns deterministic snippets without reading object storage.

The same module is used by:

- Worker package generation
- API code-preview endpoint
- Snapshot and build tests

### 19.2 ZIP structure

```text
image-package/
├── images/
│   ├── hero-photo-400.avif
│   ├── hero-photo-800.avif
│   └── ...
├── examples/
│   ├── picture.html
│   ├── responsive-img.html
│   ├── preload.html
│   ├── next-image.tsx
│   ├── responsive-picture.tsx
│   ├── tailwind-picture.html
│   └── tailwind-picture.tsx
└── README.txt
```

Rules:

- Original upload is excluded.
- ZIP entry paths are generated internally, never accepted from user input.
- Entry names are normalized and checked against path traversal.
- Missing or duplicate entries fail Packaging.
- Compression settings must avoid wasting CPU recompressing already compressed images excessively.

### 19.3 Next.js syntax

The exact syntax must be selected against the Next.js version pinned in the repository.

The generator:

- Uses the repository-supported API
- Uses `fetchPriority="high"` for Hero/LCP by default
- Uses `preload` only when explicitly selected and omits `loading` and `fetchPriority` in that case
- Does not emit the deprecated `priority` prop when targeting Next.js 16 or later
- Includes a versioned template
- Passes type checking and build validation
- Does not claim that generated AVIF/WebP sources are automatically consumed by `next/image`

## 20. Retention and deletion policy

### 20.1 Lifecycle defaults

| Data | Access lifetime | Deletion target |
| --- | --- | --- |
| Empty upload reservation | 30 minutes | Delete metadata after expiry |
| Partial upload | Until request ends or cancellation | Abort and delete immediately where possible |
| Analyzed but unsubmitted source | 24 hours from job creation | Delete source, preview, and metadata |
| Queued or processing artifacts | Until terminal state or timeout | Delete partials after failure/cancellation |
| Completed source, outputs, manifest, and ZIP | 24 hours after completion | Revoke access at expiration; delete promptly |
| Failed or cancelled file artifacts | No user access | Delete within 15 minutes target |
| Failed/cancelled tombstone | Up to 24 hours | Retain only safe state and recovery category |
| Signed download URL | 5 minutes | Expires automatically |
| Session cookie and server session | 48 hours | Expire automatically |
| General local preferences | Until reset, incompatible schema, or browser eviction | User-clearable |

All values are environment-configurable, but public copy must match production configuration.

### 20.2 Expiration semantics

At `expires_at`:

1. Job authorization rejects manifest, preview, code, retry, cancel, and download requests.
2. New signed URLs cannot be issued.
3. Job state becomes Expired.
4. Cleanup deletes all file objects.
5. Redis removes sensitive source, configuration, and manifest fields.
6. The existing owning session may retain status-only access to a minimal non-sensitive expired tombstone until the earlier of session expiry or tombstone expiry.
7. Other sessions receive the same safe unauthorized/not-found response used for inaccessible jobs.

### 20.3 Cleanup schedule

- Scheduler runs at least every five minutes.
- Failed and cancelled jobs enter a high-frequency cleanup set.
- Deletion is idempotent; missing objects count as deleted.
- Transient failures retry with backoff.
- Repeated failure emits an alert before the deletion SLO is breached.

### 20.4 Lifecycle safeguard

Object storage must have a provider lifecycle rule that deletes any object under job and quarantine prefixes after a maximum failsafe period, recommended no more than 72 hours.

This is defense in depth. Application cleanup remains responsible for the advertised 24-hour behavior.

The transient bucket must not preserve recoverable noncurrent or replicated file copies beyond the published retention period. Provider backup, versioning, and replication behavior must be verified before production.

### 20.5 Processed counter

Expiration never decrements the historical processed-image count.

## 21. Security architecture

### 21.1 Threat summary

Primary threats:

- Malicious or malformed image decoders
- Decompression bombs and resource exhaustion
- Unauthorized job or file access
- Session theft or cross-site mutation
- Path traversal and ZIP slip
- Signed URL leakage
- Duplicate processing and counter inflation
- Internal storage-key exposure
- Dependency and container vulnerabilities
- Cleanup failure and excessive retention
- Sensitive data leakage through logs or analytics

### 21.2 Upload defenses

- Enforce request-body limits at edge and API.
- Stream uploads rather than buffering the full file.
- Store under random quarantine keys.
- Decode in restricted workers.
- Validate actual format and animation.
- Enforce width, height, and total-pixel limits before full conversion.
- Apply processing time and memory limits.
- Reject unsupported formats rather than invoking broad conversion fallbacks.
- Remove partial multipart uploads.

### 21.3 Worker isolation

Workers must:

- Run as a non-root user
- Use a read-only container filesystem except bounded temporary storage
- Have CPU and memory limits
- Have bounded local temporary-disk quotas
- Have no public ingress
- Have minimal storage and Redis permissions
- Disable unnecessary Linux capabilities
- Restrict outbound network access
- Receive regular base-image and dependency updates

Higher-assurance sandboxing may be added later if decoder risk or traffic warrants it.

### 21.4 Authorization defenses

- Random job IDs are not treated as bearer secrets.
- HTTP-only session cookie authorizes grants.
- Session and job comparisons use server-side records.
- Missing and unauthorized jobs produce equivalent responses.
- Expiration revokes artifact and mutation access before deletion completes; only the owning session may read the minimal expired status tombstone.
- Download signing validates manifest membership.

### 21.5 Web defenses

- HTTPS only in production
- HSTS at the edge
- Secure, HTTP-only, SameSite cookies
- Origin validation on mutations
- Strict CORS allowlist if cross-origin deployment is unavoidable
- Content Security Policy
- `X-Content-Type-Options: nosniff`
- Frame restrictions using CSP `frame-ancestors`
- Safe referrer policy
- Output escaping for filenames, errors, and metadata

### 21.6 File and archive defenses

- Display filenames are sanitized independently from object keys.
- Object keys are generated by the server.
- ZIP entries are generated from verified manifest records.
- No absolute paths, `..`, backslashes, or user-controlled directory names are allowed.
- Content-Disposition filenames are encoded safely.
- MIME type is determined from known output format.

### 21.7 Rate limits

Initial configurable limits:

| Operation | Suggested starting limit |
| --- | --- |
| Session creation | 30 per hour per client IP |
| Job creation | 10 per hour per client IP; 20 per day per anonymous session |
| Source upload | 10 per hour per session |
| Conversion submission | 10 per hour per session |
| Status polling | 120 per minute per session |
| Code preview | 60 per minute per session |
| Download signing | 60 per minute per session |

Production values must be tuned with traffic data. Limits should use both session and coarse client signals to reduce shared-network harm.

### 21.8 Secret management

Secrets include:

- Redis credentials
- Object-storage credentials
- Cookie hashing keys
- Monitoring credentials

Requirements:

- Use deployment secret management
- Never commit secrets
- Rotate without rebuilding application code
- Separate staging and production secrets
- Grant service-specific credentials

## 22. Privacy architecture

### 22.1 Data minimization

The service stores only data required to process and retrieve a temporary job.

It does not require:

- Name
- Email
- Account profile
- Billing information
- Permanent project record

### 22.2 Metadata handling

- EXIF orientation is applied before metadata removal.
- Generated assets remove unnecessary EXIF, IPTC, XMP, comments, and embedded thumbnails.
- Raw EXIF values are not returned to the frontend.
- Raw EXIF values are not stored in analytics or logs.
- Per-field preservation is not supported in MVP.

### 22.3 Logs and analytics

Never log or send to analytics:

- Image bytes
- Original or safe display filenames
- EXIF values
- Alt text
- Asset-path or `sizes` edits
- Session cookie values
- Job grants
- Signed URLs
- Internal storage keys

Permitted operational fields:

- Request ID
- Random job ID where access is restricted to internal operations
- Service and environment
- Job state
- Format and width counts
- Byte-size buckets rather than exact user-identifying values where practical
- Duration
- Safe error category
- Worker attempt ID

### 22.4 Encryption

- TLS protects network traffic.
- Storage and Redis use provider-supported encryption at rest.
- The product must not claim end-to-end encryption because workers must decode image contents.

### 22.5 Local browser storage

Allowed:

- Versioned formats, widths, quality, role, `sizes`, code preferences, and UI progression

Prohibited:

- Image bytes
- Preview blobs
- EXIF data
- Signed URLs
- Session cookies
- Job grants or access tokens
- Internal object references

## 23. Reliability and consistency

### 23.1 Completion invariant

A job is Completed only when:

- Every requested output verified
- Every output uploaded
- Manifest written and verified
- Code examples and README generated
- ZIP written and inspected
- Redis finalization and counter increment succeeded atomically

If Redis is unavailable during finalization, the package may exist privately but the job remains Packaging and finalization retries.

### 23.2 Storage consistency

The job record is authoritative for state. The manifest is authoritative for completed outputs.

Workers must not infer completion merely because an object prefix contains files.

### 23.3 Duplicate execution

Duplicate workers:

- Compete for one lease
- Write deterministic object keys
- Verify configuration hash
- Cannot finalize twice
- Cannot increment the counter twice

### 23.4 Service degradation

| Dependency failure | Behavior |
| --- | --- |
| Redis unavailable | Reject mutations; status may return 503; do not accept untracked uploads |
| Object storage unavailable | Reject or retry upload/processing; do not mark Complete |
| Worker unavailable | Jobs remain Queued; alert on queue age |
| Counter cache unavailable | Read authoritative value or omit UI counter |
| Counter finalization unavailable | Keep job Packaging and retry |
| Code preview generation fails | Downloads remain available; show code-specific retry |
| Monitoring unavailable | Core workflow may continue only if failure does not block required audit or alert controls |

## 24. Performance and capacity controls

### 24.1 API targets

- Health and status p95 below 500 ms under expected MVP load
- Job-state changes visible within two seconds
- Upload streamed in bounded chunks
- Status reads served from Redis without object-storage reads

### 24.2 Worker targets

- Typical analysis within three seconds after upload
- Typical conversion within 30 seconds
- Concurrency capped by measured memory and CPU
- AVIF benchmarks determine production worker concurrency

### 24.3 Concurrency model

Start conservatively:

- One Celery process per worker container
- Low fixed concurrency based on available vCPU and memory
- Prefetch one
- Horizontal worker scaling by queue depth and job age

Do not assume one conversion per CPU core until peak-memory tests pass.

### 24.4 Backpressure

- Job creation may return 429 or a safe busy response when queue and storage thresholds are exceeded.
- Worker autoscaling or manual scaling uses queue depth and oldest-job age.
- Maximum queued jobs and per-session active jobs are configurable.
- One anonymous session should have no more than two active nonterminal jobs by default.
- Public configuration defaults to eight unique widths and 32 generated variants per job.
- Generated images default to a cumulative 256 MiB limit; all temporary job artifacts default to 512 MiB.

## 25. Observability

### 25.1 Structured logs

JSON in production. Required fields: timestamp, level, service, environment, request ID, job ID (internal only), job state, safe error code, duration, worker attempt.

### 25.2 Metrics

**API:** Request count/latency/errors by route, upload bytes, validation failures, rate-limit events.
**Queue/worker:** Queue depth, oldest job age, active workers, analysis/conversion duration, retries, timeouts, encoder failures, peak memory.
**Storage/cleanup:** Stored bytes, signed URL requests, cleanup status (due/succeeded/retried/failed), oldest overdue artifact.
**Business integrity:** Completed jobs, counter finalization failures, duplicate attempts, manifest verification failures.

### 25.3 Alerts

Alert on: readiness failure, elevated 5xx rate, queue age, worker crash loop, missing encoder, cleanup overdue, storage/Redis errors, counter finalization failures, unusual validation/timeout spikes.

### 25.4 Health endpoints

`GET /health/live` (event loop responds) and `GET /health/ready` (Redis, config, storage, and encoders verified). Responses must not expose secrets.

## 26. Configuration

Environment configuration includes:

| Category | Examples |
| --- | --- |
| Application | Environment, public origin, API prefix |
| Session | Cookie name, lifetime, hashing key |
| Upload | Byte, dimension, pixel, and active-job limits |
| Processing | Soft/hard timeouts, worker concurrency, retry count |
| Retention | Upload, ready, completed, failed, and tombstone TTLs |
| Downloads | Signed URL lifetime |
| Redis | URL, TLS, key prefix |
| Storage | Endpoint, region, bucket, credentials, path style |
| Rules | Rule version, quality defaults, width presets |
| Code generation | Template version, Next.js target version |
| Security | Allowed origins, trusted proxies, rate limits |
| Observability | Log level, metrics, tracing, error-monitoring endpoint |

Configuration must be validated at startup. Invalid or missing required values fail readiness.

## 27. Development and repository structure

Recommended monorepo:

```text
web-image-optimizer/
├── apps/
│   ├── web/                 Next.js frontend
│   └── api/                 FastAPI application
├── services/
│   └── worker/              Celery tasks and worker entrypoint
├── packages/
│   ├── schemas/             OpenAPI-generated or shared schema artifacts
│   └── ui/                  Shared frontend components when justified
├── python/
│   └── web_image_optimizer/
│       ├── analysis/
│       ├── api/
│       ├── codegen/
│       ├── conversion/
│       ├── jobs/
│       ├── manifests/
│       ├── security/
│       └── storage/
├── tests/
│   ├── fixtures/images/
│   ├── integration/
│   ├── security/
│   └── performance/
├── docs/
├── infra/
└── docker/
```

The exact package manager and Python tooling are selected during scaffolding, but formatting, linting, type checking, and tests are mandatory.

## 28. CI/CD and release controls

**CI checks:** Frontend (formatting, linting, types, tests, accessibility, build), Python (formatting, linting, types, tests, security), Container (codec smoke, vulnerability scan, non-root, health), Contract (OpenAPI, manifest schema, HTML validation, React/Next.js build, ZIP inspection).

**Deployment:** Immutable images promoted from staging; encoder readiness verified before traffic; rolling/blue-green deploys; graceful worker draining; schema-compatible task routing.

**Rollback:** No destructive Redis migration required; workers must handle currently queued task schemas; deployment sequencing prevents schema mismatch.

## 29. Failure categories

Public categories:

| Code | Retryable | Meaning |
| --- | --- | --- |
| `unsupported_format` | No | Source is not a supported static JPEG, PNG, or WebP |
| `animated_image` | No | Source contains animation |
| `source_too_large` | No | Byte, dimension, or pixel limit exceeded |
| `source_unreadable` | No | Image could not be safely decoded |
| `invalid_configuration` | No | Conversion configuration is invalid |
| `processing_limit` | No | Time or memory protection stopped the job |
| `output_limit` | No | The requested job exceeded generated-image or temporary-artifact limits |
| `temporary_storage` | Yes | Object storage failed temporarily |
| `temporary_worker` | Yes | Worker interruption may succeed on retry |
| `encoder_failure` | Usually no | Requested encoder failed deterministically |
| `packaging_failure` | Classified | Package generation or upload failed |
| `job_expired` | No | Retention ended |
| `job_cancelled` | No | User cancelled |
| `service_unavailable` | Yes | Required service is temporarily unavailable |

Internal exceptions map to one safe category. The frontend never receives raw exception text.

## 30. Technical acceptance criteria

Implementation-ready when: session+grant authorization tested; job IDs are not bearer tokens; uploads stream without full-memory buffering; all processing runs in workers; atomic state transitions and stale-job reconciliation are tested; idempotent requests and bounded width/variant/artifact limits are enforced; codec readiness is enforced; all assets are verified before Packaging; the canonical manifest drives code/ZIP; the counter increments exactly once and synthetic exclusion is internal-only; signed downloads are on demand; expiration revokes access and deletes all current/noncurrent copies; no partial output is downloadable; Redis persistence is configured; logs exclude sensitive data; worker permissions are restricted; health checks and alerts exist.

## 31. Decisions closed

Celery/Redis task queue with stale-job reconciliation; polling (not WebSockets); no PostgreSQL; API-streamed uploads (not browser-to-storage); HTTP-only cookie + Redis job grants; random job IDs (not bearer tokens); same-browser reopening until expiration; signed downloads on demand; all-or-nothing packaging in the worker; cancellation disabled after Packaging; up to 2 automatic retries; 8-width/32-variant defaults with artifact byte limits; canonical backend code generator; 60-second counter cache; internal-only synthetic test exclusion; local preferences until reset/schema change; 24-hour retention; 15-minute failed-artifact deletion target.

## 32. Evidence-dependent decisions

Require benchmarks or provider selection before production: S3 provider, managed Redis, exact package versions (Python, FastAPI, Celery, pyvips, libvips, Next.js), AVIF codec build, worker CPU/memory/concurrency, conversion timeout, classifier thresholds, quality defaults, rate limits, and hosting/autoscaling.
