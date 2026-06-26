# Prompt 15: Security & Hardening

## Context

The full application works end-to-end: upload, analyze, configure, convert, package, download, cleanup, and all frontend screens including error handling. The core security foundations exist (session cookies, job grants, content validation, signed downloads), but production hardening is not yet applied.

## What to Build

Add the security controls, rate limiting, web headers, and input hardening needed before the MVP can face public traffic.

### Rate Limiting

Add rate limiting middleware to FastAPI. Use Redis-backed counters (sliding window or token bucket).

| Endpoint | Limit |
|---|---|
| `POST /session` | 30/hour per client IP |
| `POST /jobs` | 10/hour per IP, 20/day per session |
| `POST /jobs/{id}/source` | 10/hour per session |
| `POST /jobs/{id}/conversion` | 10/hour per session |
| `GET /jobs/{id}` (polling) | 120/minute per session |
| `POST /jobs/{id}/code` | 60/minute per session |
| `POST /jobs/{id}/downloads` | 60/minute per session |

When exceeded, return 429 with a `Retry-After` header and a problem response.

Use both session and IP signals to avoid punishing shared networks unfairly. These are starting values — make them environment-configurable.

### CSRF & Origin Validation

For all state-changing requests (`POST`, `PUT`, `DELETE`):
- Validate the `Origin` header matches the configured allowed origin(s).
- Reject requests with absent or untrusted `Origin` where browsers provide it.
- Validate `Host` and forwarded-host configuration.
- Accept only expected content types (`application/json`, `multipart/form-data`).
- Reject cross-site form-compatible mutation requests.

The `SameSite=Lax` cookie is a supplement, not a replacement for origin validation.

### Web Security Headers

Add response headers (via middleware or reverse proxy):

```
Strict-Transport-Security: max-age=31536000; includeSubDomains  (production only)
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Content-Security-Policy: default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; script-src 'self'
Referrer-Policy: strict-origin-when-cross-origin
```

Adjust CSP as needed for the Next.js frontend using nonces or hashes where practical. Do not add broad script allowances merely to make development tooling work; production and development policies may differ.

### Input Escaping & Sanitization

Audit and harden all user-provided values that appear in responses or generated output:

- **Filenames** displayed in the UI → HTML-escaped, no path components.
- **Error messages** → never include storage paths, hostnames, or stack traces.
- **Alt text** in generated code → properly escaped for HTML and JSX contexts.
- **Asset paths** in generated code → escaped, no `../` or absolute paths.
- **`sizes` expressions** → basic syntax validation, escaped in output.
- **ZIP entry names** → generated server-side from the manifest, never from user input. No `../`, absolute paths, or backslashes.
- **Content-Disposition filenames** → RFC-encoded, safe characters only.

Asset paths may be root-relative or URL paths intentionally entered for generated examples, but they must never be used as server filesystem or object-storage paths.

### Session Security Hardening

- Cookie: `HttpOnly; Secure; SameSite=Lax; Path=/`
  - `Secure` is mandatory in production, optional in development.
- Server stores only the keyed HMAC hash of the cookie value. The raw value never appears in logs, Redis keys, or error responses.
- Session expiry: 48 hours. Refresh on activity if desired.
- Maximum 2 active non-terminal jobs per session (configurable).

### Worker Isolation

Verify and document:
- Workers run as a non-root user in the Docker container.
- Container filesystem is read-only except bounded `/tmp`.
- CPU and memory limits are set in Docker Compose.
- Workers have no inbound public network route.
- Worker outbound is limited to Redis, S3, and monitoring.
- Workers have minimal S3 permissions (read source prefix, write outputs prefix, no public ACL creation).

### Upload Hardening

Review and tighten:
- Request body size limit enforced at the edge (or ASGI middleware), not just application code.
- Multipart upload streams or spools in bounded memory — verify the API never materializes a full 25 MiB upload as a Python `bytes` value.
- Partial multipart uploads are aborted on client disconnect or validation failure.
- File type is determined from decoded content, not extension or MIME header.

