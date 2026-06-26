# Prompt 03: Storage Layer & Job Model

## Context

The monorepo is scaffolded and the image processing core (pyvips pipeline, analysis, naming) is working with passing tests. Docker Compose runs Redis, MinIO, FastAPI, Celery worker, and Next.js.

## What to Build

Build the Redis job state machine, S3 storage abstraction, and anonymous session model. These form the infrastructure layer that the API and workers depend on.

### Module: `python/web_image_optimizer/storage/`

#### `s3.py` — S3 storage client

Build a storage client wrapping boto3 that:

- Connects to the configured S3-compatible endpoint (MinIO locally, real S3 in production).
- Supports these operations:
  - `upload_object(key, data, content_type)` — upload bytes to a key
  - `upload_fileobj(key, fileobj, content_type)` — stream upload from a file-like object
  - `download_fileobj(key, fileobj)` — stream an object into a bounded file-like spool
  - `download_object(key) -> bytes` — download an object
  - `generate_signed_url(key, filename, expires_in=300) -> str` — generate a pre-signed GET URL with a Content-Disposition filename
  - `delete_object(key)` — delete a single object
  - `delete_prefix(prefix)` — delete all objects under a prefix
  - `object_exists(key) -> bool` — check if an object exists
  - `head_object(key) -> dict` — get object metadata (size, content type)
- All keys use this internal layout (the browser never sees these):
  ```
  quarantine/{job_id}/source
  jobs/{job_id}/preview/preview.webp
  jobs/{job_id}/outputs/{asset_id}/{safe-filename}
  jobs/{job_id}/manifest/manifest.json
  jobs/{job_id}/package/{safe-package-name}.zip
  ```
- Configuration via environment variables: endpoint, region, bucket, access key, secret key.

### Module: `python/web_image_optimizer/jobs/`

#### `states.py` — Job state machine

Define the 10 job states as an enum:
- `uploading`, `analyzing`, `ready_for_configuration`, `queued`, `processing`, `packaging`, `completed`, `failed`, `cancelled`, `expired`

Define a transition table — only these transitions are allowed:
```
uploading → analyzing, cancelled, failed
analyzing → ready_for_configuration, failed, cancelled
ready_for_configuration → queued, cancelled
queued → processing, cancelled, failed
processing → packaging, cancelled, failed
packaging → completed, failed
completed → expired
failed → expired, queued (retry only)
cancelled → expired
```

Provide a `validate_transition(current, target) -> bool` function.

#### `repository.py` — Redis job repository

Build a repository class that manages job records in Redis:

- `create_job(session_hash, display_filename, declared_size) -> Job` — creates a job in `uploading` state with a random UUIDv4 ID.
- `get_job(job_id) -> Job | None`
- `transition(job_id, from_state, to_state, **updates)` — atomic state transition using a Redis script. Fails if current state doesn't match `from_state`.
- `update_job(job_id, **fields)` — update non-state fields.
- `set_expiration(job_id, expires_at)` — set the TTL and expiration timestamp.
- `find_expired_jobs() -> list[str]` — find jobs past their `expires_at`.
- `find_cleanup_due() -> list[str]` — find failed/cancelled jobs due for artifact cleanup.
- `find_stale_nonterminal_jobs(now) -> list[str]` — find queued/processing jobs whose task or processing lease has expired.
- `acquire_lease(job_id, attempt_id, ttl_ms)`, `renew_lease(...)`, and `release_lease(...)`.
- `request_cancellation(job_id)` and `is_cancellation_requested(job_id)`.
- `finalize_completed(job_id, manifest_ref, package_ref)` — atomically complete the job and increment the public counter unless it is an internally authorized synthetic test job.

