# Screen-Level UX Specification

## Web Image Optimizer

**Status:** Draft  
**Version:** 0.1  
**Last updated:** June 25, 2026  
**Related documents:**

- [Product Requirements Document](./product-requirements.md)
- [MVP Scope and Future Feature List](./mvp-scope-and-future-features.md)
- [User Flows](./user-flows.md)
- [Functional and Non-Functional Requirements](./functional-and-non-functional-requirements.md)
- [User Stories and Acceptance Criteria](./user-stories-and-acceptance-criteria.md)
- [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md)
- [Technical System Specification](./technical-system-specification.md)
- [Test Plan and Test-Image Matrix](./test-plan-and-test-image-matrix.md)

## 1. Purpose

This document translates the product requirements, user flows, and conversion rules into an implementation-ready interface specification.

It defines:

- Screen hierarchy and navigation
- Content and controls on each screen
- Progressive configuration behavior
- Loading, empty, success, warning, error, and expired states
- Form validation and confirmations
- Responsive behavior
- Keyboard and screen-reader behavior
- UX acceptance criteria

It does not define visual branding, production API schemas, infrastructure, storage implementation, or encoder internals.

## 2. UX objectives

| ID | Objective |
| --- | --- |
| UX-001 | A first-time user can complete a conversion without external instructions. |
| UX-002 | Recommended settings reduce decision effort without removing user control. |
| UX-003 | Harmful choices such as upscaling and transparency flattening are never silent. |
| UX-004 | The interface remains factual about processing, savings, privacy, and compatibility. |
| UX-005 | Generated code stays visibly connected to the assets and settings that produced it. |
| UX-006 | The complete workflow is usable with keyboard, screen reader, mobile browser, and 200% zoom. |
| UX-007 | Dense technical details are available without overwhelming users who accept defaults. |

## 3. Information architecture

### 3.1 Primary screens

| Screen ID | Screen | Purpose | Primary action |
| --- | --- | --- | --- |
| SCR-01 | Landing and upload | Explain the service, establish trust, and accept one source image | Choose image |
| SCR-02 | Configure | Review analysis and configure outputs | Convert image |
| SCR-03 | Processing | Show factual job progress | Wait or cancel |
| SCR-04 | Results | Review, download, and implement generated assets | Download all |
| SCR-05 | Error or unavailable | Explain failure, expiration, or lost access | Retry or upload another |

Upload progress and source analysis are states of SCR-01 rather than separate routes.

### 3.2 Suggested route model

The exact framework routing is an implementation decision, but the interface should support stable locations equivalent to:

```text
/                         Landing and upload
/jobs/{capability}/configure
/jobs/{capability}/processing
/jobs/{capability}/results
/jobs/{capability}/error
```

The visible URL must not expose sequential identifiers, internal storage keys, or secrets suitable for general local autosave.

### 3.3 Navigation model

- The product name links to the landing screen.
- Configure, Processing, and Results use a compact progress indicator:
  1. Upload
  2. Configure
  3. Process
  4. Download
- Completed steps may be visually marked, but color is not the only indicator.
- The indicator is informational, not a free-navigation stepper.
- Users may return from Configure to upload a different image after confirming that the current setup will be abandoned.
- Once processing starts, prior configuration is read-only for that job.
- Results remain available until expiration even after the user starts another job.

## 4. Global application shell

### 4.1 Header

The header contains:

- Product name: **Web Image Optimizer**
- Short descriptor on larger screens: **Website-ready responsive image packs**
- A link to privacy and retention information
- No account, sign-in, project, or billing controls in the MVP

The header must remain compact and must not compete with the current task.

### 4.2 Main content

- One primary page heading per screen
- Maximum readable content width for forms and explanatory copy
- Wider contained regions only for asset tables, code blocks, and image previews
- The primary action appears after the content it submits
- Sticky actions may be used on small screens only when they do not hide fields, errors, or browser controls

### 4.3 Footer

The footer may contain:

- Supported input and output formats
- Privacy and retention link
- Accessibility link or statement
- Product/version information

Critical privacy, limits, and format support must not exist only in the footer.

### 4.4 Global status patterns

| Pattern | Use |
| --- | --- |
| Inline field message | Affects one control |
| Section message | Affects one configuration group |
| Page alert | Affects the entire screen or job |
| Confirmation dialog | Requires explicit confirmation before a material action |
| Toast or transient status | Confirms a completed non-destructive action such as copying code |
| Live region | Announces restrained upload and job-state changes |

Toasts must never be the only place an error or required action is communicated.

## 5. Shared interaction rules

### 5.1 Buttons

- Each screen has one visually dominant primary action.
- Destructive actions use explicit labels such as **Cancel processing**, not **Confirm**.
- Disabled buttons must not be the sole explanation of what is missing.
- When submission is blocked, activating the primary action should reveal an error summary and focus it rather than silently doing nothing.
- Buttons show an in-progress state and prevent duplicate submission while their request is pending.