### Logging Safety

Audit all log statements to confirm none include:
- Image bytes or previews
- Original and safe display filenames
- EXIF values
- Session cookie values
- Job grant tokens
- Signed S3 URLs
- Internal storage keys (in user-facing logs)
- User-entered alt text, paths, or sizes

Random job IDs and safe error categories are sufficient for normal correlation.

### Synthetic Smoke-Test Exclusion

- The public API must not accept `synthetic_test_job` in job or conversion payloads.
- A production smoke test may set it only through the signed internal mechanism defined in the technical specification.
- The public edge strips the internal marker from ordinary traffic.
- Invalid marker signatures are rejected and cannot suppress the public counter.

### Transient Storage Retention

- Verify transient-bucket object versioning and replication are disabled, or lifecycle rules delete current, noncurrent, replicated, and incomplete multipart objects within policy.
- Verify storage/access logs do not export signed URL query strings.

### Per-Session Job Limit

Enforce a configurable maximum of active non-terminal jobs per session (default: 2). Return 429 or a clear error if exceeded. This prevents a single anonymous user from saturating the queue.

### Tests

- **Rate limiting:** Verify that exceeding the limit returns 429 with `Retry-After`.
- **Origin validation:** Verify that a request with an untrusted `Origin` is rejected for mutation endpoints.
- **Missing origin:** Verify behavior for requests with no `Origin` header.
- **Content-type enforcement:** Verify that a mutation with `text/plain` content type is rejected.
- **Filename escaping:** Test filenames containing `<script>`, `"`, `../`, and Unicode in API responses.
- **ZIP path safety:** Verify no `../` or absolute paths in generated ZIP entries.
- **Content-Disposition:** Verify safe filename encoding in download responses.
- **Cookie security:** Verify the Set-Cookie header has HttpOnly, SameSite, and (in production) Secure flags.
- **Session hash:** Verify the raw cookie value does not appear in Redis key names or log output.
- **Worker isolation:** Verify the worker container runs as non-root with a read-only filesystem.
- **Per-session limit:** Verify that creating a 3rd job when 2 are active returns an error.
- **Logging audit:** Run a workflow with synthetic sentinel values in filename/EXIF/alt-text and grep all log output for those sentinels.
- **Synthetic marker:** Public payload/header attempts cannot set counter exclusion; a valid internal signed request can.
- **Storage retention:** Noncurrent versions, replicas, and incomplete multipart uploads cannot survive beyond policy.

## Reference Documentation

- `docs/technical-system-specification.md` §21 (security architecture — all subsections), §22 (privacy architecture)
- `docs/functional-and-non-functional-requirements.md` §5.3 (NFR-SEC security requirements), §5.4 (NFR-PRI privacy requirements)

## Technical Constraints

- Rate limits must be configurable per environment — production values will be tuned with traffic data.
- Security headers must not break the Next.js frontend (test CSP carefully).
- Input validation is defense-in-depth — it supplements, not replaces, the content-based validation in the analysis worker.
- Do not implement authentication — the MVP is anonymous. These controls protect shared infrastructure, not user accounts.

## Acceptance Criteria

1. Exceeding rate limits returns 429 with `Retry-After`.
2. Mutation requests with untrusted `Origin` are rejected.
3. Response headers include `X-Content-Type-Options`, `X-Frame-Options`, and CSP.
4. Filenames with `<script>` tags are safely escaped in all API responses.
5. ZIP entries contain no path traversal characters.
6. Session cookie has HttpOnly and SameSite=Lax.
7. Raw session cookie value appears nowhere in Redis keys or logs.
8. Worker Docker container runs as non-root.
9. Creating more than 2 active jobs per session is blocked.
10. Synthetic sentinel values in filenames/EXIF do not leak into logs.
11. Public clients cannot suppress counting with a synthetic-test marker.
12. Transient storage cannot retain recoverable object versions or replicas beyond policy.
13. All security tests pass.
