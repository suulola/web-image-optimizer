# User Stories and Acceptance Criteria

## Web Image Optimizer

**Status:** Draft  
**Version:** 0.1  
**Last updated:** June 25, 2026  
**Related documents:**

- [Product Requirements Document](./product-requirements.md)
- [MVP Scope and Future Feature List](./mvp-scope-and-future-features.md)
- [User Flows](./user-flows.md)
- [Functional and Non-Functional Requirements](./functional-and-non-functional-requirements.md)
- [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md)
- [Screen-Level UX Specification](./screen-level-ux-specification.md)
- [Technical System Specification](./technical-system-specification.md)
- [Test Plan and Test-Image Matrix](./test-plan-and-test-image-matrix.md)

## 1. Purpose

This document defines the MVP user-story backlog and its acceptance criteria.

Each story connects user value to:

- A persona
- A priority
- Related user flows
- Related functional requirements
- Testable acceptance criteria
- Relevant edge cases

The traceability model is:

```text
User story → User flow → Functional requirement → Test
```

## 2. Story conventions

### Priority

- **P0:** Required for MVP release
- **P1:** Important MVP behavior that may be simplified if necessary
- **P2:** Post-MVP candidate

### Acceptance criteria

Acceptance criteria use Given/When/Then language where practical:

- **Given:** Starting context
- **When:** User or system action
- **Then:** Expected observable result

### Definition of ready

A story is ready for implementation when:

- Its user value is understood.
- Acceptance criteria are testable.
- Related design states are defined or discoverable.
- Required API or processing dependencies are known.
- Security, privacy, and accessibility implications are identified.
- Unresolved decisions are explicitly recorded.

### Definition of done

A story is done when:

- All acceptance criteria pass.
- Relevant automated tests pass.
- Error and empty states are implemented.
- Accessibility behavior is verified.
- Analytics events contain no sensitive image or job data.
- Documentation and requirement references remain accurate.

## 3. Personas

### PERS-01: Frontend developer

Needs optimized assets, responsive variants, and implementation code that can be used directly in a website or application.

### PERS-02: Designer or no-code builder

Needs understandable recommendations and smaller website-ready versions of exported visual assets.

### PERS-03: Content manager or small business owner

Needs a guided workflow that does not assume knowledge of image formats, responsive markup, or Core Web Vitals.

### PERS-04: Privacy-conscious user

Needs clear assurance that images are private, temporary, stripped of unnecessary metadata, and automatically deleted.

### PERS-05: Returning unauthenticated user

Needs configuration preferences restored locally without creating an account.

## 4. Epic summary

| Epic | Outcome | Stories |
| --- | --- | --- |
| EP-01 Trust and orientation | User understands the service before upload | US-001–US-003 |
| EP-02 Upload and validation | User can submit one valid raster image safely | US-004–US-009 |
| EP-03 Source analysis | User understands the uploaded source | US-010–US-011 |
| EP-04 Guided configuration | User can create a valid conversion configuration | US-012–US-020 |
| EP-05 Processing | User can submit, monitor, cancel, and recover a job | US-021–US-025 |
| EP-06 Results and downloads | User can evaluate and download generated assets | US-026–US-029 |
| EP-07 Generated implementation code | User can copy code matching generated assets | US-030–US-035 |
| EP-08 Privacy and lifecycle | User files remain private and temporary | US-036–US-039 |
| EP-09 Accessibility and compatibility | Core workflows work across users and devices | US-040–US-042 |

## 5. EP-01: Trust and orientation

### US-001: Understand the product

**Story:** As a website owner, I want to understand what the application produces so that I know whether it solves my image optimization problem.

**Persona:** PERS-02, PERS-03  
**Priority:** P0  
**Related flows:** UF-02  
**Related requirements:** FR-LND-001, FR-LND-002, FR-LND-003, FR-LND-004

#### Acceptance criteria

1. Given the user opens the landing page, when the page loads, then it explains that one raster image can be converted into optimized responsive website assets.
2. Given the user reviews supported inputs, then JPEG, PNG, and WebP are listed.
3. Given the user reviews output capabilities, then AVIF, WebP, JPEG, and PNG are listed.
4. Given the user reviews the page, then SVG is not presented as supported input or output processing.
5. Given upload limits are configured, then the active file-size, dimension, and pixel limits are shown before upload.

#### Edge cases

- Limits differ between development and production environments.
- The processed-image counter is unavailable.
- JavaScript loads slowly; essential product and privacy copy must still be visible.

### US-002: Understand file privacy and retention

**Story:** As a privacy-conscious user, I want to know how my uploaded image is stored and deleted so that I can decide whether to use the service.

