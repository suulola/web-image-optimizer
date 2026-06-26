# Prompt 09: Cleanup, Retention & Counter

## Context

The full backend pipeline works end-to-end: upload, analyze, convert, package, download. Jobs reach `completed` state and the counter increments. But there's no expiration — completed jobs stay forever, failed job artifacts linger, and old sessions never expire.

## What to Build

Implement the cleanup scheduler, expiration logic, and the public counter API endpoint.

### Module: `python/web_image_optimizer/jobs/`

#### `cleanup.py` — Cleanup worker

Create a Celery task `run_cleanup` scheduled to run every 5 minutes (via Celery Beat or equivalent):

1. **Find expired completed jobs** (where `now > expires_at` and state is `completed`):
   - Retain only the existing session-to-job grant needed to read the minimal expired status tombstone until the earlier of session expiry or tombstone expiry.
   - Reject manifest, preview, code, retry, cancel, and download operations for the expired job even while that status-only grant remains.
   - Transition state to `expired`.
   - Delete from S3: source (if still in quarantine), preview, all outputs, manifest, ZIP.
   - Remove sensitive fields from the Redis job record (analysis, configuration, manifest refs).
   - Keep only a minimal tombstone: `job_id`, `state=expired`, `expires_at`, `schema_version`.

2. **Find failed/cancelled jobs** due for cleanup (where `now > cleanup_due_at`):
   - Delete from S3: source, preview, any partial outputs.
   - Remove sensitive fields from Redis.
   - Keep the tombstone for the expired-job screen.

3. **Find abandoned upload reservations** (state is `uploading` and created > 30 minutes ago):
   - Abort any partial S3 multipart upload.
   - Delete the quarantine source if it exists.
   - Transition to `failed` or remove the job record.

4. **Find abandoned analyzed jobs** (state is `ready_for_configuration` and created > 24 hours ago):
   - Clean up source and preview.
   - Transition to `expired`.

5. **Reconcile stale nonterminal jobs** at least every minute:
   - Re-enqueue a `queued` job with no live task/lease after the queue-age threshold.
   - Re-enqueue a `processing` job whose lease expired when retry budget remains.
   - Mark the job failed when attempts are exhausted.
   - Never overwrite a live lease or newer terminal state.

**Cleanup rules:**
- Deletion is idempotent — deleting an already-missing object is a success.
- Transient S3 failures retry with backoff. Persistent failures emit an alert metric.
- Expired jobs must NOT decrement the historical processed-image counter.
- Cleanup must not process the same job concurrently (use a short Redis lock per job).

#### Retention defaults (environment-configurable):

| Data | Retention |
|---|---|
| Completed job artifacts | 24 hours after completion |
| Failed/cancelled artifacts | 15 minutes after terminal state |
| Upload reservation | 30 minutes |
| Abandoned analyzed job | 24 hours from creation |
| Session | 48 hours |
| Signed download URL | 5 minutes (self-expiring) |

### S3 lifecycle safeguard

Document (and if using MinIO, configure) a lifecycle rule that deletes any object under the `quarantine/` and `jobs/` prefixes after 72 hours as a defense-in-depth failsafe. Application cleanup remains responsible for the 24-hour behavior. Keep transient-bucket versioning and replication disabled locally; production configuration must delete current, noncurrent, replicated, and incomplete multipart objects within policy.

### API endpoint: `routes/stats.py`

```
GET /api/v1/stats/images-processed
```

Response:
```json
{
  "count": 5000,
  "as_of": "2026-06-25T18:00:00Z"
}
```

- May be cached for 60 seconds (use the Redis cache from the counter module).
- Counter-read failure does not affect conversion endpoints — return 503 for this endpoint only.
- Expose only the aggregate count. No user, file, or job information.

### Job expiration in the status API

Update the `GET /api/v1/jobs/{job_id}` endpoint (from prompt 08):
- If the job state is `expired`, return a response with:
  - `state: "expired"`
  - `ui_stage: "error"`
  - A safe message: "These files have expired and were automatically deleted."
- The response must NOT include old filenames, previews, asset details, or download links.
- The response must NOT imply that support can restore deleted files.
- Expired jobs cannot issue new download URLs or manifest access.

### Celery Beat configuration

Configure the scheduler to run:
- `run_cleanup` every 5 minutes
- stale-job reconciliation every 1 minute
- Any other periodic tasks needed

Use Celery Beat with Redis as the schedule store, or a platform scheduler.

### Tests

- **Time-controlled integration test:** Create a completed job with a very short retention (e.g., 2 seconds). Wait for cleanup to run. Verify:
  - Job state is `expired`
  - S3 objects are deleted (source, outputs, manifest, ZIP)
  - Signed URL renewal fails
  - Status API returns expired state
  - A different or expired session cannot discover the tombstone from the job ID
  - Counter value is unchanged (not decremented)

- **Integration test:** Create a failed job. Verify cleanup deletes artifacts within the target window.

- **Integration test:** Create an abandoned upload (old `uploading` state). Verify cleanup removes it.

- **Integration test:** Cleanup of an already-cleaned job is idempotent (no errors).

- **Integration test:** `GET /api/v1/stats/images-processed` returns the correct count.

- **Integration test:** Counter endpoint returns 503 when Redis counter is unavailable, but other endpoints still work.

- **Unit test:** Expired jobs are not decremented from the counter.
- **Failure-injection test:** Terminate a worker after it acquires a job; verify the expired lease causes one safe requeue and no duplicate finalization.
- **Security/integration test:** Only the authenticated internal smoke-test mechanism can set `synthetic_test_job`; public payload attempts cannot suppress counting.

## Reference Documentation

- `docs/technical-system-specification.md` §20 (retention and deletion policy), §13.7 (counter), §5.6 (cleanup scheduler)
- `docs/functional-and-non-functional-requirements.md` §4.17 (FR-EXP requirements)

## Technical Constraints

- Cleanup must be idempotent — safe to run multiple times for the same job.
- Cleanup must not run in the API process — it runs as a Celery task.
- Expiration must revoke artifact and mutation access before deletion completes while allowing only an authorized minimal expired-status response.
- The counter is never decremented. Expiration removes files, not history.
- S3 lifecycle rules are defense-in-depth, not a replacement for application cleanup.

## Acceptance Criteria

1. A completed job's artifacts are deleted after the retention period.
2. An expired job returns `expired` state with a safe message — no old file details.
3. Failed/cancelled job artifacts are cleaned up within the target window.
4. Abandoned uploads are cleaned up after 30 minutes.
5. Counter value persists correctly after cleanup and Redis restart.
6. `GET /api/v1/stats/images-processed` returns the correct count with caching.
7. Cleanup is idempotent and handles transient S3 failures with retry.
8. Stale queued/processing jobs recover without relying solely on Celery broker redelivery.
9. Object-storage versioning/replication settings cannot retain recoverable file copies beyond policy.
10. All tests pass.
