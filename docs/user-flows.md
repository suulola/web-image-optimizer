# User Flows

## Web Image Optimizer

**Status:** Draft  
**Version:** 0.1  
**Last updated:** June 25, 2026  
**Related documents:**

- [Product Requirements Document](./product-requirements.md)
- [MVP Scope and Future Feature List](./mvp-scope-and-future-features.md)
- [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md)
- [Screen-Level UX Specification](./screen-level-ux-specification.md)
- [Technical System Specification](./technical-system-specification.md)
- [Test Plan and Test-Image Matrix](./test-plan-and-test-image-matrix.md)

## 1. Purpose

This document defines how users move through the raster image optimization MVP, including the primary conversion journey, alternate paths, validation, failures, cancellation, downloads, generated code, expiration, and trust messaging.

The MVP processes raster images only:

- Supported input: JPEG, PNG, and WebP
- Supported output: AVIF, WebP, JPEG, and PNG
- SVG input and processing are outside the MVP

## 2. Flow principles

Every flow must follow these principles:

- The user should understand the next action without external instructions.
- Recommended settings should be selected by default but remain editable.
- The application must explain why a format or loading strategy is recommended.
- The application must not silently upscale images or remove transparency.
- Generated code must reference only assets that were successfully created.
- Processing state must be factual; fabricated percentage progress is prohibited.
- A failed step must preserve valid work when safe and provide a recovery path.
- The application must state near the upload control:

  > Uploaded and generated files are private, temporary, and automatically deleted.

- The public processed-image counter must count successful source-image jobs only.

## 3. Actors

### 3.1 Visitor

An unauthenticated user who wants to optimize one source image.

The visitor can:

- View supported formats, limits, privacy information, and the processed-image count
- Upload one raster image
- Configure and run a conversion
- View and download results
- Copy generated code

### 3.2 Web application

The frontend is responsible for:

- Presenting upload and configuration controls
- Showing recommendations and explanations
- Polling job status
- Rendering results
- Generating or displaying code from the completed job manifest
- Providing copy and download actions

### 3.3 API service

The FastAPI service is responsible for:

- Creating and validating jobs
- Authorizing access to temporary job resources
- Managing upload and download access
- Exposing source analysis and job status
- Validating conversion configuration
- Enqueuing processing work

### 3.4 Image worker

The worker is responsible for:

- Loading and validating source images
- Correcting EXIF orientation
- Resizing images
- Encoding selected formats
- Removing unnecessary metadata
- Recording output metadata
- Creating the ZIP package
- Completing or failing the job

### 3.5 Cleanup process

The cleanup process is responsible for:

- Expiring jobs
- Deleting source files
- Deleting generated assets
- Deleting ZIP packages
- Making expired downloads unavailable

## 4. User-facing screens

| Screen | Purpose | Primary action |
| --- | --- | --- |
| Landing and upload | Explain the product, build trust, and accept one image | Upload image |
| Configure | Review analysis and choose conversion settings | Convert image |
| Processing | Show factual job state and allow cancellation when possible | Wait or cancel |
| Results | Review savings, copy code, and download outputs | Download package |
| Error or expired | Explain why the workflow cannot continue | Retry or start again |

## 5. Job state model

The system uses these job states:

```mermaid
stateDiagram-v2
    [*] --> Uploading
    Uploading --> Analyzing: "Upload complete"
    Uploading --> Cancelled: "User cancels"
    Uploading --> Failed: "Upload fails"
    Analyzing --> ReadyForConfiguration: "Source is valid"
    Analyzing --> Failed: "Source is invalid"
    ReadyForConfiguration --> Queued: "User starts conversion"
    ReadyForConfiguration --> Cancelled: "User abandons job"
    Queued --> Processing: "Worker starts"
    Queued --> Cancelled: "Cancellation accepted"
    Queued --> Failed: "Queue failure"
    Processing --> Packaging: "Assets generated"
    Processing --> Cancelled: "Cancellation accepted"
    Processing --> Failed: "Conversion fails"
    Packaging --> Completed: "Package ready"
    Packaging --> Failed: "Packaging fails"
    Completed --> Expired: "Retention period ends"
    Failed --> [*]
    Cancelled --> [*]
    Expired --> [*]
```