### 5.2 Links

- Links navigate or reveal reference information.
- Buttons perform actions.
- Download actions may be links when a signed resource URL is available, but their accessible name must identify the file.

### 5.3 Form fields

Every field includes:

- Persistent visible label
- Optional supporting text
- Required state where applicable
- Programmatically associated errors and warnings
- A stable value after validation

Placeholder text must not replace a label.

### 5.4 Recommendations and warnings

Recommendation messages use the severities from the rule specification:

- Information
- Recommended
- Warning
- Confirmation required
- Blocking error

Each message includes an icon or text label in addition to color.

Recommended defaults display:

- **Recommended** label
- Short reason
- Ability to override

The interface must not use fake confidence scores or claims such as “best quality guaranteed.”

### 5.5 Dialogs

Dialogs are limited to decisions that should interrupt progression:

- Abandon current upload or configuration
- Confirm upscaling
- Confirm cancellation after processing starts

JPEG transparency flattening should normally be handled inline because the background color is part of the form.

Dialogs must:

- Move focus to the dialog heading or first meaningful control
- Trap focus while open
- Close with Escape when safe
- Restore focus to the invoking control
- Use explicit action labels

### 5.6 Autosave status

Configuration autosave is unobtrusive and may display:

- **Saving…**
- **Saved on this device**
- **Could not save locally — your current session still works**

It must not imply cloud storage or an account.

Autosave failures are non-blocking. Source image data, generated assets, EXIF values, signed URLs, and job credentials are never included.

## 6. SCR-01: Landing and upload

### 6.1 Purpose

Explain the product in one scan, establish trust, and let the user submit one supported raster image.

### 6.2 Entry states

- First visit
- Return from **Optimize another image**
- Return after a cancelled upload
- Return after an unrecoverable or expired job
- Browser storage unavailable

### 6.3 Content order

1. Hero/value statement
2. Upload control
3. Privacy and retention statement
4. Supported input and active limits
5. Short description of outputs
6. Processed-image trust counter
7. Concise “How it works” explanation

The upload action must remain visible without requiring users to read all supporting content.

### 6.4 Hero content

Recommended content structure:

**Heading**

> Turn one large image into a website-ready responsive image pack

**Supporting text**

> Generate optimized AVIF, WebP, JPEG, and PNG files, responsive sizes, implementation code, and a downloadable package.

The page must not imply support for SVG, animation, video, batch processing, or permanent hosting.

### 6.5 Upload control

The upload region includes:

- Drop target
- **Choose image** button backed by a native file input
- Supported input text: **JPEG, PNG, or WebP**
- One-image-per-job text
- Active file-size, dimension, and pixel-count limits
- Optional short note that SVG is not processed

Suggested primary text:

> Drop one image here, or choose a file

The entire decorative drop region must not become an ambiguous oversized button. The file input or explicit button remains keyboard accessible.

### 6.6 Privacy message

The following exact statement appears directly below or inside the upload region:

> Uploaded and generated files are private, temporary, and automatically deleted.

Adjacent supporting text states:

> Completed files are retained for 24 hours by default.

A **How deletion works** disclosure or link opens detailed retention information without navigating users away unexpectedly.

### 6.7 Processed-image counter

When available:

> {formatted count} images processed

Rules:

- Show zero truthfully.
- Do not animate from zero to imply growth.
- Do not label the value “live” unless it meets that definition.
- If unavailable, omit the number or show neutral text such as **Usage count temporarily unavailable**.
- Counter failure must not affect upload controls.

### 6.8 Initial state

- No filename or preview is shown.
- **Choose image** is enabled.
- Drop target has neutral styling.
- No validation message is announced.

### 6.9 Drag-over state

- Visually emphasize the target using border, background, and text—not color alone.
- Update text to **Drop the image to upload**.
- Do not obscure supported-format and limit guidance.
- Returning the pointer outside restores the initial state.

### 6.10 Local validation state

Client-side checks may reject:

- Multiple selected files
- A file exceeding the known byte limit
- Clearly unsupported browser-reported types

The error appears adjacent to the upload region and includes a corrective action.

Client checks are preliminary. Copy must not imply the image is accepted until server validation succeeds.

### 6.11 Uploading state

Replace or disable the initial drop interaction and show:

- Safe display filename
- File size
- Determinate upload progress when measurable
- Text equivalent such as **Uploading 42%**
- **Cancel upload** action

Do not show conversion recommendations during upload.

If progress is not measurable, use an indeterminate indicator labeled **Uploading image** without fabricated percentages.

### 6.12 Analyzing state

After upload:

- Show **Checking image**
- Explain that format, dimensions, transparency, and animation are being verified
- Retain filename and file size
- Remove or disable upload cancellation if the server no longer supports it
- Do not display a success state until analysis is complete

The transition from Uploading to Analyzing is announced once.

### 6.13 Upload cancelled