**Persona:** PERS-04  
**Priority:** P0  
**Related flows:** UF-02, UF-34–UF-36  
**Related requirements:** FR-LND-005, FR-LND-006, FR-EXP-001–FR-EXP-006

#### Acceptance criteria

1. Given the user is viewing the upload control, then the following statement is visible nearby:

   > Uploaded and generated files are private, temporary, and automatically deleted.

2. Given the user requests retention details, then the default 24-hour completed-job retention period is explained.
3. Given a job expires, when the user reopens it, then the application explains that the source, generated files, and ZIP were deleted.
4. Given an expired job, then no new download access is issued.
5. Given files cannot be restored after deletion, then the application does not imply that support can recover them.

#### Edge cases

- Cleanup is temporarily delayed by a storage failure.
- A signed URL was issued before the job expired.
- The user clears browser storage before reopening a job.

### US-003: View a truthful processed-image count

**Story:** As a visitor, I want to see how many source images have been successfully processed so that I have a factual trust signal about the service.

**Persona:** PERS-01, PERS-02, PERS-03  
**Priority:** P0  
**Related flows:** UF-37–UF-39  
**Related requirements:** FR-CNT-001–FR-CNT-008, FR-LND-007, FR-LND-008

#### Acceptance criteria

1. Given successfully completed source jobs exist, when the landing page retrieves the count, then it displays the aggregate using wording such as “5,000 images processed.”
2. Given no jobs have completed, then the page displays a truthful zero or omits the social-proof treatment without inventing a value.
3. Given one source job creates multiple variants, then the counter increments by one.
4. Given a job fails, is cancelled, or is rejected, then the counter does not increment.
5. Given a job is retried or receives duplicate completion events, then the counter increments no more than once.
6. Given the counter service is unavailable, then upload and conversion remain usable.

#### Edge cases

- Concurrent job completions
- Deployment or service restart
- Cached count briefly trails the authoritative value
- Internal test jobs

## 6. EP-02: Upload and validation

### US-004: Upload an image with the file picker

**Story:** As a user, I want to select an image from my device so that I can prepare it for website use.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-03  
**Related requirements:** FR-UPL-001, FR-UPL-004, FR-UPL-007

#### Acceptance criteria

1. Given the user activates the upload control, when the file picker opens, then one supported image can be selected.
2. Given a valid file is selected, then upload begins and progress is shown when measurable.
3. Given upload completes, then server validation and analysis begin automatically.
4. Given the user selects more than one file, then the application explains that the MVP processes one image per job.

#### Edge cases

- Browser reports an incorrect MIME type.
- File extension and decoded content do not match.
- Network connection is interrupted.

### US-005: Upload an image by drag and drop

**Story:** As a desktop user, I want to drag an image into the application so that uploading is fast and convenient.

**Persona:** PERS-01, PERS-02  
**Priority:** P0  
**Related flows:** UF-04  
**Related requirements:** FR-UPL-002, FR-UPL-003

#### Acceptance criteria

1. Given a file is dragged over the upload region, then the region displays an active drop state.
2. Given one valid image is dropped, then the application follows the normal upload flow.
3. Given multiple files or a folder are dropped, then the application rejects the selection with a clear explanation.
4. Given drag and drop is unavailable, then the file picker remains available.

### US-006: Cancel an upload

**Story:** As a user, I want to cancel an upload so that I can stop sending the wrong or unwanted image.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-05  
**Related requirements:** FR-UPL-005, FR-UPL-006

#### Acceptance criteria

1. Given upload is in progress, when the user selects Cancel, then the client stops sending remaining data where technically possible.
2. Given cancellation is confirmed, then the UI returns to the upload state.
3. Given a partial object exists, then it is scheduled for deletion.
4. Given upload was cancelled, then no processing job is queued and the public counter does not increment.

### US-007: Receive clear unsupported-format guidance

**Story:** As a user, I want unsupported files to be rejected clearly so that I know which source format to use instead.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-06, UF-09  
**Related requirements:** FR-UPL-011–FR-UPL-013

#### Acceptance criteria

1. Given an SVG is selected, then the application states that SVG processing is outside the MVP and recommends JPEG, PNG, or WebP.
2. Given an animated image is selected, then it is rejected and the application explains that MP4 or WebM is generally preferable for web animation.
3. Given HEIC, TIFF, PDF, or another unsupported format is selected, then the supported input list is shown.
4. Given unsupported data was temporarily uploaded, then it is deleted.

### US-008: Receive clear size-limit guidance

**Story:** As a user, I want to know why an image exceeds service limits so that I can resize or replace it.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-07  
**Related requirements:** FR-UPL-008–FR-UPL-011