User-facing labels may use spaces, such as “Ready for configuration,” while API values may use stable machine-readable names.

## 6. Primary end-to-end flow

### UF-01: Upload, optimize, and download an image package

#### Goal

Turn one valid raster source image into optimized responsive assets, generated implementation code, and a downloadable ZIP package.

#### Entry conditions

- The user is on the landing page.
- The service is available.
- The browser supports the required upload controls.

#### Main flow

1. The landing page displays:
   - Product value statement
   - Supported input and output formats
   - Upload limits
   - Public processed-image counter
   - The exact privacy statement near the upload control
2. The user selects or drops one JPEG, PNG, or WebP image.
3. The frontend performs preliminary checks for file size and browser-reported file type.
4. The frontend starts the upload and displays upload progress.
5. The server validates the actual file contents and limits.
6. The server analyzes the image.
7. The application opens the Configure screen and shows:
   - Preview
   - Original filename
   - Actual format
   - File size
   - Width and height
   - Aspect ratio
   - Transparency status
   - Relevant warnings
8. The application preselects recommended formats and responsive widths.
9. The user reviews or changes:
   - Output formats
   - Responsive widths
   - Quality
   - JPEG background color when required
   - Image role
   - Suggested `sizes` value
10. The user selects **Convert image**.
11. The API validates the configuration and queues the job.
12. The application opens the Processing screen.
13. The frontend polls job status and displays factual state changes.
14. The worker generates all valid format-and-width combinations.
15. The worker generates the package manifest and ZIP archive.
16. The job becomes Completed.
17. The processed-image counter increments atomically once for the completed source image.
18. The application opens the Results screen.
19. The Results screen displays:
   - Original file summary
   - Generated asset table
   - Per-asset file-size savings
   - Total package size
   - Best-performing format at each width
   - Warnings
   - Expiration time
20. The user can:
   - Download individual files
   - Download the ZIP package
   - Copy HTML
   - Copy a Next.js `Image` example
   - Copy a React component
   - Copy Tailwind-specific markup
21. The user leaves the application or starts another job.
22. The cleanup process deletes the job files after expiration.

#### Successful outcome

- All selected valid outputs are available.
- Generated code matches the completed asset manifest.
- The ZIP is downloadable.
- The counter has incremented exactly once.
- The source and generated files remain private and temporary.

### Primary flow diagram

```mermaid
flowchart TD
    A["Landing page"] --> B["Select one raster image"]
    B --> C{"Preliminary browser validation passes?"}
    C -- "No" --> D["Show local validation error"]
    D --> B
    C -- "Yes" --> E["Upload image"]
    E --> F{"Server validation and analysis pass?"}
    F -- "No" --> G["Show upload or source error"]
    G --> B
    F -- "Yes" --> H["Show source analysis and recommendations"]
    H --> I["User configures formats, widths, quality, and image role"]
    I --> J{"Configuration valid?"}
    J -- "No" --> K["Show field-level guidance"]
    K --> I
    J -- "Yes" --> L["Queue conversion"]
    L --> M["Process image variants"]
    M --> N{"Processing succeeds?"}
    N -- "No" --> O["Show recoverable or terminal error"]
    O --> P{"Retry is safe?"}
    P -- "Yes" --> L
    P -- "No" --> B
    N -- "Yes" --> Q["Create manifest and ZIP"]
    Q --> R["Complete job and increment counter once"]
    R --> S["Show results and generated code"]
    S --> T["Download files or copy code"]
    T --> U["Files expire and are deleted"]
```

## 7. Landing and upload flows

### UF-02: Review service trust information

#### Goal

Understand what the product does and how uploaded files are handled before selecting an image.

#### Flow

1. The user opens the landing page.
2. The page displays the public processed-image count using wording such as:

   > 5,000 images processed

3. The page displays the required statement near the upload control:

   > Uploaded and generated files are private, temporary, and automatically deleted.

4. The page provides a link or disclosure with:
   - The 24-hour default retention period
   - Private storage behavior
   - Automatic deletion behavior
   - Supported formats and limits
5. The user proceeds to upload.

#### Rules

