# Prompt 12: Frontend — Processing Page

## Context

The Configure page submits a valid conversion configuration and navigates to `/jobs/{jobId}/processing`. The API transitions the job to `queued` and enqueues the Celery task. The status endpoint returns progress information including `completed_units`, `total_units`, and state changes.

## What to Build

Build the Processing page that shows factual job progress, supports cancellation, handles retries, and navigates to Results on completion.

### Page: `apps/web/app/jobs/[jobId]/processing/page.tsx`

#### Page content

- Heading: "Creating your image pack"
- Source thumbnail (from the preview endpoint) and safe filename
- Current job stage (user-friendly label)
- Stage description
- Progress indicator
- Summary of what was requested: formats, widths, total asset count
- Cancellation action (when available)
- Reassurance: "Processing continues on the server if you close or refresh this page."

#### Stage model (user-facing labels)

Map the API states to user-friendly stages:

| API state | User label | Description |
|---|---|---|
| `queued` | Waiting for a worker | "Your job is in the queue." |
| `processing` | Generating image variants | "Creating {completed}/{total} assets..." |
| `packaging` | Packaging files | "Building your downloadable package..." |
| `completed` | Complete | (navigate away immediately) |

#### Progress behavior

- When `completed_units` and `total_units` are available: show a determinate progress bar with text like "6 of 15 assets generated" and a percentage.
- When only the stage is known (e.g., `packaging`): show an indeterminate indicator with stage text.
- **Never** show a timer-based fake percentage.
- **Never** show an estimated completion time (no production evidence yet).

#### Polling

Implement a polling hook (`useJobPolling` or similar):

- Poll `GET /api/v1/jobs/{jobId}` at the intervals from the API spec:
  - `queued` / `processing` / `packaging`: every 1.5 seconds
  - Network failure: exponential backoff up to 10 seconds with jitter
- Stop polling on terminal states: `completed`, `failed`, `cancelled`, `expired`.
- On temporary poll failure:
  - Keep the last confirmed state visible.
  - Show "Reconnecting..." indicator.
  - Do not announce every retry to screen readers.
- On permanent access loss (401/404):
  - Navigate to the error page (lost access).

#### State transitions

- **`completed`**: Announce "Your image pack is ready." Navigate to `/jobs/{jobId}/results`. Focus the Results heading.
- **`failed`**: Navigate to the error page with the failure details.
- **`cancelled`**: Navigate to the error page with cancelled state.
- **`expired`**: Navigate to the error page with expired state.

#### Cancellation UI

**While `queued`:**
- Show "Cancel conversion" button.
- Lightweight confirmation (or no confirmation since little work has started).

**While `processing`:**
- Show "Cancel processing" button.
- Confirmation dialog: "Generated files will be deleted. Cancel processing?" with "Cancel processing" / "Keep processing" actions.

**While `packaging`:**
- Cancellation is disabled.
- Show: "Your files are being packaged and will be ready shortly."

**After cancel is requested:**
- Show "Cancelling..." state.
- Wait for backend confirmation (poll until state changes to `cancelled`).
- Do not report cancellation until confirmed.

#### Automatic retry display

If the backend returns the safe `retrying` status/message for a transient failure:
- Show "Retrying a temporary processing issue..." (from the `retrying` or `processing` state with retry info).
- Don't ask the user to resubmit.
- Don't expose raw retry counts.
- If retries are exhausted → transition to failed.

#### Browser refresh

- On refresh, restore the Processing page from the job ID in the URL.
- Resume polling.
- The job continues independently on the server.

### Accessibility

- Stage changes announced via a polite live region.
- Don't announce every poll — only meaningful stage changes.
- Progress bar has accessible label and value.
- Cancel button has clear accessible name.
- Cancellation dialog traps focus, supports Escape, restores focus on close.
- Processing indicator doesn't rely on motion alone.

### Responsive

- Works on mobile (320px+).
- Cancel button accessible without scrolling.
- Progress information readable at 200% zoom.

## Reference Documentation

- `docs/screen-level-ux-specification.md` §8 (SCR-03: Processing — all subsections)
- `docs/user-flows.md` §10 (conversion and processing flows: UF-19 through UF-23)
- `docs/technical-system-specification.md` §11 (polling contract)

## Acceptance Criteria

1. The page displays the current processing stage with a progress indicator.
2. Polling updates the display within ~2 seconds of a state change.
3. Completion navigates to the Results page with an announcement.
4. Cancel during `queued` immediately requests cancellation.
5. Cancel during `processing` shows a confirmation dialog.
6. Cancel during `packaging` is disabled with an explanation.
7. A temporary polling failure shows "Reconnecting..." and recovers.
8. Browser refresh resumes polling without submitting a duplicate job.
9. Screen reader announces stage changes without repetitive noise.
10. The page is usable at 320px width.