#### Acceptance criteria

1. Given a file exceeds 25 MB, then the application reports both the limit and detected file size.
2. Given width or height exceeds 12,000 pixels, then the application reports the exceeded dimension.
3. Given decoded size exceeds 80 megapixels, then the application explains the pixel-count limit.
4. Given any limit is exceeded, then conversion is not queued.
5. Given deployment limits change, then displayed limits match enforced server limits.

### US-009: Receive a safe corrupt-file error

**Story:** As a user, I want a clear error when an image cannot be decoded so that I can export it again or choose another file.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-08  
**Related requirements:** FR-UPL-007, FR-UPL-011, FR-ERR-001, FR-ERR-004

#### Acceptance criteria

1. Given a file claims to be supported but cannot be safely decoded, then the application states that it could not be read as a valid image.
2. Given decoding fails, then the application suggests exporting the image again or selecting another file.
3. Given an internal decoder error occurs, then stack traces, paths, hostnames, and storage keys are not shown to the user.

## 7. EP-03: Source analysis

### US-010: Review source-image information

**Story:** As a user, I want to review the uploaded image's properties so that I can make informed optimization choices.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-10  
**Related requirements:** FR-ANL-001–FR-ANL-006, FR-ANL-008

#### Acceptance criteria

1. Given a valid source is analyzed, then the Configure screen shows its safe filename, actual format, file size, width, height, and aspect ratio.
2. Given the source has transparency, then that status is visible.
3. Given EXIF orientation is present, then displayed dimensions and preview orientation are correct.
4. Given a color profile is detected, then it may be shown without exposing sensitive EXIF values.
5. Given the preview is displayed, then the original source is not made publicly accessible.

### US-011: Receive source-based recommendations

**Story:** As a non-specialist, I want the application to recommend suitable formats and sizes so that I do not need to understand every encoder.

**Persona:** PERS-02, PERS-03  
**Priority:** P0  
**Related flows:** UF-11  
**Related requirements:** FR-ANL-007, FR-FMT-003, FR-FMT-004, FR-SIZ-001, FR-SIZ-002

#### Acceptance criteria

1. Given a likely photograph without transparency, then AVIF, WebP, and JPEG are recommended.
2. Given an image with transparency, then AVIF, WebP, and PNG are recommended and JPEG is not selected by default.
3. Given a likely screenshot or flat graphic, then WebP and PNG are recommended.
4. Given a preset width is larger than the source, then it is not selected automatically.
5. Given a recommendation is displayed, then a short reason accompanies it.
6. Given the user disagrees, then valid recommendations can be overridden.

## 8. EP-04: Guided configuration

### US-012: Configure through progressive sections

**Story:** As a first-time user, I want settings presented progressively so that I can make one group of decisions at a time.

**Persona:** PERS-02, PERS-03  
**Priority:** P0  
**Related flows:** UF-11–UF-19  
**Related requirements:** FR-CFG-001–FR-CFG-008

#### Acceptance criteria

1. Given source analysis is complete, then the Configure screen presents sections in the defined order.
2. Given a required section is incomplete, then conversion remains blocked.
3. Given a section becomes valid, then the next required section becomes available.
4. Given a previous section is complete, then the user can return and edit it before conversion.
5. Given an earlier selection changes, then dependent later settings and warnings are recalculated.
6. Given all required sections are valid, then a final summary and Convert action are available.
7. Given the user uses a keyboard or screen reader, then progression does not trap focus or hide validation state.

### US-013: Restore locally saved settings

**Story:** As a returning unauthenticated user, I want my configuration preferences restored locally so that I do not need to repeat common settings.

**Persona:** PERS-05  
**Priority:** P0  
**Related flows:** UF-11–UF-18 and navigation recovery rules  
**Related requirements:** FR-SAV-001–FR-SAV-011

#### Acceptance criteria

1. Given the user changes supported settings, then those settings are autosaved in browser storage.
2. Given the page refreshes in the same browser, then compatible saved settings are restored.
3. Given a new source image differs in dimensions or transparency, then restored settings are revalidated.
4. Given a restored setting is invalid, then it is corrected or clearly flagged before conversion.
5. Given browser storage is unavailable, then the current page session remains fully usable.
6. Given the user selects Reset settings, then saved preferences return to defaults.
7. Given browser storage is inspected, then it contains no source bytes, output bytes, EXIF values, signed URLs, secrets, or permanent job credentials.

#### Edge cases

- Schema changes after deployment
- Private browsing restrictions
- Storage quota exceeded
- Saved width larger than the new source
- Previously selected JPEG with a new transparent source