- The counter must show the truthful stored value, including zero.
- The privacy statement must not be hidden only in a footer or legal page.
- Trust messaging must not claim end-to-end encryption unless that capability exists.
- The page must not imply that SVG is supported.

### UF-03: Upload through the file picker

#### Flow

1. The user activates the upload control.
2. The browser opens the file picker.
3. The user selects one file.
4. The application performs preliminary validation.
5. If valid, upload begins.
6. The application displays progress and a cancel action.
7. On completion, server validation and analysis begin.

### UF-04: Upload by drag and drop

#### Flow

1. The user drags a file over the upload region.
2. The upload region displays an active drop state.
3. The user drops one file.
4. The application follows the same validation and upload path as UF-03.

#### Alternate paths

- If multiple files are dropped, reject the selection and explain that the MVP accepts one image per job.
- If a folder is dropped, reject it with a supported-upload explanation.
- If drag and drop is unavailable, the file picker remains usable.

### UF-05: Cancel an upload

#### Flow

1. The user selects **Cancel upload** while the job is Uploading.
2. The frontend stops sending remaining data when technically possible.
3. The API marks the job Cancelled or removes the incomplete upload record.
4. Any partial object is scheduled for deletion.
5. The landing page returns to its initial upload state.
6. The user may select another image.

#### Rules

- A cancelled upload does not increment the processed-image counter.
- Partial data must not remain available for download.

## 8. Upload validation and analysis flows

### UF-06: Reject an unsupported file type

#### Examples

- SVG
- GIF
- HEIC or HEIF
- TIFF
- PDF
- Executable content renamed with an image extension

#### Flow

1. The user selects a file.
2. Preliminary or server validation identifies an unsupported type.
3. The application displays:
   - The detected type when safe to show
   - Supported input formats: JPEG, PNG, and WebP
   - A new-upload action
4. The invalid file is not queued for conversion.
5. Any temporary upload is deleted.

#### SVG-specific message

The application should explain:

> SVG processing is not supported in this version. Upload a JPEG, PNG, or WebP raster image.

### UF-07: Reject an oversized image

#### Trigger

One or more limits are exceeded:

- File exceeds 25 MB
- Width or height exceeds 12,000 pixels
- Decoded image exceeds 80 megapixels

#### Flow

1. The application identifies the exceeded limit.
2. The application displays the configured limit and the detected value.
3. The application explains that limits protect service reliability.
4. The user can select another image.

### UF-08: Reject a corrupt or suspicious image

#### Flow

1. The file extension or MIME type appears supported.
2. Server decoding or signature validation fails.
3. The application displays a generic safe error:

   > This file could not be read as a valid supported image.

4. The application suggests exporting the source again or choosing another file.
5. Internal details remain in protected logs only.

### UF-09: Reject an animated image

#### Flow

1. Analysis detects multiple frames or animation.
2. The application rejects the image for the MVP.
3. The message explains:
   - Animated images are not currently processed.
   - MP4 or WebM is generally preferable to animated GIF for website delivery.
4. The user returns to upload.

### UF-10: Analyze a valid source image

#### Flow

1. Server validation succeeds.
2. The job enters Analyzing.
3. The server reads source metadata required for conversion.
4. The server applies orientation information for preview calculations without yet creating final outputs.
5. The application receives the analysis result.
6. The job enters Ready for configuration.
7. The Configure screen opens.

#### Required analysis result

- Safe display filename
- Actual source format
- File size
- Width and height
- Aspect ratio
- EXIF orientation
- Alpha-channel status
- Animation status
- Color profile when available
- Rule-based photograph or graphic recommendation when available

## 9. Configuration flows

### UF-11: Accept recommended settings

#### Flow

1. The Configure screen presents a recommended configuration.
2. Each recommendation includes a short explanation.
3. The user reviews the settings without changing them.
4. The user selects **Convert image**.
5. The API validates and queues the job.

#### Typical recommendations

| Source characteristic | Suggested output |
| --- | --- |
| Photograph without transparency | AVIF, WebP, and JPEG |
| Image with transparency | AVIF, WebP, and PNG |
| Screenshot or flat graphic | WebP and PNG |

### UF-12: Change output formats

#### Flow

