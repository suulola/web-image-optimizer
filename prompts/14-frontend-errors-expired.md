# Prompt 14: Frontend — Error & Expired States

## Context

The four main frontend screens are built: Landing/Upload, Configure, Processing, and Results. Users can complete the full happy-path flow. But error states, expired jobs, and lost access are not yet handled gracefully.

## What to Build

Build the error/unavailable screen and integrate error handling across all existing pages. This is the catch-all for when the normal workflow can't continue.

### Page: `apps/web/app/jobs/[jobId]/error/page.tsx`

A shared error page that renders different content based on the authorized API error type. The page can be navigated to directly (e.g., opening an old bookmark) or redirected to from other pages. Do not trust a query parameter, URL fragment, or client-provided label as the source of truth for the error category.

#### Shared structure (all error states)

- Status icon (error/warning/info — not color alone)
- Plain-language heading
- Brief explanation
- What the user can do next
- Primary recovery action button
- Optional secondary action
- No raw technical details, stack traces, or internal paths

#### Error states

**Retryable processing failure:**
- Heading: "We could not finish your image pack"
- Content: "A temporary issue interrupted processing. No incomplete package was created."
- Actions: **"Retry conversion"** (calls retry API) / "Upload another image"
- Retry reuses validated settings and idempotency protections.

**Terminal processing failure:**
- Heading: "This image could not be processed"
- Content varies by safe error category (from the API's `failure_category`):
  - `encoder_failure` → "One of the required image encoders encountered an error."
  - `processing_limit` → "The image exceeded processing limits."
  - `output_limit` → "The requested outputs exceeded the job size limit. Choose fewer formats or widths, or reduce quality."
  - `source_unreadable` → "The image could not be read after upload."
  - `packaging_failure` → "The download package could not be created."
  - Generic fallback → "An unexpected error occurred during processing."
- Actions: **"Upload another image"** / "Try again" (only if backend says retryable)

**Cancelled:**
- Heading: "Conversion cancelled"
- Content: "Partial generated files are being deleted."
- Actions: **"Upload another image"**
- Do not offer "Return to settings" unless the architecture supports re-conversion from the same analyzed source.

**Expired:**
- Heading: "These files have expired"
- Content: "The source, generated files, and ZIP were temporary. They were deleted after the retention period and cannot be restored."
- Action: **"Upload the image again"**
- Do NOT show old filenames, previews, or asset details.
- Do NOT imply that support can restore deleted files.

**Lost or invalid access:**
- Heading: "This temporary job is unavailable"
- Content: "The session may have expired or this browser no longer has access."
- Action: **"Start a new conversion"**
- The response must NOT reveal whether a guessed job ID exists.

**Service unavailable:**
- Heading: "Image optimization is temporarily unavailable"
- Actions: **"Try again"** / "Return to home"
- If upload would also fail, disable the upload control with an explanation.

### Integration with existing pages

Update the existing pages to handle error cases:

**Landing page (`page.tsx`):**
- If the session creation fails repeatedly, show service-unavailable inline.
- If the config endpoint fails, disable upload and show a retryable service-unavailable message. The product must not hide or guess the active upload limits.

**Configure page:**
- If the job is no longer `ready_for_configuration` (e.g., expired, cancelled), redirect to the error page.
- If the source preview can't be loaded, show a placeholder but don't block configuration.
- If server-side conversion validation fails (422), show errors inline and don't navigate.

**Processing page:**
- If poll returns `failed` → redirect to error page with failure details.
- If poll returns `cancelled` → redirect to error page with cancelled state.
- If poll returns `expired` → redirect to error page with expired state.
- If poll returns 401/404 (lost access) → redirect to error page with lost-access state.

**Results page:**
- If the job is expired on load → redirect to error page.
- If a download fails (signed URL expired, job expired) → show inline error on that download button, attempt URL renewal for unexpired jobs.
- If manifest can't be loaded → show error page.

### Route handling

When a user navigates to `/jobs/{jobId}/configure`, `/jobs/{jobId}/processing`, or `/jobs/{jobId}/results`:
- Fetch job status first.
- If the state doesn't match the expected screen, redirect appropriately:
  - `ready_for_configuration` → configure page
  - `queued`/`processing`/`packaging` → processing page
  - `completed` → results page
  - `failed`/`cancelled`/`expired` → error page
  - 404 (unauthorized or nonexistent) → error page (lost access)

### Browser back navigation

- From Processing → Configure: show read-only settings or keep on Processing. Never allow mutation of an active job.
- From Results → Processing: redirect back to Results for a completed job.
- From Results → Configure: show read-only submitted settings. Edits require a new job.

### Accessibility

- Error headings use appropriate heading level.
- Focus moves to the error heading on page load.
- Recovery actions are keyboard accessible.
- Error state is not communicated by color alone.

## Reference Documentation

- `docs/screen-level-ux-specification.md` §10 (SCR-05: Error or unavailable — all substates)
- `docs/user-flows.md` §13 (expiration and cleanup flows), §15 (navigation and recovery rules)
- `docs/technical-system-specification.md` §29 (failure categories)

## Acceptance Criteria

1. Each error state (retryable, terminal, cancelled, expired, lost access, service unavailable) renders with the correct heading, explanation, and recovery actions.
2. Expired jobs show NO old filenames, previews, or asset details.
3. Lost-access responses don't reveal whether a job ID exists.
4. A failed job with `failure_retryable=true` shows the "Retry" option; non-retryable shows only "Upload another."
5. Navigating to a stale URL (e.g., `/jobs/{id}/configure` for a completed job) redirects to the correct page.
6. Browser back from Results to Configure shows read-only settings.
7. Processing page redirects to error on `failed`, `cancelled`, or `expired` status.
8. Results page handles expired download URLs gracefully (attempts renewal).
9. Focus moves to the error heading on error page load.
10. All error states work on mobile (320px).