### US-014: Choose output formats

**Story:** As a user, I want to select the formats I need and understand their use cases so that my package matches my website requirements.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-12  
**Related requirements:** FR-FMT-001–FR-FMT-004, FR-FMT-007

#### Acceptance criteria

1. Given the format section is visible, then AVIF, WebP, JPEG, and PNG can each be selected.
2. Given a format is shown, then its use case and main tradeoff are explained.
3. Given the user deselects every format, then conversion is blocked.
4. Given AVIF and WebP are selected, then generated `picture` code places AVIF first.
5. Given selected formats change, then the estimated variant count and generated-code options update.

### US-015: Safely flatten transparency to JPEG

**Story:** As a user, I want to choose the background used when converting transparency to JPEG so that transparent areas are not flattened unexpectedly.

**Persona:** PERS-01, PERS-02  
**Priority:** P0  
**Related flows:** UF-13  
**Related requirements:** FR-FMT-005, FR-FMT-006

#### Acceptance criteria

1. Given the source has transparency and JPEG is selected, then the application explains that JPEG does not support transparency.
2. Given no background color is selected, then conversion is blocked.
3. Given a valid background color is selected, then JPEG conversion uses that color.
4. Given the job completes, then the Results screen identifies that transparency was flattened.
5. Given the user deselects JPEG, then the background-color requirement is removed.

### US-016: Select responsive widths

**Story:** As a frontend developer, I want multiple responsive widths so that browsers can choose an appropriately sized asset.

**Persona:** PERS-01  
**Priority:** P0  
**Related flows:** UF-14  
**Related requirements:** FR-SIZ-001–FR-SIZ-006

#### Acceptance criteria

1. Given the source is large enough, then 400, 800, 1200, and 1600 pixel presets are offered.
2. Given a preset exceeds the source width, then it is not selected automatically.
3. Given the user enters valid custom widths, then they are accepted.
4. Given duplicate or unordered widths are entered, then they are deduplicated and sorted.
5. Given widths are selected, then output heights and total variant count are shown.
6. Given no width is selected, then conversion is blocked.
7. Given only one width remains, then the application explains that `srcset` may provide limited value.

### US-017: Explicitly choose upscaling

**Story:** As a user, I want to be warned before upscaling so that I do not mistake larger dimensions for improved detail.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-15  
**Related requirements:** FR-SIZ-007–FR-SIZ-009

#### Acceptance criteria

1. Given a requested width exceeds the source, then it is not silently accepted.
2. Given the warning is shown, then it explains that upscaling does not create real detail.
3. Given the user explicitly confirms, then the width is accepted for the current job.
4. Given the user declines, then the invalid width is removed.
5. Given an upscaled output is generated, then the manifest and Results screen identify it.

### US-018: Configure output quality

**Story:** As a user, I want safe quality defaults with optional control so that I can balance image quality and file size.

**Persona:** PERS-01, PERS-02  
**Priority:** P0  
**Related flows:** UF-16  
**Related requirements:** FR-QLT-001–FR-QLT-005

#### Acceptance criteria

1. Given the quality section opens, then recommended defaults are selected.
2. Given the MVP defaults remain unchanged, then AVIF uses 50, WebP 75, and JPEG 80.
3. Given PNG is selected, then optimized lossless compression is used.
4. Given the user selects a preset or supported numeric value, then it is retained in the configuration summary.
5. Given an invalid value is entered, then a field-level error blocks conversion.
6. Given quality controls are shown, then the application explains that values are not equivalent across formats.

### US-019: Select the image loading role

**Story:** As a frontend developer, I want generated loading attributes to reflect the image's role so that I avoid common Core Web Vitals mistakes.

**Persona:** PERS-01  
**Priority:** P0  
**Related flows:** UF-17  
**Related requirements:** FR-ROL-001–FR-ROL-007

#### Acceptance criteria

1. Given the user selects Hero/LCP, then generated code does not use lazy loading and uses high fetch priority.
2. Given the user selects Hero/LCP, then selective preload guidance is available.
3. Given the user selects Above the fold, then generated code loads eagerly without automatically adding high priority.
4. Given the user selects Below the fold, then generated code uses `loading="lazy"` and `decoding="async"`.
5. Given the user selects Logo/icon, then transparency guidance is shown and an original SVG is recommended when available.

### US-020: Edit responsive `sizes`

**Story:** As a frontend developer, I want to edit the suggested `sizes` expression so that generated code reflects my actual layout.

**Persona:** PERS-01  
**Priority:** P1  
**Related flows:** UF-18  
**Related requirements:** FR-COD-007, FR-COD-014

#### Acceptance criteria