1. The user reviews format cards for AVIF, WebP, JPEG, and PNG.
2. The user selects one or more formats.
3. The application updates:
   - Estimated output combinations
   - Format warnings
   - Fallback guidance
   - Available generated code patterns
4. At least one format must remain selected.

#### Rules

- AVIF should be ordered before WebP in generated `picture` code.
- JPEG or PNG can act as the `img` fallback.
- The UI must not present PNG as the preferred photographic format.

### UF-13: Select JPEG for a transparent source

#### Flow

1. Analysis identifies an alpha channel.
2. The user selects JPEG.
3. The application explains that JPEG does not support transparency.
4. The application requires a background color.
5. The user:
   - Selects a background color and continues, or
   - Deselects JPEG
6. The chosen background color becomes part of the conversion configuration and result warning.

#### Blocking condition

Conversion cannot start with transparent input and JPEG output until a valid background color is provided.

### UF-14: Configure responsive widths

#### Flow

1. The application shows valid preset widths from 400, 800, 1200, and 1600 pixels.
2. Presets larger than the source width are not automatically selected.
3. The user selects presets or enters custom widths.
4. The application:
   - Validates each width
   - Removes duplicates
   - Sorts values
   - Calculates output heights
   - Shows the total number of variants
5. The user continues.

#### Alternate paths

- If only one width remains, explain that `srcset` may provide limited benefit.
- If no width remains selected, block conversion and require at least one width.
- If a custom width exceeds configured limits, show a field-level error.

### UF-15: Request upscaling

#### Flow

1. The user enters a width larger than the source width.
2. The application does not silently accept it.
3. The application warns that upscaling increases dimensions without creating real detail.
4. The user explicitly confirms upscaling or removes the width.

#### Rules

- Upscaling is off by default.
- Confirmation applies only to the current job.
- Generated result metadata should identify an upscaled asset.

### UF-16: Configure quality

#### Flow

1. The user reviews default quality settings.
2. The user either:
   - Keeps the recommended preset
   - Selects another preset
   - Enters a supported numeric value
3. The application explains that quality scales are not equivalent across formats.
4. Invalid values produce field-level errors.

#### MVP metadata behavior

- Generated outputs strip unnecessary metadata by default.
- Per-field EXIF inspection and selective preservation are not available in the MVP.
- EXIF orientation is applied before metadata removal.

### UF-17: Select image role

#### Flow

1. The user selects one role:
   - Hero or likely LCP
   - Above the fold
   - Below the fold
   - Logo or icon
2. The application previews the resulting loading guidance.
3. Generated code changes according to the role.

#### Role behavior

| Role | Generated behavior |
| --- | --- |
| Hero or likely LCP | No lazy loading; use high fetch priority; optionally show preload |
| Above the fold | Eager loading; no high priority unless identified as likely LCP |
| Below the fold | `loading="lazy"` and `decoding="async"` |
| Logo or icon | Preserve transparency where needed; remind the user that an original SVG is preferable when available |

### UF-18: Edit the suggested `sizes` value

#### Flow

1. The application provides a suggested `sizes` expression.
2. The user can keep or edit it.
3. The application validates basic syntax where practical.
4. The application explains that the correct value depends on the website layout.
5. The final value is applied consistently across generated code.

## 10. Conversion and processing flows

### UF-19: Submit a valid conversion

#### Flow

1. The user selects **Convert image**.
2. The frontend prevents duplicate submissions.
3. The API validates:
   - Job ownership or temporary access token
   - Job state
   - Selected formats
   - Widths
   - Quality values
   - Background color when required
   - Image role
4. The job enters Queued.
5. The Processing screen opens.

### UF-20: View processing status

#### Flow

1. The frontend polls the job-status endpoint.
2. The application displays one current state:
   - Queued
   - Processing
   - Packaging
3. The application displays a percentage only if the backend has meaningful measurable progress.
4. Otherwise, the application uses stage-based messaging.
5. Polling stops when the job becomes Completed, Failed, Cancelled, or Expired.

#### Accessibility

- State changes are announced through an appropriate live region.
- Frequent polling must not cause repetitive screen-reader announcements.
- The processing indicator must not rely on motion alone.

