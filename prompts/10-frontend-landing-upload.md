# Prompt 10: Frontend — Landing & Upload Page

## Context

The full backend API is working: session creation, configuration endpoint, job creation, upload, analysis, conversion, manifest, code preview, downloads, cleanup, and counter. The Next.js app (`apps/web/`) exists but has no pages beyond the default scaffold.

## What to Build

Build the landing page — the first screen users see. It explains the product, establishes trust, and lets the user upload one image. This page handles multiple states: initial, drag-over, uploading, analyzing, and various error states.

### API Client

First, create a shared API client module at `apps/web/lib/api.ts`:

- Base URL: `/api/v1` (same-origin, proxied through Next.js or direct)
- `createSession()` — `POST /api/v1/session` (call on app load, credentials: include)
- `getConfig()` — `GET /api/v1/config`
- `getImageCount()` — `GET /api/v1/stats/images-processed`
- `createJob(data)` — `POST /api/v1/jobs`
- `uploadSource(jobId, file)` — `POST /api/v1/jobs/{id}/source` with multipart, track upload progress via XMLHttpRequest or fetch with ReadableStream
- `getJobStatus(jobId)` — `GET /api/v1/jobs/{id}`
- All requests include credentials (cookies).
- Include an `Idempotency-Key` header only on mutation endpoints whose API contract supports it.
- On `401` while creating a new job from the upload flow, create a new anonymous session once and retry.
- On `401` for an existing job route, do not silently create a new session and retry because the replacement session will not own the job grant; surface the lost-access state.

Configure Next.js to proxy `/api` requests to the FastAPI backend (via `next.config.js` rewrites for development).

### Page: `apps/web/app/page.tsx`

#### Content hierarchy (top to bottom):

1. **Hero section**
   - Heading: "Turn one large image into a website-ready responsive image pack"
   - Subtext: "Generate optimized AVIF, WebP, JPEG, and PNG files, responsive sizes, implementation code, and a downloadable package."

2. **Upload control** — the primary interactive element
   - A drop zone area with a "Choose image" button backed by a hidden file input.
   - Text: "Drop one image here, or choose a file"
   - Below: "Supports JPEG, PNG, or WebP"
- Show active limits from the config endpoint (e.g., "Up to 25 MB, max 12,000 px")
- Treat the configured byte value as authoritative; the default 26,214,400 bytes is displayed as 25 MB.

3. **Privacy statement** — directly below or inside the upload area
   - Exact text: "Uploaded and generated files are private, temporary, and automatically deleted."
   - Supporting: "Completed files are retained for 24 hours by default."
   - A "How deletion works" expandable disclosure (not a separate page).

4. **Processed-image counter** — fetched from the stats endpoint
   - Format: "{count} images processed"
   - Show zero truthfully.
   - If the endpoint fails, omit the counter — don't block upload.

5. **How it works** — brief 3-4 step explanation
   - Upload → Configure → Process → Download

#### Upload states:

**Initial state:**
- Drop zone has neutral styling.
- "Choose image" button is enabled.
- No filename or preview shown.

**Drag-over state:**
- Drop zone highlighted (border + background change, not color alone).
- Text changes to "Drop the image to upload".
- Exiting the zone restores initial state.

**Local validation (before upload starts):**
- Multiple files → error: "Only one image can be processed per job."
- File too large (client-side check) → error with the limit.
- Obviously wrong type (client-reported) → error listing supported formats.
- These are preliminary — the server re-validates everything.

**Uploading state:**
- Show filename and file size.
- Determinate progress bar with text: "Uploading 42%"
- "Cancel upload" button.
- If progress can't be measured, show indeterminate indicator with "Uploading image..."

**Analyzing state:**
- Show "Checking image..." with a brief explanation.
- Retain filename and file size.
- Disable/remove cancel if the server doesn't support it.

**Upload cancelled:**
- Return to initial state.
- Brief non-persistent message: "Upload cancelled."
- Focus on the "Choose image" button.

**Error states** (show adjacent to the upload control):

| Condition | Message | Recovery action |
|---|---|---|
| Multiple files | Only one image per job | Choose one image |
| Unsupported type | Supported: JPEG, PNG, WebP | Choose another |
| SVG | SVG processing is not supported in this version | Upload JPEG, PNG, or WebP |
| Animated | Animated images not supported; consider MP4/WebM | Choose a static image |
| File too large | Shows limit and detected size | Choose smaller |
| Dimensions exceeded | Shows limit and detected value | Resize and retry |
| Corrupt/unreadable | Could not read as a valid image | Try another file |
| Upload interrupted | Upload didn't finish | Retry |

Errors must never show stack traces or internal paths.

**Success → navigation:**
- When analysis succeeds, navigate to `/jobs/{jobId}/configure`.
- Announce: "Image analyzed. Configure your output."

### Layout shell: `apps/web/app/layout.tsx`

Create a minimal application shell:
- Header: "Web Image Optimizer" (links to `/`)
- Short descriptor on larger screens: "Website-ready responsive image packs"
- Footer: supported formats, privacy link, version
- No account/sign-in controls

### Shared components

- `UploadZone` — the drop zone + file input component
- `ProgressBar` — determinate/indeterminate progress
- `ErrorMessage` — inline error with icon + recovery action
- `PrivacyStatement` — the exact privacy text with expandable details

### Responsive behavior

- Single column on mobile (320px minimum).
- Upload control visible without scrolling past all supporting content.
- Drop zone is not an oversized ambiguous button — the file input/button remains the keyboard-accessible control.

### Accessibility

- File input is keyboard accessible.
- Drag-and-drop has the file picker as an equivalent alternative.
- Upload progress changes are announced via a live region (at meaningful intervals, not every percentage).
- Error messages are associated with the upload control.
- Focus moves to the error message after a validation failure.

## Reference Documentation

- `docs/screen-level-ux-specification.md` §3 (information architecture), §4 (global shell), §6 (SCR-01: Landing and upload)
- `docs/user-flows.md` §7 (landing and upload flows), §8 (validation flows)

## Acceptance Criteria

1. The landing page loads and displays the hero, upload control, privacy statement, and counter.
2. Dragging a file over the drop zone shows the highlighted state.
3. Selecting a valid JPEG through the file picker starts upload with a progress bar.
4. Upload completes and the page shows "Checking image..." during analysis.
5. After analysis, the browser navigates to the configure route.
6. Dropping multiple files shows the "one image per job" error.
7. Selecting an SVG shows the SVG-specific rejection message.
8. The privacy statement text is visible near the upload control.
9. The counter displays correctly (or is gracefully hidden on failure).
10. The page is usable at 320px width and with keyboard only.
11. If the configuration endpoint is unavailable, upload remains disabled with a retryable service message so the page never displays or enforces stale limits.