1. Given responsive widths are selected, then a suggested `sizes` value is provided.
2. Given the user edits the value, then compatible generated code examples update consistently.
3. Given basic syntax is invalid and can be detected, then the application shows a field-level warning or error.
4. Given the value is displayed, then the application explains that the correct expression depends on the website layout.

## 9. EP-05: Processing

### US-021: Submit one conversion job

**Story:** As a user, I want to submit my validated configuration once so that the server can generate my assets without duplicate work.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-19  
**Related requirements:** FR-JOB-001–FR-JOB-005

#### Acceptance criteria

1. Given every required section is valid, when the user selects Convert image, then one logical job is queued.
2. Given the user selects Convert repeatedly or the request is retried, then duplicate logical jobs are not created.
3. Given API validation fails, then processing is not queued and relevant fields are identified.
4. Given processing is queued, then the application opens the Processing screen.
5. Given the browser closes after queueing, then server-side processing continues.

### US-022: Monitor factual processing progress

**Story:** As a user, I want to see the current processing stage so that I know the application is working.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-20  
**Related requirements:** FR-JOB-005–FR-JOB-007, FR-JOB-013

#### Acceptance criteria

1. Given a job is active, then the UI displays Queued, Processing, or Packaging as appropriate.
2. Given measurable percentage progress is unavailable, then the UI does not fabricate a percentage.
3. Given the job state changes, then the update appears within the target polling interval.
4. Given the page refreshes, then the Processing screen restores and polling resumes when temporary access remains valid.
5. Given assistive technology is used, then meaningful stage changes are announced without repetitive noise.

### US-023: Cancel a job safely

**Story:** As a user, I want to cancel processing when possible so that I can stop an unwanted conversion.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-21  
**Related requirements:** FR-JOB-008–FR-JOB-010

#### Acceptance criteria

1. Given a job is Queued or safely cancellable during Processing, when cancellation is requested, then the backend stops at a safe boundary.
2. Given the backend confirms cancellation, then the UI displays Cancelled.
3. Given cancellation is no longer safe, then the application explains that completion is already underway.
4. Given a job is cancelled, then partial outputs are not downloadable and are scheduled for deletion.
5. Given a job is cancelled, then the processed-image counter does not increment.

### US-024: Recover from a temporary failure

**Story:** As a user, I want safe temporary failures retried without duplicate output so that brief infrastructure problems do not force me to start again.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-22  
**Related requirements:** FR-JOB-011, FR-JOB-012

#### Acceptance criteria

1. Given a classified transient failure occurs, then the system retries within a bounded limit.
2. Given retry begins, then the user sees factual retry or continued processing state.
3. Given retry succeeds, then one completed manifest and package are produced.
4. Given duplicate execution occurs internally, then duplicate user-visible assets and counter increments are prevented.
5. Given retry limits are exhausted, then the job becomes Failed with a recovery action.

### US-025: Understand a terminal processing failure

**Story:** As a user, I want a useful failure explanation so that I know whether to retry or use another image.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-23  
**Related requirements:** FR-ERR-001–FR-ERR-005, FR-CNV-008

#### Acceptance criteria

1. Given a terminal failure occurs, then the job is not presented as completed.
2. Given requested outputs are incomplete, then no partial package is presented as successful.
3. Given retry may help, then a Retry action is available.
4. Given retry cannot help, then a Start over action is available.
5. Given an internal failure occurred, then sensitive implementation details are not shown.
6. Given the job failed, then the processed-image counter does not increment.

## 10. EP-06: Results and downloads

### US-026: Compare generated asset sizes

**Story:** As a user, I want to compare generated formats and sizes so that I can understand the optimization result.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-24  
**Related requirements:** FR-RES-001–FR-RES-007

#### Acceptance criteria

1. Given a job completes, then the Results screen displays the original source summary.
2. Given generated assets exist, then each row shows filename, format, dimensions, byte size, and percentage size change.
3. Given an output is larger than the source, then the negative saving is shown honestly.
4. Given multiple formats exist at one width, then the smallest generated option is identified.
5. Given transparency was flattened or output was upscaled, then the warning is visible.
6. Given the job is temporary, then the exact expiration date and time are shown in the user's locale.

### US-027: Download one asset

**Story:** As a user, I want to download an individual generated image so that I can use only the asset I need.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-25  
**Related requirements:** FR-DWL-001, FR-DWL-003–FR-DWL-006

#### Acceptance criteria

1. Given a completed unexpired job, when the user selects an asset download, then the correct file downloads with its manifest filename.
2. Given a short-lived download URL expires while the job remains valid, then the application can request a new one.
3. Given the job has expired, then no new download access is issued.
4. Given one asset downloads, then the processed-image counter does not change.