### UF-21: Cancel a queued or processing job

#### Flow

1. The user selects **Cancel**.
2. The application asks for confirmation if meaningful processing has started.
3. The API requests cancellation.
4. If cancellation is still possible:
   - The worker stops at a safe boundary.
   - The job becomes Cancelled.
   - Partial outputs are deleted.
5. If cancellation is no longer possible:
   - The application explains that packaging or completion is already underway.
   - The job continues to a terminal state.

#### Rules

- Cancelled jobs do not increment the processed-image counter.
- The application must not report cancellation until the backend confirms it.

### UF-22: Retry a transient processing failure

#### Examples

- Temporary object storage failure
- Temporary queue or worker interruption
- Retryable encoder process failure

#### Flow

1. Processing fails with a retryable category.
2. The system retries automatically within configured limits or offers **Retry**.
3. The same logical job identity or idempotency key prevents duplicate visible outputs.
4. The user sees a factual retry state.
5. If retry succeeds, the job completes normally.
6. If retry limits are exhausted, the job becomes Failed.

#### Counter rule

Retries must never increment the processed-image counter more than once.

### UF-23: Handle a terminal processing failure

#### Examples

- Encoder unavailable
- Source becomes unreadable
- Processing timeout
- Unsupported internal color or pixel condition

#### Flow

1. The job becomes Failed.
2. The Processing screen changes to an Error screen.
3. The application displays:
   - Plain-language error
   - Whether retrying may help
   - A retry action when safe
   - A start-over action
4. Partial outputs are unavailable and scheduled for deletion.
5. The counter does not increment.

## 11. Results flows

### UF-24: Review completed outputs

#### Flow

1. The job becomes Completed.
2. The frontend retrieves the completed job manifest.
3. The Results screen displays one row per generated asset.
4. Each row includes:
   - Filename
   - Format
   - Width and height
   - File size
   - Percentage change relative to the source
   - Download action
5. The page identifies outputs larger than the source.
6. The page displays the job expiration date and time.

#### Rules

- Savings must be calculated from actual stored output sizes.
- Negative savings must be shown honestly.
- Results must not claim a quality improvement.

### UF-25: Download one generated asset

#### Flow

1. The user selects an asset's download action.
2. The API verifies that the job is Completed and unexpired.
3. The service returns or redirects to a time-limited signed download.
4. The browser downloads the file using the safe generated filename.

#### Alternate paths

- If the signed URL expires before use, the application requests a new one while the job remains valid.
- If the job has expired, follow UF-34.

### UF-26: Download the ZIP package

#### Flow

1. The user selects **Download all**.
2. The service provides the completed ZIP package.
3. The ZIP contains:
   - Generated images
   - HTML examples
   - Next.js example
   - React example
   - Tailwind examples
   - README
4. The browser downloads the ZIP.

#### Rules

- ZIP contents must be generated from the completed manifest.
- Missing asset references are release-blocking defects.
- The ZIP download does not increment the processed-image counter.

### UF-27: Start another conversion

#### Flow

1. The user selects **Optimize another image**.
2. The current completed job remains available until expiration.
3. The application returns to the upload screen.
4. A new job is created for the next upload.

## 12. Generated code flows

### UF-28: Copy HTML `picture` markup

#### Availability

Displayed when the completed output supports a multi-format `picture` example.

#### Flow

1. The user opens the HTML tab.
2. The application displays markup generated from the manifest.
3. The user reviews:
   - `source` order
   - `srcset`
   - `sizes`
   - Fallback
   - Width and height
   - Loading attributes
4. The user selects **Copy**.
5. The application copies the code and provides a non-intrusive success confirmation.

### UF-29: Copy responsive `img` markup

#### Flow

1. The user selects the responsive `img` example.
2. The application uses one selected format and the generated widths.
3. Loading attributes reflect the chosen image role.
4. The user copies the example.

### UF-30: Copy a Next.js Image example

#### Flow

1. The user opens the Next.js tab.
2. The application displays an import and `Image` component.
3. The example uses:
   - Generated dimensions
   - Suggested `sizes`
   - The selected role
   - `priority` only for hero or likely LCP use