Job record fields (stored as a Redis hash at `job:{job_id}`):
- `schema_version`, `job_id`, `owner_session_hash`, `state`
- `created_at`, `updated_at`, `completed_at`, `expires_at`, `cleanup_due_at`
- `source_display_filename`, `source_object_ref`, `source_digest`
- `source_analysis_json`, `recommendations_json`
- `validated_configuration_json`, `configuration_hash`
- `manifest_object_ref`, `package_object_ref`
- `failure_category`, `failure_public_code`, `failure_retryable`
- `attempt_count`, `cancellation_requested`, `counter_incremented`
- `synthetic_test_job` (server-internal only; never accepted from public payloads)
- `rule_version`, `manifest_version`, `template_version`

#### `session.py` — Anonymous session model

- `create_session() -> tuple[session_id, session_hash]` — generate a cryptographically random session ID. Store only the keyed hash in Redis at `session:{hash}` with a 48-hour TTL.
- `validate_session(session_hash) -> bool` — check if the session exists and hasn't expired.
- `grant_job(session_hash, job_id)` — add the job ID to `session:{hash}:jobs` set.
- `has_grant(session_hash, job_id) -> bool` — check if the session has access to the job.
- `revoke_job(session_hash, job_id)` — remove a job grant.
- Ensure the session job-grant set expires with the owning session so orphan grants do not remain.

#### `idempotency.py` — Idempotency keys

- `check_or_set(session_hash, operation, key, fingerprint) -> tuple[bool, dict | None]` — if the key exists with the same fingerprint, return `(True, previous_result)`. If the key exists with a different fingerprint, raise a conflict error. If new, store it with a 24-hour TTL.
- `record_result(session_hash, operation, key, result)` — update the stored result.

#### `counter.py` — Processed-image counter

- Counter increment is called only through `finalize_completed`, in the same atomic script as the `packaging → completed` transition. It skips increment when the trusted `synthetic_test_job` field is true.
- `get_count() -> int` — read the counter value. Cache in Redis with a 60-second TTL at `stats:images_processed:cache`.

### Tests

Write tests in `tests/unit/test_jobs/` and `tests/integration/test_storage/`:

- Unit test every valid and invalid state transition.
- Unit test that terminal states (completed, cancelled, expired) are immutable (except completed→expired).
- Unit test that `failed→queued` requires explicit retry authorization.
- Integration test that `create_job` + `get_job` round-trips correctly in Redis.
- Integration test that `transition` with wrong `from_state` fails atomically.
- Integration test that `finalize_completed` is idempotent (calling twice for the same job only increments once).
- Integration test that a synthetic test job completes without incrementing the counter and that public job creation cannot set the synthetic flag.
- Integration test lease acquisition, renewal, expiry, and stale-job discovery.
- Integration test that S3 `upload_object` + `download_object` round-trips.
- Integration test that `delete_prefix` removes all objects under a prefix.

## Reference Documentation

- `docs/technical-system-specification.md` §7 (session model), §12 (state machine), §13 (Redis data model), §14 (object storage)
- `docs/conversion-and-recommendation-rules.md` §11 (naming for storage keys)

## Technical Constraints

- State transitions must be atomic (use Redis Lua scripts or MULTI/EXEC).
- Redis must be persistent — the counter and job state are authoritative data, not cache.
- The raw session cookie value must never appear in Redis keys or logs — only the hash.
- Unauthorized and nonexistent jobs must produce equivalent responses (no information leakage).
- Signed download URLs must never be stored in Redis or the manifest.
- Object storage keys are internal — never exposed to the browser.
- The production transient bucket must not retain noncurrent or replicated file copies beyond retention; local MinIO configuration should keep versioning disabled unless lifecycle tests cover every version.

## Acceptance Criteria

1. All 10 job states are defined and the transition table rejects invalid transitions.
2. Job create/read/transition works against a real Redis instance.
3. Session create/validate/grant works against Redis with proper TTLs.
4. Idempotency keys detect same-fingerprint replays and different-fingerprint conflicts.
5. Atomic finalization and counter increment are idempotent per job, skip authenticated synthetic tests, and persist across restarts.
6. S3 upload/download/delete/signed-URL works against MinIO.
7. All unit and integration tests pass.
8. Processing lease and stale-job discovery primitives are available for later worker and cleanup prompts.