### US-028: Download the complete package

**Story:** As a frontend developer, I want one ZIP containing assets and examples so that I can move the complete output into my project.

**Persona:** PERS-01  
**Priority:** P0  
**Related flows:** UF-26  
**Related requirements:** FR-DWL-002, FR-PKG-001–FR-PKG-006

#### Acceptance criteria

1. Given a completed job, when the user selects Download all, then one ZIP downloads.
2. Given the ZIP is inspected, then it contains all generated images declared by the manifest.
3. Given the ZIP is inspected, then it contains HTML, Next.js, React, and Tailwind examples.
4. Given the ZIP is inspected, then it contains a README describing settings, loading guidance, retention, paths, `sizes`, and alt-text customization.
5. Given the original image was uploaded, then it is not included in the ZIP.
6. Given any required output or example is missing, then the job cannot be reported successfully packaged.

### US-029: Optimize another image

**Story:** As a user, I want to start another conversion without losing my current results immediately so that I can process another asset.

**Persona:** All  
**Priority:** P1  
**Related flows:** UF-27  
**Related requirements:** FR-RES-008, FR-SAV-007, FR-SAV-008

#### Acceptance criteria

1. Given a completed job, when the user selects Optimize another image, then the upload screen opens.
2. Given the previous job remains unexpired, then its existing result remains available through its valid temporary access mechanism.
3. Given a new image is selected, then general saved preferences may be restored but are revalidated against the new source.
4. Given job-specific progression exists locally, then it is cleared for the new job.

## 11. EP-07: Generated implementation code

### US-030: Copy responsive `picture` markup

**Story:** As a frontend developer, I want responsive `picture` markup so that browsers can choose modern formats with a fallback.

**Persona:** PERS-01  
**Priority:** P0  
**Related flows:** UF-28  
**Related requirements:** FR-COD-001, FR-COD-002, FR-COD-007–FR-COD-013

#### Acceptance criteria

1. Given compatible multi-format outputs exist, then a `picture` example is available.
2. Given AVIF and WebP exist, then AVIF appears first.
3. Given fallback output exists, then the `img` element references it.
4. Given responsive widths exist, then `srcset` contains only generated assets.
5. Given the user selected an image role, then loading behavior matches it.
6. Given Copy is selected, then code is copied and focus remains stable.

### US-031: Copy responsive `img` markup

**Story:** As a frontend developer, I want a responsive `img` example so that I can implement a single-format responsive image.

**Persona:** PERS-01  
**Priority:** P0  
**Related flows:** UF-29  
**Related requirements:** FR-COD-003, FR-COD-007–FR-COD-013

#### Acceptance criteria

1. Given a completed job, then a responsive `img` example is available.
2. Given multiple widths exist, then `srcset` uses the correct width descriptors.
3. Given a selected `sizes` value exists, then it appears in the markup.
4. Given the role is Below the fold, then lazy loading and asynchronous decoding are included.
5. Given the role is Hero/LCP, then lazy loading is absent and high fetch priority is used.

### US-032: Copy a Next.js Image example

**Story:** As a Next.js developer, I want a `next/image` example so that I can use the generated dimensions and loading strategy in my application.

**Persona:** PERS-01  
**Priority:** P0  
**Related flows:** UF-30  
**Related requirements:** FR-COD-004, FR-COD-007–FR-COD-014

#### Acceptance criteria

1. Given the Next.js tab opens, then the example imports `Image` from `next/image`.
2. Given the job manifest contains dimensions, then the component uses them.
3. Given the selected role is Hero/LCP, then the example uses the current recommended high-priority Next.js pattern defined during implementation.
4. Given the role is not Hero/LCP, then high priority is not added automatically.
5. Given static AVIF and WebP assets were generated, then the UI explains how they relate to Next.js runtime optimization and custom loaders.
6. Given the example is generated, then it passes the project's configured type or build validation.

### US-033: Copy a reusable React component

**Story:** As a React developer, I want a reusable responsive component so that I can add the generated assets without translating HTML into JSX manually.

**Persona:** PERS-01  
**Priority:** P0  
**Related flows:** UF-31  
**Related requirements:** FR-COD-005, FR-COD-007–FR-COD-014

#### Acceptance criteria

1. Given multi-format assets exist, then the React component uses `picture` and appropriate `source` elements.
2. Given JSX is generated, then it uses valid React attributes such as `srcSet`, `className`, and `fetchPriority`.
3. Given role-based attributes are required, then the component includes them correctly.
4. Given the component is generated, then it passes the project's configured type or build validation.
5. Given the user copies the component, then copy confirmation is accessible.