4. The application explains:
   - Next.js can perform runtime optimization and format negotiation.
   - Generated static AVIF and WebP assets are most relevant to direct static delivery or custom loader strategies.
5. The user copies the code.

### UF-31: Copy a React component

#### Flow

1. The user opens the React tab.
2. The application displays a reusable JSX component.
3. The component uses:
   - `picture` and generated sources when applicable
   - `srcSet`
   - `fetchPriority`
   - Correct width and height
   - Role-based loading attributes
4. The user copies the component.

### UF-32: Copy Tailwind-specific markup

#### Flow

1. The user opens the Tailwind tab.
2. The application offers HTML and React variants where appropriate.
3. The example includes conservative responsive classes such as:
   - `h-auto`
   - `max-w-full`
4. The application does not add crop behavior such as `object-cover`.
5. The user copies the code.

### UF-33: Customize alt text and paths

#### Flow

1. Every code tab displays a reminder to:
   - Replace the example asset path
   - Write meaningful alt text
   - Keep `alt=""` only for decorative images
   - Confirm the `sizes` value against the actual layout
2. If the interface offers editable fields, changes update all code examples consistently.
3. The application does not invent descriptive alt text from image content in the MVP.

## 13. Expiration and cleanup flows

### UF-34: Open an expired job

#### Flow

1. The user opens a results URL after the retention period.
2. The API reports that the job is Expired.
3. The page explains:
   - The files were temporary.
   - The source, outputs, and ZIP have been deleted.
   - The user must upload the source again.
4. The page provides **Upload another image**.

#### Rules

- Expired files must not be recoverable through old signed URLs.
- The page must not imply that support can restore deleted files.

### UF-35: Cleanup after completion

#### System flow

1. A completed job reaches its expiration time.
2. The cleanup process marks the job Expired.
3. The cleanup process deletes:
   - Source object
   - Generated objects
   - ZIP object
   - Temporary processing files
4. The cleanup process records success or retryable failure.
5. Failed cleanup attempts trigger retries and operational alerts.

#### Counter rule

Expiration does not decrement the processed-image counter because it represents historically completed source jobs.

### UF-36: Cleanup after failure or cancellation

#### System flow

1. A job becomes Failed or Cancelled.
2. Partial and temporary files are scheduled for prompt deletion.
3. Cleanup is retried on transient storage failure.
4. The job remains excluded from the processed-image count.

## 14. Processed-image counter flows

### UF-37: Increment the counter after successful completion

#### Flow

1. The worker finishes generating outputs and the ZIP package.
2. The system commits the Completed state.
3. The system atomically records that this logical source job has been counted.
4. The durable aggregate counter increments by one.
5. The public landing page can display the updated value.

#### Rules

- Count one source image, not each generated variant.
- Count only Completed jobs.
- Do not count uploads, analyses, queued jobs, retries, failed jobs, cancelled jobs, or test jobs.
- A repeated completion event must be idempotent.
- The value must persist across deployments and restarts.
- No personal, filename, or image data may be exposed with the count.

### UF-38: Display the counter when no images have completed

#### Flow

1. The stored value is zero.
2. The landing page displays a truthful zero state, such as:

   > 0 images processed

3. The application does not substitute a fabricated marketing number.

### UF-39: Handle counter read failure

#### Flow

1. The landing page cannot retrieve the aggregate count.
2. The page continues to support upload and conversion.
3. The counter area is omitted or shows a neutral unavailable state.
4. The page must not display a stale value as live unless the cached nature is acceptable and defined.
5. The conversion pipeline remains independent of public counter display availability.

## 15. Navigation and recovery rules

### Refresh during upload

- The application may warn that an active upload will be interrupted.
- An incomplete upload is deleted.

### Refresh during configuration

- The application should restore the job and analyzed source when the temporary job token remains valid.
- Unsaved configuration may be restored from local state where practical.

### Refresh during processing

- The application restores the Processing screen from the job identifier.
- Polling resumes.
- The image job continues independently of the browser session.

### Refresh on results

- The application reloads the completed manifest while the job remains unexpired.

### Browser back navigation

- Returning from Processing to Configure must not submit a duplicate job.
- If conversion already started, configuration becomes read-only or requires a new job.
- Returning from Results to Configure must not mutate completed outputs.

