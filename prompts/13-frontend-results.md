# Prompt 13: Frontend — Results Page

## Context

The Processing page polls until the job completes and then navigates to `/jobs/{jobId}/results`. The API provides the completed public manifest (assets with filenames, dimensions, sizes, savings), the code preview endpoint, and signed download URLs.

## What to Build

Build the Results page — where users evaluate their generated assets, copy implementation code, and download files.

### Page: `apps/web/app/jobs/[jobId]/results/page.tsx`

On mount: fetch the job status (must be `completed`) and the public manifest.

#### Page hierarchy (top to bottom):

**1. Completion header**
- Heading: "Your image pack is ready"
- Summary: "{N} assets generated in {M} formats"
- **"Download all"** primary action button
- Exact expiration: "Expires on {localized date and time}"
- Privacy reminder: "Uploaded and generated files are automatically deleted."

**2. Overview metrics**
- Original source size
- Total generated image size
- ZIP package size
- Number of assets, selected formats, responsive widths

**3. Warnings** (persistent, above the asset table)
- Transparency flattened to a chosen color
- One or more outputs upscaled
- One or more outputs larger than the source
- Single-width package with limited responsive benefit

**4. Generated assets table/cards**

**Desktop table** with columns:
- Filename
- Format
- Dimensions (W × H)
- File size
- Change from source (e.g., "42% smaller", "18% larger", "About the same size")
- Status badge: "Smallest at this width" (when applicable)
- Download button per row

Default grouping: **by width** (for direct format comparison). Optionally provide a toggle to "Group by format."

**Mobile cards** — stacked cards with the same fields, each with a download action.

**Savings display:**
- Reduction: green indicator + "42% smaller"
- No change: neutral + "About the same size"
- Increase: amber indicator + "18% larger"
- Color is supplemented by text — never the only indicator.

**5. Implementation code section**

Heading: "Use these images on your website"

**Shared editable fields** above the code tabs:
- Asset path input (default `/images/`)
- Alt text input (or "This image is decorative" checkbox for `alt=""`)
- `sizes` expression input

Changes to these fields update all code tabs by calling `POST /api/v1/jobs/{jobId}/code` with the new values. Debounce requests and cancel or ignore stale responses. The API re-renders all code snippets from the canonical generator.

Reminder text: "Confirm paths, alt text, and sizes against your project before using this code."

**Code tabs** using proper tablist/tab/tabpanel semantics:

| Tab | Contents |
|---|---|
| HTML | `<picture>` example (when multi-format) + responsive `<img>` + preload (hero/LCP only) |
| React | Reusable component with `<picture>` or `<img>` |
| Next.js | `next/image` component with framework explanation |
| Tailwind | HTML variant + React variant with utility classes |

Each tab panel contains:
- Short description of when to use the snippet
- Read-only code block (syntax-highlighted, horizontally scrollable)
- **"Copy code"** button
- Relevant framework caveat (e.g., Next.js runtime optimization note)

The Next.js snippet must use the pinned-version behavior: `fetchPriority="high"` for Hero/LCP by default, `preload` only when explicitly selected, no invalid `preload`/`loading`/`fetchPriority` combination, and no deprecated `priority` prop for Next.js 16+.

**Copy behavior:**
- Success: button briefly shows "Copied", screen reader announces "Code copied", focus stays on the button.
- Failure: inline error message, allow manual text selection.

**6. Expiration notice**
- Near downloads and at the bottom:
- "These files expire on {localized date and time}. Uploaded and generated files are automatically deleted."

**7. "Optimize another image"** secondary action
- Opens the landing page.
- Does NOT invalidate the current completed job (it remains accessible until expiration).
- Clears job-specific progression from localStorage.
- Retains general preferences for revalidation with the next source.

### Download behavior

**Individual asset download:**
- Call `POST /api/v1/jobs/{jobId}/downloads` with `kind: "asset"` and the `asset_id`.
- Use the returned signed URL to trigger the download.
- Show a local pending state on that row only. Don't block other downloads.
- If the signed URL has expired, the API issues a new one (while the job is valid).

**ZIP download ("Download all"):**
- Call downloads endpoint with `kind: "package"`.
- Supporting text: "Includes generated images, code examples, and a README."
- Local pending/failure state on the button.

### Tab keyboard interaction

- Arrow keys move between tabs.
- Tab key moves into the panel.
- Only available examples are enabled (e.g., if only one format, no `<picture>` tab content).

### Responsive

- Asset table reflows to cards on mobile.
- Code tabs may scroll horizontally within the tablist.
- Code blocks scroll independently (don't force the page to scroll horizontally).
- All content usable at 320px and 200% zoom.

### Accessibility

- Tab components use proper `tablist`, `tab`, `tabpanel` roles.
- Copy confirmation announced without moving focus.
- Savings display uses text labels, not just color.
- Asset data remains understandable on small screens.
- Expiration shown as text (not just a countdown).

## Reference Documentation

- `docs/screen-level-ux-specification.md` §9 (SCR-04: Results — all subsections)
- `docs/user-flows.md` §11 (results flows: UF-24–UF-27), §12 (code flows: UF-28–UF-33)
- `docs/conversion-and-recommendation-rules.md` §12 (savings calculations), §13 (fallback selection), §14 (responsive code rules)

## Acceptance Criteria

1. The page displays all generated assets with correct filenames, dimensions, sizes, and savings percentages.
2. The "smallest at this width" badge appears on the correct assets.
3. Warnings (transparency flattened, upscaled, larger than source) are visible and persistent.
4. Code tabs show correct HTML, React, Next.js, and Tailwind snippets.
5. Changing the asset path or alt text updates all code tabs.
6. "Copy code" copies to clipboard with accessible confirmation.
7. Individual file download works via signed URL.
8. "Download all" downloads the ZIP package.
9. Expiration date/time is shown in the user's locale.
10. "Optimize another image" returns to upload without invalidating results.
11. Asset table reflows to cards on mobile.
12. Tabs are keyboard navigable with proper ARIA roles.