### US-034: Copy Tailwind-specific markup

**Story:** As a Tailwind user, I want markup with safe responsive utility classes so that the generated image fits common responsive layouts.

**Persona:** PERS-01  
**Priority:** P0  
**Related flows:** UF-32  
**Related requirements:** FR-COD-006–FR-COD-014

#### Acceptance criteria

1. Given the Tailwind tab opens, then HTML and React variants are available where applicable.
2. Given responsive markup is generated, then conservative utilities such as `h-auto` and `max-w-full` are used.
3. Given crop behavior has not been explicitly configured, then `object-cover` or equivalent crop classes are not added.
4. Given paths, `sizes`, or alt text change, then compatible Tailwind examples update consistently.

### US-035: Customize paths and alt text

**Story:** As a developer, I want to customize shared paths and alt text so that copied examples fit my project and remain accessible.

**Persona:** PERS-01  
**Priority:** P1  
**Related flows:** UF-33  
**Related requirements:** FR-COD-009–FR-COD-014

#### Acceptance criteria

1. Given generated code is displayed, then the user is reminded to verify asset paths, `sizes`, and alt text.
2. Given an image conveys meaning, then the interface prompts for meaningful alt text.
3. Given an image is decorative, then the interface explains when `alt=""` is appropriate.
4. Given the user changes a shared path or alt-text value, then compatible code tabs update consistently.
5. Given no alt text is provided, then the application does not invent a description from image content.

## 12. EP-08: Privacy and lifecycle

### US-036: Receive outputs with metadata removed

**Story:** As a privacy-conscious user, I want unnecessary metadata removed from generated files so that location, device, and other embedded information is not carried into website assets.

**Persona:** PERS-04  
**Priority:** P0  
**Related flows:** UF-16 and processing flows  
**Related requirements:** FR-QLT-006–FR-QLT-010

#### Acceptance criteria

1. Given the source contains EXIF orientation, then orientation is applied before metadata removal.
2. Given generated assets are inspected, then unnecessary EXIF metadata is absent.
3. Given metadata removal occurs, then required pixel orientation and supported color handling remain correct.
4. Given the MVP UI is viewed, then it does not claim to provide per-field EXIF inspection or preservation controls.

### US-037: Keep uploaded and generated assets private

**Story:** As a user, I want my files accessible only through temporary authorized access so that strangers cannot discover them.

**Persona:** PERS-04  
**Priority:** P0  
**Related flows:** UF-01, UF-25, UF-26, UF-34  
**Related requirements:** FR-DWL-003–FR-DWL-005, FR-ERR-005

#### Acceptance criteria

1. Given a source or generated object exists, then it is not publicly listable or directly accessible without temporary authorization.
2. Given a download is requested, then access is time-limited.
3. Given an invalid or guessed job reference is submitted, then the response does not reveal whether another user's job exists.
4. Given the job expires, then old access cannot be refreshed.
5. Given logs and analytics are inspected, then signed URLs and access tokens are absent.

### US-038: Reopen an active job in the same browser

**Story:** As an unauthenticated user, I want to reopen an active or completed job in the same browser so that refreshing the page does not lose my work.

**Persona:** PERS-05  
**Priority:** P1  
**Related flows:** Navigation and recovery rules, UF-20, UF-24, UF-34  
**Related requirements:** FR-JOB-013, FR-RES-008

#### Acceptance criteria

1. Given processing is active and temporary access remains valid, then refreshing restores the Processing screen.
2. Given a job is completed and unexpired, then refreshing restores the Results screen.
3. Given the job is expired, then the Expired screen is shown.
4. Given general local autosave is inspected, then it does not contain permanent job credentials.
5. Given browser storage or cookies are cleared, then the application explains that temporary access may no longer be available without revealing job existence.

#### Resolved dependency

Temporary access uses a secure HTTP-only anonymous-session cookie with server-side Redis job grants. The job identifier alone does not authorize access.

### US-039: Delete files after expiration or failure

**Story:** As a privacy-conscious user, I want source and generated files deleted after their useful period so that the service does not retain them indefinitely.

**Persona:** PERS-04  
**Priority:** P0  
**Related flows:** UF-34–UF-36  
**Related requirements:** FR-EXP-001–FR-EXP-007

#### Acceptance criteria

1. Given a completed job reaches its expiration time, then source, output, ZIP, and temporary files are deleted.
2. Given a job fails or is cancelled, then partial files are scheduled for prompt deletion.
3. Given cleanup encounters a transient failure, then it retries.
4. Given repeated cleanup failure occurs, then operational monitoring is alerted.
5. Given a completed job later expires, then the historical processed-image counter is not decremented.

