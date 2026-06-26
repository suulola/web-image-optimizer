# Prompt 11: Frontend — Configure Page

## Context

The landing page is built. Users can upload an image, it gets analyzed, and they're navigated to `/jobs/{jobId}/configure`. The API returns source analysis (dimensions, format, transparency, classification) and recommendations (formats, widths, quality). The session cookie is set.

## What to Build

Build the Configure page — the most complex frontend screen. It uses progressive sections to guide users through format selection, width selection, quality, image role, code preferences, and a final review before conversion.

### Page: `apps/web/app/jobs/[jobId]/configure/page.tsx`

On mount:
1. Fetch job status (must be `ready_for_configuration`).
2. Extract source analysis and recommendations.
3. Pre-fill all sections with recommended defaults.
4. Restore any compatible autosaved preferences from localStorage (revalidate against this source).

### Layout

**Desktop** (wider viewports):
- Left/main column (~2/3): progressive configuration sections
- Right column (~1/3): sticky source preview + live output summary
- Summary unsticks before overlapping the footer

**Mobile** (narrow viewports):
- Source preview and summary above configuration
- Sections stack vertically
- Only the active section expanded by default
- Completed sections collapse to a summary line

### Source summary panel (sidebar)

- Oriented preview image (from `/api/v1/jobs/{jobId}/preview`, contained, not cropped)
- Safe display filename
- Actual format, file size, width × height, aspect ratio
- Transparency status
- Classification (when confident): "Likely photograph" / "Likely graphic" / "Classification uncertain"
- "Choose a different image" link (back to upload, with confirmation if settings changed)

### Progressive sections

Six sections, revealed in order. A section becomes available when the previous one is valid. Completed sections remain editable. Each section shows a number, heading, one-sentence purpose, and a completion summary.

#### Section 1: Output Formats

Four selectable format cards (checkbox semantics):
- **AVIF** — "Usually smallest for photos. Slower to encode. Pair with a fallback."
- **WebP** — "Strong compression, broad support, handles transparency."
- **JPEG** — "Universal photo compatibility. No transparency."
- **PNG** — "Lossless, sharp edges, transparency. Large for photos."

Each card shows: checkbox, format name, "Recommended" badge when applicable, one-line use case, one-line tradeoff, transparency support indicator.

Rules:
- Pre-select based on recommendations.
- At least one format required (block progression if zero).
- Selecting PNG for a likely photograph → non-blocking warning.
- Selecting JPEG for a likely graphic → non-blocking warning.
- Modern format only → compatibility guidance.

**Transparent source + JPEG selected:**
- Inline warning: "JPEG does not support transparency."
- Color input + text field for background color (suggest `#ffffff`).
- Checkbox: "Use this background for JPEG" — must be checked to proceed.
- Section is incomplete until a valid color + confirmation exists.
- Deselecting JPEG removes the requirement.

Summary example: "AVIF, WebP, and JPEG selected"

#### Section 2: Responsive Sizes

- Preset width toggles: 400, 800, 1200, 1600 (only those ≤ source width shown as preselected).
- Source-width chip (always shown, often recommended).
- Custom width input: label "Add a custom width", numeric input, "Add width" button.
- Selected widths list with calculated heights: `{width} × {height}`.
- Total variant count: `{formats} × {widths} = {total} assets`.
- Display active limits from `/api/v1/config` (default: 8 unique widths and 32 variants).

Rules:
- Duplicate widths are normalized (no duplicates in the list).
- Widths sorted ascending.
- At least one width required.
- One width → info message: "`srcset` may offer limited benefit with a single width."
- More than the configured unique-width limit → blocking field/section error.
- A format or width selection that would exceed the configured variant limit → blocking error showing the calculated count and active limit.

**Upscaling dialog** (when a width > source width is entered):
- Don't add it immediately.
- Modal/dialog: "This width ({requested}px) is larger than the source ({source}px). Upscaling adds pixels but not real detail."
- Actions: "Add upscaled width" / "Keep original maximum"
- Confirmed upscaled widths show a persistent "Upscaled" marker.

Summary example: "400, 800, and 1200 px · 9 generated assets"

#### Section 3: Quality & Optimization