- Return to the initial upload control
- Show non-persistent status: **Upload cancelled**
- Do not retain a preview or imply the file remains stored
- Place focus on the upload heading or **Choose image**

### 6.14 Upload and analysis errors

| Condition | Required message content | Primary recovery |
| --- | --- | --- |
| Multiple files | Only one image can be processed per job | Choose one image |
| Unsupported type | Supported inputs are JPEG, PNG, and WebP | Choose another image |
| SVG | SVG processing is outside the MVP | Choose JPEG, PNG, or WebP |
| Animated input | Animation is unsupported; MP4 or WebM is usually better for websites | Choose a static image |
| File too large | Detected size and active limit | Choose a smaller image |
| Dimensions exceeded | Detected dimensions and limit | Resize and upload again |
| Pixel count exceeded | Detected megapixels and limit | Resize and upload again |
| Corrupt or suspicious file | The image could not be safely read | Choose another image |
| Upload interrupted | Upload did not finish; retry may help | Retry upload |
| Analysis service unavailable | Image checking is temporarily unavailable | Retry |

Errors must not expose stack traces, MIME parser details, storage paths, or internal identifiers.

### 6.15 Successful exit

When analysis succeeds:

- Navigate to SCR-02.
- Move focus to the Configure page heading.
- Announce **Image analyzed. Configure your output.**

## 7. SCR-02: Configure

### 7.1 Purpose

Let users understand the source, accept recommended defaults, make valid overrides, and review the final output plan before conversion.

### 7.2 Desktop layout

At wider viewports:

- Left/main column: progressive configuration sections
- Right/supporting column: sticky source preview and live output summary
- The summary stops being sticky before overlapping the footer

Suggested proportion:

```text
Configuration: 2/3
Preview and summary: 1/3
```

### 7.3 Mobile layout

At narrow viewports:

- Source preview and summary appear before configuration
- Sections stack vertically
- Only the active section is expanded by default
- Completed sections collapse to a concise summary
- The primary action appears after the final review
- No horizontal scrolling is required for core controls

### 7.4 Page header

Contains:

- Heading: **Configure your image pack**
- Safe display filename
- Short text: **Recommended settings are selected. Review or adjust them before conversion.**
- Autosave status
- **Reset to recommendations** action

Resetting settings requires confirmation only when the user has made meaningful changes. It resets configuration, not the uploaded source.

### 7.5 Source summary panel

The panel includes:

- Oriented preview
- Safe display filename
- Actual decoded format
- File size
- Canonical width and height
- Aspect ratio
- Transparency status
- Classification only when reliable:
  - Likely photograph
  - Likely graphic
  - Classification uncertain
- Relevant source warnings
- **Choose a different image** action

Preview requirements:

- Preserve aspect ratio
- Use containment rather than cropping
- Use a checkerboard or equivalent pattern only when it helps communicate transparency
- Checkerboard must not reduce image readability
- Preview URL must use authorized temporary access

### 7.6 Progressive section model

Sections appear in this order:

1. Output formats
2. Responsive sizes
3. Quality and optimization
4. Image role and loading
5. Code preferences
6. Review and convert

Each section has:

- Number and heading
- One-sentence purpose
- State: Not started, Current, Complete, Warning, or Error
- Expand/collapse control after it becomes available
- Concise completed-value summary

Progression rules:

- Section 1 is available when source analysis exists.
- Completing a valid section reveals or enables the next section.
- Completed sections remain editable.
- Editing an earlier section revalidates dependent later sections.
- Later sections with invalidated values change to Warning or Error and reopen when user action is required.
- Keyboard focus does not move automatically merely because a section becomes available.
- A **Continue** action may move focus to the next section heading when explicitly activated.

### 7.7 Section 1: Output formats

Use four selectable format cards:

- AVIF
- WebP
- JPEG
- PNG

Each card includes:

- Checkbox or equivalent multi-select control
- Format name
- **Recommended** marker when applicable
- One-sentence use case
- One-sentence tradeoff
- Transparency support status
- Current selection state

Selection must be exposed through native or correctly implemented checkbox semantics.

Section summary example:

> AVIF, WebP, and JPEG selected

#### Format interactions

- At least one format is required.
- Deselection updates variant count and code availability immediately.
- Selecting PNG for a likely photograph shows a non-blocking warning.
- Selecting JPEG for a likely graphic shows a non-blocking artifact warning.
- Selecting only a modern format shows compatibility guidance.

#### Transparent source with JPEG

When JPEG is selected:

- Reveal an inline warning.
- Explain that transparent pixels require an opaque background.
- Show a labeled color input and validated text value.
- Suggest white without applying it as consent.
- Require an explicit **Use this background for JPEG** checkbox or equivalent confirmation.
- Mark the section incomplete until a valid opaque color and confirmation exist.

Removing JPEG removes the blocking requirement but may retain the unsaved color value for the current session.

### 7.8 Section 2: Responsive sizes

Show:

- Preset width controls for 400, 800, 1200, and 1600 where relevant
- Recommended source-width candidate
- Custom-width entry
- Selected-width list
- Calculated heights
- Variant count

Each selected width displays:

```text
{width} × {calculated height}
```

The interface must make clear that width drives resizing and height is calculated automatically.

#### Custom width entry

- Label: **Add a custom width**
- Numeric input using whole pixels
- **Add width** action
- Field-level validation
- Duplicate values are normalized without creating duplicate chips or rows
- Accepted widths are sorted ascending

#### Upscaling

When a width exceeds the source:

1. Do not add it immediately.
2. Open a confirmation dialog.
3. State source and requested dimensions.
4. Explain that larger dimensions do not create real detail.
5. Actions:
   - **Add upscaled width**
   - **Keep original maximum**

Confirmed upscaled widths display a persistent **Upscaled** warning marker.

#### Width states

- Zero widths: blocking error
- One width: valid with information that `srcset` may offer limited benefit
- Closely spaced widths: optional non-blocking efficiency warning
- Width beyond service limits: blocking field error

Section summary example:

> 400, 800, and 1200 px · 9 generated assets

### 7.9 Section 3: Quality and optimization

Primary controls:

- Preset choice:
  - Smaller file
  - Balanced
  - Higher quality
- Selected preset defaults to Balanced

Advanced controls are collapsed initially and include one numeric field for each selected lossy format:

- AVIF
- WebP
- JPEG

PNG displays:

> Optimized lossless compression

Supporting content:

- Quality scales are not equivalent across formats.
- Higher settings usually increase file size.
- Actual savings are shown after processing.

Metadata treatment is displayed as a fixed MVP behavior:

> Unnecessary metadata, including EXIF metadata, will be removed. Orientation is applied first.

It is informational, not a user-selectable checkbox in the MVP.

Section summary example:

> Balanced quality · Metadata removed

### 7.10 Section 4: Image role and loading

Use a single-select radio group:

- Hero or likely LCP
- Above the fold
- Below the fold
- Logo or icon

Each option includes:

- Plain-language placement description
- Generated loading behavior
- Relevant performance guidance

The application should not guess the role from image content.

#### Role preview

After selection, show a compact generated-behavior preview:

| Role | Preview |
| --- | --- |
| Hero/LCP | Loads immediately · High fetch priority · Optional preload |
| Above the fold | Loads immediately · Normal priority |
| Below the fold | Lazy loading · Async decoding |
| Logo/icon | Eager by default · Preserve transparency · Prefer original SVG when available |

Preload is an optional code preference visible only for Hero/LCP and is off by default unless later evidence supports another default.

Section summary example:

> Below the fold · Lazy loading enabled

### 7.11 Section 5: Code preferences

Controls:

- `sizes` expression
- Asset path prefix
- Alt text
- Decorative-image checkbox

#### `sizes`

- Prepopulated from the recommendation rules
- Labeled as a starting point
- Supporting text explains that it must match the rendered layout
- Basic syntax errors appear inline
- A warning, rather than a false success claim, is used when syntax appears acceptable

#### Asset path

Default:

```text
/images/
```

Changing it updates compatible code previews and generated package examples.

#### Alt text

- Empty by default
- Do not infer content
- Supporting text asks for a concise description when the image conveys information
- **This image is decorative** explicitly sets `alt=""`
- If decorative is unchecked and alt text is empty, show a warning before conversion but do not block asset generation

The warning must explain that accessibility depends on the final use context.

Section summary example:

> `/images/` path · Custom sizes · Alt text needs review

### 7.12 Section 6: Review and convert

Show a concise configuration summary:

- Source filename and dimensions
- Selected formats
- Selected widths
- Total generated asset count
- Quality preset and overrides
- Transparency flattening and background, if applicable
- Upscaled widths, if applicable
- Image role
- `sizes`
- Code examples that will be included
- Metadata-removal statement
- 24-hour retention statement

Warnings are grouped by severity. Required confirmations remain visible.

Primary action:

> Convert image

Secondary actions:

- Edit a section
- Reset to recommendations
- Choose a different image

### 7.13 Submission validation

When **Convert image** is activated:

- Validate every section.
- If invalid, show an error summary before the sections.
- Link each summary item to its section or field.
- Focus the error summary.
- Expand sections containing blocking errors.
- Preserve user-entered values.

During submission:

- Change the button label to **Starting conversion…**
- Disable duplicate submission
- Do not navigate until the server accepts the validated job

If server validation differs from the client:

- Return to the affected section
- Display the server-safe message
- Recalculate dependent values
- Do not queue a partial job

### 7.14 Autosave and restoration

Save only permitted non-sensitive configuration.

On refresh:

- Restore compatible values
- Revalidate them against the current source
- Show **Settings restored from this device**
- Identify corrections such as removed invalid widths
- Require new upscaling and JPEG-flattening confirmations when appropriate

If the analyzed source can no longer be accessed, configuration alone must not imply the job can continue. Direct the user to upload again.