## 13. EP-09: Accessibility and compatibility

### US-040: Complete the workflow with a keyboard

**Story:** As a keyboard user, I want to complete every core action without a pointer so that the application is accessible to me.

**Persona:** All  
**Priority:** P0  
**Related flows:** All user-facing flows  
**Related requirements:** NFR-ACC-001–NFR-ACC-008

#### Acceptance criteria

1. Given the user navigates by keyboard, then upload, progressive configuration, conversion, cancellation, code tabs, copy, and download actions are operable.
2. Given a submission is blocked, then focus moves to an error summary or the first relevant error.
3. Given a new screen opens, then focus moves predictably to its primary heading.
4. Given a modal or confirmation is used, then focus is contained and restored correctly.
5. Given the page is viewed at 200% zoom, then content remains usable without loss of functionality.

### US-041: Understand status with assistive technology

**Story:** As a screen-reader user, I want important upload and processing changes announced so that I can follow the workflow.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-03–UF-05, UF-19–UF-23  
**Related requirements:** NFR-ACC-003–NFR-ACC-007

#### Acceptance criteria

1. Given upload progress changes, then important status is available without excessively frequent announcements.
2. Given job state changes, then Queued, Processing, Packaging, Completed, Failed, or Cancelled is announced meaningfully.
3. Given a progressive section becomes available, then its heading and state are discoverable.
4. Given code is copied, then success is announced without moving focus.
5. Given color indicates warning or success, then equivalent text or icon labeling is present.

### US-042: Use the application on supported browsers and mobile devices

**Story:** As a user, I want the core workflow to work on my current browser and device so that I can optimize images without changing platforms.

**Persona:** All  
**Priority:** P0  
**Related flows:** UF-01–UF-34  
**Related requirements:** NFR-COM-001–NFR-COM-005

#### Acceptance criteria

1. Given a supported desktop browser, then the complete workflow is usable on the latest two stable versions of Chrome, Edge, Firefox, and Safari.
2. Given current mobile Safari or Chrome for Android, then upload, configuration, processing, results, copy, and download actions are usable.
3. Given drag and drop is unavailable, then file-picker upload remains available.
4. Given the viewport is 320 CSS pixels wide, then the workflow remains usable.
5. Given local browser storage is disabled, then conversion remains possible for the current session.

## 14. MVP story map

| Journey stage | Must-have stories |
| --- | --- |
| Discover | US-001, US-002, US-003 |
| Upload | US-004, US-005, US-006, US-007, US-008, US-009 |
| Understand source | US-010, US-011 |
| Configure | US-012, US-013, US-014, US-015, US-016, US-017, US-018, US-019 |
| Convert | US-021, US-022, US-023, US-024, US-025 |
| Review | US-026 |
| Implement | US-030, US-031, US-032, US-033, US-034 |
| Download | US-027, US-028 |
| Protect and expire | US-036, US-037, US-039 |
| Access | US-040, US-041, US-042 |

P1 stories US-020, US-029, US-035, and US-038 remain part of the intended MVP experience but may be simplified if implementation pressure threatens P0 safety or correctness.

## 15. Suggested implementation slices

### Slice 1: Secure upload and analysis

- US-001
- US-002
- US-004–US-010
- US-037
- US-040–US-042 where applicable

Outcome: a valid raster image can be uploaded, analyzed, previewed, or safely rejected.

### Slice 2: Guided configuration

- US-011–US-020

Outcome: a user can produce a validated, locally autosaved conversion configuration.

### Slice 3: Asynchronous processing

- US-021–US-025
- US-036
- US-039

Outcome: a job can run safely outside the API, recover from transient failure, and clean up.

### Slice 4: Results and package

- US-026–US-029

Outcome: users can evaluate outputs and download individual files or the package.

### Slice 5: Implementation code

- US-030–US-035

Outcome: generated HTML, Next.js, React, and Tailwind examples match the completed manifest.

### Slice 6: Trust counter and launch hardening

- US-003
- Full accessibility, compatibility, performance, security, and operational verification

Outcome: the application is measurable, trustworthy, and ready for MVP release.

## 16. Story implementation decisions

The UX and technical specifications resolve:

- Temporary access through an HTTP-only anonymous-session cookie and Redis job grants
- Shared path, alt-text, and `sizes` editing through the canonical code generator
- Cancellation disabled when Packaging begins
- Three total attempts for classified transient failures
- Local preferences retained until reset, incompatible schema, or browser eviction

The exact Next.js high-priority syntax remains evidence-dependent and must match the framework version pinned during implementation.