- Preset radio group: Smaller file / **Balanced** (default) / Higher quality
- Selecting a preset sets AVIF/WebP/JPEG values automatically.
- Expandable "Advanced" section with numeric inputs for each selected lossy format.
- PNG shows: "Optimized lossless compression" (no quality input).
- Note: "Quality values are not equivalent across formats."

Fixed MVP behavior (not a checkbox):
- "Unnecessary metadata, including EXIF metadata, will be removed. Orientation is applied first."

Summary example: "Balanced quality · Metadata removed"

#### Section 4: Image Role & Loading

Radio group (single select):
- **Hero or likely LCP** → "Loads immediately · High fetch priority · Optional preload"
- **Above the fold** → "Loads immediately · Normal priority"
- **Below the fold** → "Lazy loading · Async decoding"
- **Logo or icon** → "Eager by default · Preserve transparency · Prefer original SVG when available"

Each option shows a compact behavior preview.

Summary example: "Below the fold · Lazy loading enabled"

#### Section 5: Code Preferences

- `sizes` expression — prepopulated from recommendation rules, editable text input.
  - Label it as a starting point, note it should match the layout.
- Asset path prefix — default `/images/`, editable.
- Alt text — empty by default. "This image is decorative" checkbox sets `alt=""`.
  - If decorative is unchecked and alt is empty → non-blocking warning before conversion.
- Changes here should update all code previews consistently.

Summary example: "`/images/` path · Custom sizes · Alt text needs review"

#### Section 6: Review & Convert

Compact configuration summary showing all selections:
- Source info, formats, widths, variant count, quality, transparency handling, upscaling, role, sizes, code targets, metadata note, retention note.
- Grouped warnings by severity.
- Primary action: **"Convert image"** button.
- Secondary: "Edit a section", "Reset to recommendations", "Choose a different image."

### Submission behavior

When "Convert image" is clicked:
1. Validate every section client-side.
2. If invalid → show error summary above sections, link each error to its section, focus the summary, expand sections with errors.
3. If valid → disable button, show "Starting conversion...", POST to `/api/v1/jobs/{jobId}/conversion`.
4. If server validation fails → return to the affected section with the server error message.
5. If accepted → navigate to `/jobs/{jobId}/processing`.

### Local autosave

Save to `localStorage` (debounced, ~500ms):
- Selected formats, widths, quality values, image role, sizes, asset path, code preferences, section completion state.
- Schema version for forward compatibility.

**Never save:** image bytes, EXIF values, signed URLs, session/job credentials.

On page load with a new source:
- Restore compatible saved preferences.
- Revalidate: remove widths > source width (unless re-confirmed), re-evaluate transparency/JPEG, re-check format applicability.
- Show: "Settings restored from this device" with a note of any corrections.
- Provide "Reset to defaults" action.

If localStorage is unavailable, the page works normally for the current session.

### Accessibility

- Each section has a heading and discoverable state (complete/current/error).
- Progressive sections don't trap keyboard focus.
- A "Continue" button within a section can move focus to the next section heading.
- Format cards use native or ARIA checkbox semantics.
- Image role uses radio group semantics.
- Upscaling dialog traps focus and supports Escape.
- Blocked submission focuses the error summary.

## Reference Documentation

- `docs/screen-level-ux-specification.md` §7 (SCR-02: Configure — all subsections 7.1–7.14)
- `docs/conversion-and-recommendation-rules.md` §7 (format recommendations), §8 (width recommendations), §9 (quality), §15 (image role and loading rules)
- `docs/user-flows.md` §9 (configuration flows)

## Acceptance Criteria

1. The page loads with recommendations pre-selected based on the source analysis.
2. All 6 sections are navigable progressively — completing one reveals the next.
3. Completed sections can be edited, and dependent sections update when earlier ones change.
4. Format cards show correct recommendations and warnings for the source type.
5. Transparent source + JPEG selection shows the background color requirement inline.
6. Width upscaling beyond source width triggers the confirmation dialog.
7. Quality preset changes update the individual format values.
8. "Convert image" submits to the API and navigates to the processing page on success.
9. Invalid submission shows an error summary with links to affected sections.
10. Autosave persists and restores settings across page refreshes.
11. The page works at 320px width and with keyboard navigation.
12. Width and format controls prevent submission above the server-provided width and variant limits, while the server remains authoritative.