## 8. SCR-03: Processing

### 8.1 Purpose

Confirm that processing continues independently and communicate current factual job state without demanding user attention.

### 8.2 Page content

- Heading: **Creating your image pack**
- Source thumbnail and safe filename
- Current job stage
- Stage description
- Stage progress indicator
- Summary of requested formats, widths, and asset count
- Cancellation action when available
- Statement that the page may be closed

Recommended reassurance:

> Processing continues on the server if you close or refresh this page.

### 8.3 Stage model

Display these user-facing stages:

1. Waiting for a worker
2. Generating image variants
3. Packaging files
4. Complete

The API may expose more detailed internal states, but the UI must not reveal infrastructure internals.

### 8.4 Progress behavior

- Use a determinate percentage only when backed by meaningful work units.
- Otherwise use stage completion and an indeterminate current-stage indicator.
- Never advance a timer-based fake percentage.
- Do not show an estimated completion time until production evidence supports a reliable estimate.
- Avoid celebratory animation or motion that distracts from status.

### 8.5 Polling state

Temporary status-request failures:

- Keep the last confirmed state visible
- Show **Reconnecting…**
- Retry with bounded backoff
- Do not announce every retry

If access cannot be restored:

- Navigate to SCR-05 lost-access state
- Do not reveal whether another user's job exists

### 8.6 Cancellation

#### Queued

- **Cancel conversion** is available.
- Confirmation may be lightweight because little work has started.

#### Processing

- Confirmation dialog states that generated partial files will be deleted.
- Actions:
  - **Cancel processing**
  - **Keep processing**

#### Packaging

- Cancellation is disabled.
- Explain: **Your files are being packaged and will be ready shortly.**

After a cancellation request:

- Show **Cancelling…**
- Wait for backend confirmation
- Do not report success early
- On confirmation, show SCR-05 cancelled state

### 8.7 Automatic retries

If the system retries a safe transient failure:

- Display **Retrying a temporary processing issue**
- Preserve the logical job and requested settings
- Do not ask the user to resubmit
- Do not expose raw retry counts unless useful for support

After retry exhaustion, move to SCR-05 retryable or terminal failure as classified by the backend.

### 8.8 Completion

When Completed:

- Announce **Your image pack is ready**
- Navigate to SCR-04
- Focus the Results heading

## 9. SCR-04: Results

### 9.1 Purpose

Help users evaluate actual output, download assets, and implement them correctly.

### 9.2 Page hierarchy

1. Completion summary and Download all action
2. Source-versus-output overview
3. Warnings and compromises
4. Generated assets
5. Implementation code
6. Expiration and privacy reminder
7. Optimize another image

### 9.3 Completion header

Contains:

- Heading: **Your image pack is ready**
- Concise actual result, for example:

  > 9 assets generated in 3 formats

- **Download all** primary action
- Exact expiration date and time in the user's locale
- Privacy reminder

Do not claim success until manifest and ZIP validation are complete.

### 9.4 Overview metrics

Display:

- Original source size
- Total generated image size
- ZIP package size
- Number of assets
- Selected formats
- Responsive widths

If a single aggregate “saved” metric would compare unlike sets of files, do not present it as a direct reduction. Prefer:

- Per-asset comparisons against the source
- Smallest format at each width
- Clearly labeled package totals

### 9.5 Warnings and compromises

Persistent result messages include:

- Transparency flattened to a chosen color
- One or more outputs upscaled
- One or more outputs larger than the source
- Single-width package with limited responsive benefit

Warnings must remain visible after downloads and code-tab changes.

### 9.6 Generated-assets view

#### Desktop

Use a table with:

- Filename
- Format
- Dimensions
- File size
- Change from source
- Status marker such as **Smallest at this width**
- Download action

Recommended grouping:

- Group by width for direct format comparison, or
- Provide an accessible toggle between **Group by width** and **Group by format**

The default should be **Group by width** because it supports comparing formats for the same dimensions.

#### Mobile and high zoom

Use stacked asset cards or a table that reflows without losing header associations.

Each card includes all desktop fields and a file-specific download action.

#### Savings display

- Reduction: **42% smaller**
- No material change: **About the same size**
- Increase: **18% larger**

Color may reinforce the state but cannot be the only signal.

### 9.7 Asset download

Each action is named:

> Download {filename}

While obtaining access:

- Show local pending state on that row only
- Do not block other downloads

If a signed URL expires:

- Request a new URL automatically while the job remains valid
- Retry the download once
- Show a clear error if renewal fails

### 9.8 ZIP download

The primary **Download all** action includes optional supporting text:

> Includes generated images, code examples, and a README

Pending, failure, and retry states remain local to the action.

### 9.9 Implementation-code section

Heading:

> Use these images on your website

Before code tabs, show shared editable fields:

- Asset path
- Alt text or decorative state
- `sizes`

Changes update compatible tabs without regenerating image assets.

Show a reminder:

> Confirm paths, alt text, and `sizes` against your project before using this code.

### 9.10 Code tabs

Primary tabs:

- HTML
- React
- Next.js
- Tailwind

HTML contains sub-options where available:

- `<picture>`
- Responsive `<img>`
- Preload for Hero/LCP, when applicable

Tailwind may contain:

- HTML
- React

Tab behavior:

- Uses proper tablist, tab, and tabpanel semantics
- Arrow keys move between tabs
- Tab activates according to the chosen accessible interaction pattern
- Focus remains on the tab after activation
- Only available examples are enabled

### 9.11 Code panel

Each panel contains:

- Short description of when to use the snippet
- Read-only code block
- **Copy code** action
- Relevant framework caveat
- Accessible copied confirmation

Code blocks:

- Allow horizontal scrolling inside the code region only
- Do not force the entire page to scroll horizontally
- Preserve whitespace
- Use sufficient contrast
- Remain selectable

### 9.12 HTML guidance

- Show `<picture>` only when multiple formats exist.
- Always show responsive `<img>`.
- Explain fallback selection.
- Show role-based loading behavior.
- If only one width exists, explain why `srcset` is omitted.

### 9.13 React guidance

- Use valid JSX names such as `srcSet`, `className`, and `fetchPriority`.
- Use `<picture>` when multiple formats exist.
- State that paths assume files are placed under the selected asset path.

### 9.14 Next.js guidance

Show:

- The generated dimensions
- Selected `sizes`
- Role-appropriate priority behavior
- Explanation that `next/image` performs runtime optimization
- Explanation that generated static AVIF and WebP files are not automatically consumed as a `<picture>` source set

Do not imply a framework capability that the selected Next.js version does not support.

### 9.15 Tailwind guidance

- Use conservative classes such as `h-auto max-w-full`.
- Do not add `object-cover`, forced aspect ratios, or design-specific spacing.
- Explain that layout classes should be adapted to the project.

### 9.16 Copy behavior

On success:

- Button may temporarily display **Copied**
- Announce **Code copied**
- Do not move focus

On failure:

- Show a persistent inline message
- Allow manual code selection
- Do not claim clipboard success

### 9.17 Expiration notice

Near downloads and at the end of the page:

> These files expire on {localized date and time}. Uploaded and generated files are automatically deleted.

The exact time is more important than a continuously updating countdown. A countdown may supplement but must not replace it.

### 9.18 Optimize another image

Secondary action:

> Optimize another image

Behavior:

- Opens SCR-01
- Does not invalidate the current completed job
- Clears job-specific local progression
- Retains permitted general preferences for revalidation

## 10. SCR-05: Error or unavailable

### 10.1 Purpose

Provide a safe, specific recovery path when the normal workflow cannot continue.

### 10.2 Shared structure

- Status icon and text label
- Plain-language heading
- Brief explanation
- What the user can do next
- Primary recovery action
- Optional secondary action
- No raw technical details

### 10.3 Retryable processing failure

Heading:

> We could not finish your image pack

Content:

- Explain that a temporary service issue may have interrupted processing.
- State that no incomplete package is being presented.

Actions:

- **Retry conversion**
- **Upload another image**

Retry must reuse validated settings and idempotency protections.

### 10.4 Terminal processing failure

Heading:

> This image could not be processed

Content varies by safe error category:

- Encoder unavailable
- Processing limit reached
- Source became unreadable
- Unsupported internal image condition
- Packaging failed

Actions:

- **Upload another image**
- **Try again** only when the backend classifies retry as safe

### 10.5 Cancelled state

Heading:

> Conversion cancelled

Content:

> Partial generated files are being deleted.

Actions:

- **Upload another image**
- **Return to settings** only if the original analyzed job remains valid and the architecture supports a new conversion from it

The MVP should prefer **Upload another image** unless reuse is explicitly supported by the technical specification.

### 10.6 Expired state

Heading:

> These files have expired

Content:

- The source, generated files, and ZIP were temporary.
- They were deleted after the retention period.
- They cannot be restored.

Primary action:

> Upload the image again

Do not show old filenames, previews, or asset details after expiration unless the technical privacy model explicitly permits non-sensitive remnants.

### 10.7 Lost or invalid access

Heading:

> This temporary job is unavailable

Content:

> The session may have expired or this browser no longer has access.

Primary action:

> Start a new conversion

The response must not reveal whether a guessed or unauthorized job exists.

### 10.8 Service unavailable

Heading:

> Image optimization is temporarily unavailable

Actions:

- **Try again**
- Return to landing

If upload would also fail, disable it with a clear explanation rather than allowing repeated destructive attempts.

## 11. Navigation and browser behavior

### 11.1 Refresh

| State | Expected behavior |
| --- | --- |
| Initial upload | Reload initial screen |
| Active upload | Warn when practical; interrupted partial upload is deleted |
| Analyze | Restore status if temporary access remains valid; otherwise show safe recovery |
| Configure | Restore source access and compatible local settings; revalidate |
| Processing | Restore Processing and resume polling |
| Results | Reload completed manifest while unexpired |
| Expired | Show Expired state |