### Lost temporary job access

- The application explains that the temporary session cannot access the job.
- It must not reveal whether a guessed job identifier exists.
- The user is directed to start again.

## 16. Accessibility behavior across flows

- Every interactive control has an accessible name.
- Drag and drop has a keyboard-accessible file-picker equivalent.
- Validation errors are linked to their fields.
- Focus moves to the error summary after a blocked submission.
- Screen changes set focus to the primary page heading.
- Upload and job-state changes use restrained live announcements.
- Code tabs use correct tab semantics.
- Copy confirmation is announced without stealing focus.
- Tables remain understandable on narrow screens or use an accessible card alternative.
- Cancellation confirmation is keyboard operable.
- Color is not the only indicator for format selection, warnings, savings, or failure.

## 17. Analytics events by flow

Analytics must not contain image contents, original filenames, EXIF values, signed URLs, or temporary access tokens.

| Flow event | When recorded |
| --- | --- |
| `landing_viewed` | Landing screen becomes visible |
| `upload_started` | Upload begins |
| `upload_cancelled` | User cancels an upload |
| `upload_validation_failed` | Preliminary or server validation fails |
| `upload_completed` | Source upload completes |
| `analysis_completed` | Valid source analysis is available |
| `configuration_submitted` | Valid conversion configuration is submitted |
| `conversion_started` | Worker begins processing |
| `conversion_completed` | Logical source job reaches Completed |
| `conversion_failed` | Job reaches Failed, categorized without sensitive details |
| `conversion_cancelled` | Job reaches Cancelled |
| `asset_downloaded` | An individual generated asset download starts |
| `package_downloaded` | ZIP download starts |
| `code_copied` | Code is copied, including snippet type |
| `job_expired_viewed` | User opens an expired job |

The processed-image counter is an operational aggregate, not an analytics estimate.

## 18. Flow acceptance criteria

### Upload

- A user can upload one valid JPEG, PNG, or WebP using drag and drop or the file picker.
- Unsupported files are rejected with supported-format guidance.
- SVG is explicitly rejected as outside the MVP.
- Upload cancellation removes partial data.
- The privacy statement is visible near the upload control.

### Configuration

- Recommendations are shown with explanations.
- At least one output format and one width are required.
- Invalid widths and quality values are blocked with field-level errors.
- Transparent input requires a background color before JPEG output.
- Upscaling requires explicit confirmation.
- Image role changes generated loading behavior.

### Processing

- The job runs outside the API process.
- Processing continues if the browser is refreshed or closed.
- The UI shows factual states.
- Duplicate submissions and retries do not create duplicate completed outputs.
- Failed and cancelled jobs do not increment the public counter.

### Results

- Every listed asset exists and is downloadable.
- File sizes and dimensions reflect actual outputs.
- HTML, Next.js, React, and Tailwind examples match the completed manifest.
- Role-based loading attributes are correct.
- The ZIP contains all expected assets and examples.

### Privacy and expiration

- Source and generated files are private.
- Signed downloads are time-limited.
- Expired jobs cannot serve deleted assets.
- The required privacy statement is explicit on the webpage.

### Counter

- The counter increments once per successful source-image job.
- Generated variants do not affect the count.
- The counter is durable and atomic.
- Retry and duplicate completion events are idempotent.
- The displayed value is truthful.

## 19. Recorded and open flow decisions

### Recorded decisions

- The Configure screen uses progressive sections.
- Users can revisit and edit completed sections before conversion.
- Configuration is autosaved locally because the MVP has no accounts.
- Local autosave stores non-sensitive settings only. It does not store image bytes, EXIF values, signed URLs, secrets, or permanent access credentials.
- Restored settings are revalidated against the current source image.

### Technical decisions now recorded

- Cancellation is disabled during Packaging.
- Safe transient failures retry automatically within a bounded limit.
- Signed download URLs are requested on demand and excluded from manifests.
- Code-path, alt-text, and `sizes` edits use the canonical code generator.
- The public counter uses a short 60-second cache.
- Results can reopen in the same browser through an HTTP-only anonymous session.
- General local preferences remain until reset, incompatible schema, or browser eviction.