### 11.2 Browser back

- From Configure to Landing: warn before abandoning the current source.
- From Processing to Configure: show read-only submitted settings or keep the user on Processing; never allow mutation of the active job.
- From Results to Processing: redirect back to Results for a completed job.
- From Results to Configure: submitted settings may be shown read-only; edits require a new job.

### 11.3 Unsaved-change warning

Because settings autosave locally, avoid routine browser unload warnings.

Use a warning only when:

- An upload is active
- A destructive navigation would abandon an analyzed source that cannot be restored
- A confirmation or unsaved in-memory value cannot be preserved

### 11.4 Multiple tabs

The MVP does not need collaborative synchronization.

If the same job is open in multiple tabs:

- Server job state remains authoritative.
- Completed or cancelled state updates on the next poll.
- Configuration autosave must avoid corrupting its versioned record.
- The UI may show a neutral notice if another tab changed locally saved preferences.

## 12. Responsive behavior

### 12.1 Breakpoint principles

Implementation breakpoints may follow the frontend design system, but behavior must be content-driven.

The interface must work from 320 CSS pixels through desktop widths.

### 12.2 Small screens

- Single-column layout
- Full-width form controls
- Format cards stack
- Asset table becomes cards or an accessible reflow
- Code tabs may horizontally scroll within the tablist
- Code blocks scroll independently
- No primary workflow depends on hover
- Sticky bottom action, if used, respects safe-area insets and does not cover messages

### 12.3 Medium screens

- One-column Configure remains acceptable
- Format cards may use a two-column grid
- Results cards may use two columns when content remains readable

### 12.4 Large screens

- Configure uses main and supporting columns
- Results table may use full width
- Code controls and code preview may use a split layout
- Line length remains constrained for explanatory text

### 12.5 Preview behavior

- Never crop the source preview
- Cap height relative to viewport
- Allow users to open a larger preview only if access remains private and keyboard operable
- Avoid transmitting the source to third-party image services

## 13. Accessibility specification

### 13.1 Standard

Target WCAG 2.2 AA.

### 13.2 Page structure

- One `h1` per screen
- Logical heading hierarchy
- Landmark regions for header, main content, and footer
- Skip link to main content
- Page title updates for each screen and terminal state

### 13.3 Focus management

- On route changes, focus the page heading.
- On blocked form submission, focus the error summary.
- Error-summary links focus the affected field or section heading.
- Dialog focus returns to its trigger.
- Copy and download actions retain focus after completion.
- Newly revealed progressive sections do not steal focus unless the user chose **Continue**.

### 13.4 Live announcements

Use restrained polite announcements for:

- Upload started
- Upload percentage at meaningful intervals, not every event
- Upload completed
- Analysis completed
- Processing stage changed
- Retry started
- Conversion completed
- Copy succeeded

Use assertive announcements only for blocking errors requiring immediate attention.

### 13.5 Keyboard

- Every action is keyboard operable.
- Drop upload always has a file-picker equivalent.
- Selectable cards use native checkbox or radio behavior.
- Tabs implement documented keyboard interaction.
- Dialogs support Escape where safe.
- No keyboard trap exists outside an active modal dialog.

### 13.6 Visual requirements

- Text and controls meet AA contrast.
- Focus indicators are clearly visible.
- Color is not the sole indicator.
- Text can resize to 200% without loss of functionality.
- Motion respects `prefers-reduced-motion`.
- Progress remains understandable without animation.

### 13.7 Images and code

- Source previews use appropriate alternative text such as **Preview of uploaded image** plus safe filename when useful.
- Decorative UI icons are hidden from assistive technology.
- Code regions have labels identifying the language and example type.
- Syntax highlighting is supplemental; plain text remains readable.

## 14. Content and terminology

### 14.1 Preferred terms

Use:

- Source image
- Generated asset
- Image pack
- Responsive width
- Output format
- Transparency
- File expires
- Uploaded and generated files

Avoid unexplained terms such as:

- Codec
- Chroma subsampling
- Quantizer
- Raster pipeline
- Object key
- Capability token

Technical terms may appear in advanced guidance only when defined.

### 14.2 Action labels

Use specific verbs:

- Choose image
- Cancel upload
- Add width
- Convert image
- Cancel processing
- Download all
- Download {filename}
- Copy code
- Optimize another image

Avoid vague labels:

- Submit
- Continue, when the destination is unclear
- Done
- Yes
- OK

### 14.3 Factual claims

The UI must not claim:

- Guaranteed file-size savings
- Guaranteed visual quality
- Universal browser compatibility
- Instant deletion when retention is 24 hours
- Permanent storage
- AI understanding of image content
- Real progress when only stages are known

## 15. Analytics boundaries

UI analytics may record:

- Screen viewed
- Upload started, completed, cancelled, or validation failed
- Configuration section completed
- Conversion submitted, completed, failed, or cancelled
- Code type copied
- Individual or package download initiated
- Expired state viewed

Analytics must not include:

- Image bytes or preview
- Original filename
- EXIF or image metadata
- User-entered alt text
- User-entered asset paths or `sizes`
- Signed URLs
- Job access tokens
- Internal storage references

## 16. Screen-state matrix

| Screen | Loading | Empty | Success | Warning | Error | Disabled |
| --- | --- | --- | --- | --- | --- | --- |
| Landing/upload | Uploading or analyzing | Initial upload target | Analysis accepted | Preliminary type concern | Validation/upload failure | Upload unavailable during active request |
| Configure | Restoring or validating settings | Not applicable after analysis | All sections valid | Inefficient choice or accessibility reminder | Blocking field/section error | Later progressive sections unavailable |
| Processing | Polling/reconnecting | Not applicable | Completed transition | Automatic retry | Terminal or lost access | Cancellation during packaging |
| Results | Loading manifest or signed URL | No valid completed manifest is an error | Assets and code available | Larger outputs, upscaling, flattening | Download renewal or manifest failure | Expired downloads |
| Error/unavailable | Optional retry pending | Not applicable | Retry accepted | Cleanup pending | Retryable, terminal, expired, or unauthorized | Unsafe retry unavailable |

## 17. UX acceptance criteria

### 17.1 Landing and upload

- Privacy and retention statements appear adjacent to upload.
- Supported input formats and active limits are visible before selection.
- Drag-and-drop and file picker both work.
- Upload progress is factual.
- Every upload error identifies a recovery action.
- Counter failure does not block upload.

### 17.2 Configure

- Recommended settings are preselected and explained.
- Progressive sections are keyboard and screen-reader accessible.
- Every completed section can be edited before submission.
- At least one format and width are required.
- Variant count updates after format or width changes.
- JPEG transparency flattening and upscaling require explicit confirmation.
- Autosave restoration is disclosed and revalidated.
- Metadata removal is explained as fixed MVP behavior.
- The final review matches submitted configuration.

### 17.3 Processing

- Status uses backend-confirmed stages.
- Refresh resumes polling without duplicate submission.
- Cancellation is available only when safe.
- Packaging does not offer misleading cancellation.
- Temporary polling failures show reconnecting state.
- Completion routes to Results and focuses its heading.

### 17.4 Results

- Every displayed asset matches the completed manifest.
- Larger outputs are labeled as increases.
- Asset information is usable on mobile and at 200% zoom.
- Individual and ZIP downloads have local pending and error states.
- Code tabs are keyboard accessible.
- Shared code preferences update compatible snippets.
- Copy confirmation does not move focus.
- Expiration is shown as an exact localized time.

### 17.5 Error and unavailable states

- Retryability comes from a safe backend category.
- No error exposes internal infrastructure details.
- Expired files are described as deleted and unrecoverable.
- Lost access does not confirm whether another job exists.
- Every terminal state offers a safe route to start again.

## 18. Design and implementation handoff

Before frontend implementation begins, the team should produce:

- Low-fidelity wireframes for all five screens
- Desktop and mobile Configure layouts
- Component states for format cards, progressive sections, warnings, dialogs, tables/cards, tabs, and code panels
- Content review for all required messages
- Keyboard-flow walkthrough
- Screen-reader annotation for dynamic states
- Responsive asset-table prototype

Before release, validate the specification with:

- First-time-user usability tests
- Keyboard-only completion
- Screen-reader completion
- Mobile Safari and Android Chrome completion
- 200% zoom and 320-pixel viewport checks
- Slow-network upload and polling simulations
- Expiration, lost-access, and signed-download renewal tests

## 19. Decisions recorded

This specification records these UX decisions:

- Upload and source analysis are states of the landing screen, not separate primary screens.
- Configuration uses six progressive sections.
- Desktop Configure uses a main form with a supporting preview/summary column.
- Mobile Configure uses stacked, collapsible sections.
- Format selection uses multi-select cards with checkbox semantics.
- Image role uses a radio group.
- JPEG transparency handling is inline; upscaling uses a confirmation dialog.
- Cancellation is unavailable during Packaging.
- Safe transient processing failures retry automatically before a terminal error is shown.
- Results group assets by width by default for format comparison.
- Results use shared editable code preferences above accessible code tabs.
- Exact expiration time is primary; countdowns are optional.
- Logo/icon defaults to eager loading because placement is commonly above the fold.

## 20. Remaining visual-design decisions

The following belong to visual design rather than product behavior:

- Brand name styling and logo treatment
- Color palette
- Typography family and scale
- Border radius, shadow, and elevation system
- Illustration or icon style
- Exact spacing tokens
- Desktop breakpoint values
- Table density
- Syntax-highlighting theme

These choices must preserve the hierarchy, states, accessibility, and behavior defined in this specification.
