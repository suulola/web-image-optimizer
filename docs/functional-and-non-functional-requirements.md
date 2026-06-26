# Functional and Non-Functional Requirements

## Web Image Optimizer

**Status:** Implementation baseline
**Version:** 0.1  
**Last updated:** June 25, 2026  
**Related documents:**

- [Product Requirements Document](./product-requirements.md)
- [MVP Scope and Future Feature List](./mvp-scope-and-future-features.md)
- [User Flows](./user-flows.md)
- [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md)
- [Screen-Level UX Specification](./screen-level-ux-specification.md)
- [Technical System Specification](./technical-system-specification.md)
- [Test Plan and Test-Image Matrix](./test-plan-and-test-image-matrix.md)

## 1. Purpose

This document translates the product requirements and user flows into testable system requirements for the raster image optimization MVP.

Requirements use these terms:

- **Must:** Required for MVP release
- **Should:** Strongly preferred but may be deferred if it does not compromise safety or the core workflow
- **May:** Optional implementation choice

## 2. Scope and constraints

The MVP:

- Processes one raster source image per job
- Accepts JPEG, PNG, and WebP input
- Produces AVIF, WebP, JPEG, and PNG output
- Does not process SVG
- Uses server-side image processing
- Does not require user accounts
- Stores uploaded and generated files temporarily
- Uses progressive sections on the Configure screen
- Autosaves configuration locally in the browser

Local autosave applies to user configuration only. It must not persist source image bytes, generated image bytes, EXIF values, signed download URLs, secrets, or permanent job-access credentials.

## 3. Requirement conventions

Each requirement has:

- **ID:** Stable identifier
- **Priority:** MVP or Should
- **Requirement:** Expected behavior
- **Verification:** Primary validation method

Verification methods:

- **Automated test:** Unit, integration, API, or end-to-end test
- **Inspection:** Code, configuration, package, or UI review
- **Manual test:** Human validation of behavior or usability
- **Load test:** Performance under controlled concurrency
- **Security test:** Adversarial or defensive validation

## 4. Functional requirements

### 4.1 Landing page and trust

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-LND-001 | MVP | The landing page must explain that the product converts large raster images into optimized website assets and implementation code. | Inspection |
| FR-LND-002 | MVP | The landing page must list JPEG, PNG, and WebP as supported input formats. | Automated UI test |
| FR-LND-003 | MVP | The page must not imply that SVG input or processing is supported. | Inspection |
| FR-LND-004 | MVP | The page must display upload size, dimension, and pixel-count limits before upload. | Automated UI test |
| FR-LND-005 | MVP | The statement “Uploaded and generated files are private, temporary, and automatically deleted.” must appear near the upload control. | Automated UI test |
| FR-LND-006 | MVP | The page must provide access to the detailed retention policy and state the default 24-hour retention period. | Automated UI test |
| FR-LND-007 | MVP | The page must display the truthful number of successfully processed source images when the counter is available. | Integration test |
| FR-LND-008 | MVP | Counter unavailability must not prevent upload or conversion. | Integration test |

### 4.2 Image upload

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-UPL-001 | MVP | The user must be able to select one file through a standard file picker. | End-to-end test |
| FR-UPL-002 | MVP | The user must be able to upload one file through drag and drop. | End-to-end test |
| FR-UPL-003 | MVP | Dropping or selecting multiple files must produce a clear one-image-per-job error. | End-to-end test |
| FR-UPL-004 | MVP | The application must show upload progress when the client can measure it. | Manual test |
| FR-UPL-005 | MVP | The user must be able to cancel an active upload. | Integration test |
| FR-UPL-006 | MVP | Partial files from interrupted or cancelled uploads must be deleted. | Integration test |
| FR-UPL-007 | MVP | The server must determine file type from content and decoding, not only extension or client MIME type. | Security test |
| FR-UPL-008 | MVP | The default maximum upload size must be 25 MB and configurable by environment. | Automated test |
| FR-UPL-009 | MVP | The default maximum width or height must be 12,000 pixels and configurable by environment. | Automated test |
| FR-UPL-010 | MVP | The default maximum decoded image size must be 80 megapixels and configurable by environment. | Automated test |
| FR-UPL-011 | MVP | Unsupported, corrupt, animated, suspicious, or limit-exceeding files must be rejected before conversion. | Automated test |
| FR-UPL-012 | MVP | SVG input must be rejected with guidance to upload JPEG, PNG, or WebP. | Automated test |
| FR-UPL-013 | MVP | Animated input must be rejected with guidance that MP4 or WebM is preferable to animated GIF for website use. | Automated test |

### 4.3 Source analysis

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-ANL-001 | MVP | The server must return the safe display filename, actual format, byte size, width, and height. | API integration test |
| FR-ANL-002 | MVP | The server must calculate the aspect ratio. | Unit test |
| FR-ANL-003 | MVP | The server must detect EXIF orientation and account for it when reporting display dimensions. | Test-image matrix |
| FR-ANL-004 | MVP | The server must detect whether the image contains an alpha channel. | Test-image matrix |
| FR-ANL-005 | MVP | The server must detect animated input. | Test-image matrix |
| FR-ANL-006 | MVP | The server should report the color profile when available. | Test-image matrix |
| FR-ANL-007 | Should | The system should provide an explainable, rule-based photograph-or-graphic recommendation when reliable. | Unit test |
| FR-ANL-008 | MVP | The application must display a source preview without making the original source publicly accessible. | Security and end-to-end test |

### 4.4 Progressive configuration

The Configure screen must use progressive sections. A later section becomes available after the preceding required choices are valid, while completed sections remain reviewable and editable.

Recommended section order:

1. Source summary
2. Output formats
3. Responsive sizes
4. Quality and optimization
5. Image role and loading
6. Code preferences and review

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-CFG-001 | MVP | The Configure screen must present settings in progressive sections. | End-to-end test |
| FR-CFG-002 | MVP | Each section must show its purpose and validation state. | Manual test |
| FR-CFG-003 | MVP | Completing a section must reveal or enable the next required section. | End-to-end test |
| FR-CFG-004 | MVP | The user must be able to return to and edit any completed section before submitting conversion. | End-to-end test |
| FR-CFG-005 | MVP | Changing an earlier setting must update dependent later settings and warnings. | Integration test |
| FR-CFG-006 | MVP | The interface must present a final configuration summary before conversion. | Automated UI test |
| FR-CFG-007 | MVP | Conversion must remain blocked until all required sections are valid. | End-to-end test |
| FR-CFG-008 | MVP | Section progression must not trap keyboard or assistive-technology users. | Accessibility test |

### 4.5 Local configuration autosave

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-SAV-001 | MVP | Configuration changes must be autosaved locally without requiring an account. | End-to-end test |
| FR-SAV-002 | MVP | Autosaved data may include selected formats, widths, quality values, image role, `sizes`, code preferences, and non-sensitive UI progression state. | Inspection |
| FR-SAV-003 | MVP | Autosave must not store source or generated image bytes. | Security test |
| FR-SAV-004 | MVP | Autosave must not store EXIF values, signed URLs, secrets, or permanent access credentials. | Security test |
| FR-SAV-005 | MVP | Autosaved configuration must be scoped and versioned so incompatible future schemas can be discarded safely. | Unit test |
| FR-SAV-006 | MVP | The application must restore compatible configuration after a refresh in the same browser. | End-to-end test |
| FR-SAV-007 | MVP | Restored settings must be revalidated against the currently uploaded image. | Integration test |
| FR-SAV-008 | MVP | Invalid restored widths, transparency settings, or format combinations must be corrected or flagged rather than submitted silently. | Integration test |
| FR-SAV-009 | MVP | The user must be able to reset locally saved settings to defaults. | End-to-end test |
| FR-SAV-010 | Should | Autosave should be debounced to avoid unnecessary browser writes. | Inspection |
| FR-SAV-011 | MVP | If browser storage is unavailable, configuration must still work for the current page session. | End-to-end test |

### 4.6 Output format selection

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-FMT-001 | MVP | The user must be able to select one or more of AVIF, WebP, JPEG, and PNG. | End-to-end test |
| FR-FMT-002 | MVP | At least one output format must be selected. | Automated UI test |
| FR-FMT-003 | MVP | Every format option must include concise use-case and tradeoff guidance. | Inspection |
| FR-FMT-004 | MVP | The application must preselect formats using deterministic source-based rules. | Unit test |
| FR-FMT-005 | MVP | A transparent source must not silently lose transparency. | Test-image matrix |
| FR-FMT-006 | MVP | Selecting JPEG for transparent input must require a valid background color. | End-to-end test |
| FR-FMT-007 | MVP | Generated `picture` sources must order AVIF before WebP. | Unit test |
| FR-FMT-008 | MVP | The system must verify at startup that required production encoders are available. | Integration test |

### 4.7 Responsive widths

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-SIZ-001 | MVP | The application must offer 400, 800, 1200, and 1600 pixel width presets where valid. | Automated UI test |
| FR-SIZ-002 | MVP | Presets larger than the source width must not be selected automatically. | Unit test |
| FR-SIZ-003 | MVP | The user must be able to enter custom widths within configured limits. | End-to-end test |
| FR-SIZ-004 | MVP | The system must preserve aspect ratio and calculate output height. | Test-image matrix |
| FR-SIZ-005 | MVP | Duplicate widths must be removed and output widths sorted ascending. | Unit test |
| FR-SIZ-006 | MVP | At least one valid width must be selected. | Automated UI test |
| FR-SIZ-007 | MVP | Upscaling must be disabled by default. | Automated test |
| FR-SIZ-008 | MVP | A width larger than the source must require explicit confirmation. | End-to-end test |
| FR-SIZ-009 | MVP | The result manifest must identify outputs that were upscaled. | API integration test |
| FR-SIZ-010 | MVP | The default maximum number of unique output widths per job must be eight and configurable by environment. | API and end-to-end test |

### 4.8 Quality and metadata

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-QLT-001 | MVP | The application must provide recommended quality defaults for lossy formats. | Automated UI test |
| FR-QLT-002 | MVP | Initial defaults must be AVIF 50, WebP 75, and JPEG 80 unless test-image validation changes them before release. | Unit test |
| FR-QLT-003 | MVP | PNG output must use optimized lossless compression. | Test-image matrix |
| FR-QLT-004 | MVP | The user must be able to select presets and supported numeric quality values. | End-to-end test |
| FR-QLT-005 | MVP | The interface must explain that quality values are not directly equivalent across formats. | Inspection |
| FR-QLT-006 | MVP | EXIF orientation must be applied before metadata removal. | Test-image matrix |
| FR-QLT-007 | MVP | Generated outputs must remove unnecessary metadata, including EXIF metadata, by default. | Metadata inspection test |
| FR-QLT-008 | MVP | Generated output must preserve transparency when supported. | Test-image matrix |
| FR-QLT-009 | MVP | The system must apply web-safe color handling where required. | Test-image matrix |
| FR-QLT-010 | MVP | Per-field EXIF inspection and selective preservation must not be presented as an MVP capability. | Inspection |

### 4.9 Image role and loading strategy

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-ROL-001 | MVP | The user must select or confirm Hero/LCP, Above the fold, Below the fold, or Logo/icon. | End-to-end test |
| FR-ROL-002 | MVP | Hero/LCP output must not include lazy loading. | Unit test |
| FR-ROL-003 | MVP | Hero/LCP output must use high fetch priority. | Unit test |
| FR-ROL-004 | MVP | The application must offer selective preload guidance for Hero/LCP use. | Automated UI test |
| FR-ROL-005 | MVP | Above-the-fold output must load eagerly without automatically receiving high priority. | Unit test |
| FR-ROL-006 | MVP | Below-the-fold output must include `loading="lazy"` and `decoding="async"`. | Unit test |
| FR-ROL-007 | MVP | Logo/icon guidance must preserve transparency and recommend the original SVG when a vector source exists. | Inspection |

### 4.10 Job submission and processing

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-JOB-001 | MVP | The API must assign a non-sequential, unguessable job identifier or equivalent capability reference. | Security test |
| FR-JOB-002 | MVP | CPU-heavy conversion must execute in a separate worker, not the API request process. | Architecture inspection |
| FR-JOB-003 | MVP | The API must validate the complete conversion configuration before queueing. | API test |
| FR-JOB-004 | MVP | Duplicate conversion submission must not create duplicate logical jobs. | Integration test |
| FR-JOB-005 | MVP | The job must support Uploading, Analyzing, Ready for configuration, Queued, Processing, Packaging, Completed, Failed, Cancelled, and Expired states. | Unit test |
| FR-JOB-006 | MVP | The frontend must retrieve status through polling. | End-to-end test |
| FR-JOB-007 | MVP | The interface must show stage-based progress unless measurable progress is available. | Inspection |
| FR-JOB-008 | MVP | The user must be able to request cancellation while cancellation remains safe. | Integration test |
| FR-JOB-009 | MVP | The backend must confirm cancellation before the UI reports the job as Cancelled. | Integration test |
| FR-JOB-010 | MVP | Partial outputs from failed or cancelled jobs must not be downloadable. | Security test |
| FR-JOB-011 | MVP | Retryable failures must use bounded retries. | Integration test |
| FR-JOB-012 | MVP | Retries must be idempotent and must not create duplicate visible outputs. | Integration test |
| FR-JOB-013 | MVP | Processing must continue independently if the browser refreshes or closes. | End-to-end test |
| FR-JOB-014 | MVP | The API must reject configurations exceeding the configured maximum variant count; the default maximum must be 32 format-and-width variants. | API test |

### 4.11 Image conversion

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-CNV-001 | MVP | The worker must generate every valid selected format-and-width combination. | Test-image matrix |
| FR-CNV-002 | MVP | Generated filenames must follow `{sanitized-base-name}-{width}.{extension}`. | Unit test |
| FR-CNV-003 | MVP | JPEG output must consistently use the `.jpg` extension. | Unit test |
| FR-CNV-004 | MVP | Filenames must remove unsafe characters and prevent path traversal. | Security test |
| FR-CNV-005 | MVP | The worker must use high-quality downsampling. | Visual and test-image review |
| FR-CNV-006 | MVP | Output dimensions must match the completed manifest. | Automated test |
| FR-CNV-007 | MVP | The worker must enforce processing time and resource limits. | Load and security test |
| FR-CNV-008 | MVP | An individual encoder failure must result in a clear job failure or explicitly defined partial-failure behavior; silent omission is prohibited. | Integration test |

The MVP default is all-or-nothing completion: if any requested output cannot be generated, the job fails and no incomplete package is presented as successful.

### 4.12 Packaging

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-PKG-001 | MVP | A successful job must produce a ZIP package from the completed manifest. | Integration test |
| FR-PKG-002 | MVP | The ZIP must contain an `images/` directory with every generated image. | Automated ZIP inspection |
| FR-PKG-003 | MVP | The ZIP must contain HTML, Next.js, React, and Tailwind examples. | Automated ZIP inspection |
| FR-PKG-004 | MVP | The ZIP must contain a README with source summary, settings, loading guidance, expiration information, and customization reminders. | Automated ZIP inspection |
| FR-PKG-005 | MVP | The ZIP must not contain the original uploaded image unless a future requirement explicitly adds it. | Automated ZIP inspection |
| FR-PKG-006 | MVP | Missing files or manifest mismatches must prevent successful package completion. | Integration test |

### 4.13 Results

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-RES-001 | MVP | The Results screen must display original format, dimensions, and file size. | End-to-end test |
| FR-RES-002 | MVP | Each output must display filename, format, dimensions, file size, and percentage size change. | End-to-end test |
| FR-RES-003 | MVP | Outputs larger than the source must be reported honestly. | Automated test |
| FR-RES-004 | MVP | The page must display total package size. | Automated test |
| FR-RES-005 | MVP | The page must identify the smallest generated format at each width. | Unit test |
| FR-RES-006 | MVP | The page must display warnings such as transparency flattening or upscaling. | Integration test |
| FR-RES-007 | MVP | The page must display the exact expiration date and time in the user's locale. | End-to-end test |
| FR-RES-008 | MVP | The user must be able to start a new job without invalidating the current completed job before expiration. | End-to-end test |

### 4.14 Generated code

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-COD-001 | MVP | Generated code must be derived from the completed output manifest. | Unit test |
| FR-COD-002 | MVP | The application must generate standards-based responsive `picture` markup when appropriate. | Snapshot and markup validation |
| FR-COD-003 | MVP | The application must generate responsive `img` markup. | Snapshot and markup validation |
| FR-COD-004 | MVP | The application must generate a Next.js `Image` example. | Snapshot test |
| FR-COD-005 | MVP | The application must generate a reusable React component using valid JSX attributes. | Type and snapshot test |
| FR-COD-006 | MVP | The application must generate Tailwind-specific HTML and React examples. | Snapshot test |
| FR-COD-007 | MVP | Code must include actual generated dimensions, filenames, and selected `sizes`. | Unit test |
| FR-COD-008 | MVP | Code loading behavior must match the selected image role. | Unit test |
| FR-COD-009 | MVP | The application must prompt the user to customize asset paths and alt text. | Automated UI test |
| FR-COD-010 | MVP | The application must not invent descriptive alt text. | Inspection |
| FR-COD-011 | MVP | Empty `alt=""` must be explained as appropriate only for decorative images. | Inspection |
| FR-COD-012 | MVP | The user must be able to copy each code example. | End-to-end test |
| FR-COD-013 | MVP | Copy confirmation must not disrupt keyboard focus. | Accessibility test |
| FR-COD-014 | MVP | Editing a shared path, alt-text field, or `sizes` value should update all compatible code tabs consistently. | End-to-end test |

### 4.15 Downloads

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-DWL-001 | MVP | The user must be able to download each generated asset individually. | End-to-end test |
| FR-DWL-002 | MVP | The user must be able to download the complete ZIP. | End-to-end test |
| FR-DWL-003 | MVP | Downloads must use time-limited signed access or an equivalent authorized streaming mechanism. | Security test |
| FR-DWL-004 | MVP | The service must be able to issue a new signed URL while the job remains valid. | Integration test |
| FR-DWL-005 | MVP | Expired jobs must not issue new download access. | Security test |
| FR-DWL-006 | MVP | Download filenames must match the manifest. | Automated test |

### 4.16 Processed-image counter

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-CNT-001 | MVP | The counter must increment once when a logical source-image job reaches Completed. | Integration test |
| FR-CNT-002 | MVP | Generated variants must not increment the counter. | Integration test |
| FR-CNT-003 | MVP | Failed, rejected, cancelled, expired-before-completion, retry-duplicate, and test jobs must not increment the public count. | Integration test |
| FR-CNT-004 | MVP | Counter updates must be atomic and idempotent. | Concurrency test |
| FR-CNT-005 | MVP | The count must persist across deployments and restarts. | Integration test |
| FR-CNT-006 | MVP | The public endpoint must expose only the aggregate count. | Security test |
| FR-CNT-007 | MVP | The UI must display zero truthfully when no source jobs have completed. | Automated UI test |
| FR-CNT-008 | MVP | The counter must never be manually inflated or derived from analytics estimates. | Operational inspection |
| FR-CNT-009 | MVP | A job may be excluded as a synthetic test job only through an internal authenticated mechanism that is unavailable to public clients. | Security and integration test |

### 4.17 Expiration and cleanup

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-EXP-001 | MVP | Completed jobs must expire 24 hours after completion by default. | Time-controlled integration test |
| FR-EXP-002 | MVP | Retention duration must be configurable by environment. | Configuration test |
| FR-EXP-003 | MVP | Expiration must delete source files, generated files, ZIP files, and processing temporaries. | Integration test |
| FR-EXP-004 | MVP | Failed and cancelled jobs must schedule prompt deletion of partial files. | Integration test |
| FR-EXP-005 | MVP | Cleanup failures must retry and trigger operational alerts after configured thresholds. | Integration test |
| FR-EXP-006 | MVP | An expired job page must explain that files were deleted and cannot be restored. | End-to-end test |
| FR-EXP-007 | MVP | Expiration must not decrement the historical processed-image counter. | Integration test |

### 4.18 Errors and recovery

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| FR-ERR-001 | MVP | Errors must use plain language and state what the user can do next. | Inspection |
| FR-ERR-002 | MVP | Validation errors must identify the affected field or file condition. | End-to-end test |
| FR-ERR-003 | MVP | The UI must distinguish retryable failures from terminal failures. | Integration test |
| FR-ERR-004 | MVP | User-facing errors must not expose stack traces, paths, hostnames, secrets, or internal object keys. | Security test |
| FR-ERR-005 | MVP | A lost or invalid temporary job capability must not reveal whether another user's job exists. | Security test |

## 5. Non-functional requirements

### 5.1 Performance

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-PER-001 | MVP | Health and job-status API requests should have p95 server response time below 500 ms under expected MVP load, excluding client network latency. | Load test |
| NFR-PER-002 | MVP | Typical source analysis should complete within 3 seconds after upload for representative files. | Performance test |
| NFR-PER-003 | MVP | A typical conversion job should complete within 30 seconds on production-equivalent infrastructure. | Performance test |
| NFR-PER-004 | MVP | Job-state changes should become visible to the user within 2 seconds. | End-to-end performance test |
| NFR-PER-005 | MVP | The API must stream or spool uploads and must not require an entire maximum-size file to remain in application memory. | Architecture and load test |
| NFR-PER-006 | MVP | Worker concurrency must be capped based on CPU and memory benchmarks, especially for AVIF encoding. | Load test |
| NFR-PER-007 | Should | Landing-page counter retrieval should not materially delay initial page rendering. | Web performance test |

### 5.2 Reliability and data integrity

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-REL-001 | MVP | Job state transitions must be valid, atomic, and recoverable after process restarts. | Integration test |
| NFR-REL-002 | MVP | Job execution and counter increments must be idempotent. | Concurrency test |
| NFR-REL-003 | MVP | A Completed job must have a complete manifest, all declared assets, and a valid ZIP. | Integration test |
| NFR-REL-004 | MVP | A job must not be reported Completed before output storage and packaging succeed. | Integration test |
| NFR-REL-005 | MVP | Worker restarts must not permanently strand queued jobs. | Failure-injection test |
| NFR-REL-006 | MVP | Cleanup must be eventually consistent and observable, with retry on transient failure. | Failure-injection test |
| NFR-REL-007 | Should | The public service should target 99.5% monthly availability during the MVP stage, excluding announced maintenance. | Monitoring review |

### 5.3 Security

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-SEC-001 | MVP | All public traffic must use HTTPS in production. | Configuration inspection |
| NFR-SEC-002 | MVP | Uploads must be treated as untrusted input and validated by signature and decode. | Security test |
| NFR-SEC-003 | MVP | File size, dimensions, total pixels, processing duration, and worker resource use must be bounded. | Security and load test |
| NFR-SEC-004 | MVP | Storage objects must use randomized internal keys rather than user filenames as paths. | Inspection |
| NFR-SEC-005 | MVP | Object storage must be private by default. | Cloud configuration test |
| NFR-SEC-006 | MVP | Job access references must be unguessable and must not expose sequential IDs. | Security test |
| NFR-SEC-007 | MVP | Rate limits must protect upload, job creation, status, and download-signing endpoints. | Security test |
| NFR-SEC-008 | MVP | Workers must have only the storage and queue permissions required for processing. | Permission review |
| NFR-SEC-009 | MVP | Processing dependencies and base images must be scanned and patched regularly. | CI and operational inspection |
| NFR-SEC-010 | MVP | Logs must redact secrets, access tokens, signed URLs, and sensitive request data. | Security inspection |
| NFR-SEC-011 | MVP | ZIP creation must prevent archive path traversal. | Security test |
| NFR-SEC-012 | MVP | Browser-rendered filenames, errors, and metadata must be escaped against injection. | Security test |
| NFR-SEC-013 | MVP | A job identifier alone must not authorize access; every job operation must require a valid anonymous-session grant, and unauthorized and nonexistent jobs must produce equivalent safe responses. | Security test |
| NFR-SEC-014 | MVP | State-changing browser requests must enforce same-origin or explicitly allowlisted origins and reject cross-site request-forgery attempts. | Security test |
| NFR-SEC-015 | MVP | Production responses must apply an approved baseline of security headers including HSTS, Content Security Policy, MIME-sniffing prevention, frame restrictions, and a safe referrer policy. | Configuration and security test |

### 5.4 Privacy

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-PRI-001 | MVP | Uploaded and generated files must remain private and temporary. | Architecture and security test |
| NFR-PRI-002 | MVP | The webpage must state the privacy and deletion behavior explicitly near upload. | Automated UI test |
| NFR-PRI-003 | MVP | Generated outputs must remove unnecessary metadata by default. | Metadata inspection test |
| NFR-PRI-004 | MVP | Image content, original filenames, EXIF values, and signed URLs must not be sent to analytics. | Analytics inspection |
| NFR-PRI-005 | MVP | Local autosave must contain only non-sensitive configuration data. | Browser storage inspection |
| NFR-PRI-006 | MVP | Public counter data must not be linkable to users, files, jobs, or timestamps. | Security review |
| NFR-PRI-007 | MVP | The product must not claim that files are instantly deleted if the actual retention period is 24 hours. | Content inspection |

### 5.5 Accessibility

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-ACC-001 | MVP | The application must target WCAG 2.2 AA. | Accessibility audit |
| NFR-ACC-002 | MVP | All workflows must be operable with a keyboard. | Manual accessibility test |
| NFR-ACC-003 | MVP | Progressive configuration sections must expose headings, state, errors, and progression to assistive technology. | Screen-reader test |
| NFR-ACC-004 | MVP | Upload and processing state changes must use restrained, meaningful live announcements. | Screen-reader test |
| NFR-ACC-005 | MVP | Focus must move predictably after screen changes and blocked submissions. | Manual accessibility test |
| NFR-ACC-006 | MVP | Color must not be the only indicator of state, selection, warning, savings, or failure. | Inspection |
| NFR-ACC-007 | MVP | Code tabs must use accessible tab semantics and copy controls. | Accessibility test |
| NFR-ACC-008 | MVP | Responsive asset data must remain understandable on small screens and at 200% zoom. | Manual test |

### 5.6 Usability

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-USA-001 | MVP | A first-time user should complete a successful conversion without external documentation. | Usability test |
| NFR-USA-002 | MVP | Recommended settings must be selected by default and explained. | Inspection |
| NFR-USA-003 | MVP | The number of generated variants must be visible before conversion. | End-to-end test |
| NFR-USA-004 | MVP | Destructive or quality-affecting choices such as upscaling and transparency flattening must require explicit confirmation. | End-to-end test |
| NFR-USA-005 | MVP | Autosave and restoration must not surprise the user with settings that are invalid for a new source image. | Usability and integration test |
| NFR-USA-006 | Should | The user should be able to distinguish basic recommendations from advanced controls. | Usability test |

### 5.7 Browser and device compatibility

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-COM-001 | MVP | The application must support the latest two stable versions of Chrome, Edge, Firefox, and Safari at release time. | Cross-browser test |
| NFR-COM-002 | MVP | Core workflows must work on current mobile Safari and Chrome for Android. | Device test |
| NFR-COM-003 | MVP | File-picker upload must remain available where drag and drop is unsupported. | Cross-browser test |
| NFR-COM-004 | MVP | The interface must remain usable from 320 CSS pixels wide through standard desktop widths. | Responsive test |
| NFR-COM-005 | MVP | Local autosave failure or disabled browser storage must not block conversion. | Cross-browser test |

### 5.8 Scalability and resource control

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-SCL-001 | MVP | API instances and worker instances must be independently scalable. | Architecture inspection |
| NFR-SCL-002 | MVP | Queue depth must absorb short processing spikes without running CPU-heavy work in API instances. | Load test |
| NFR-SCL-003 | MVP | Worker concurrency must be configurable by environment. | Configuration test |
| NFR-SCL-004 | MVP | The system must apply per-job resource limits and bounded retries. | Load and failure test |
| NFR-SCL-005 | MVP | The counter implementation must handle concurrent completions without lost or duplicate increments. | Concurrency test |
| NFR-SCL-006 | Should | Storage and queue interfaces should remain provider-abstracted enough to replace the initial vendors without changing product behavior. | Architecture review |
| NFR-SCL-007 | MVP | Cumulative generated-image bytes and total temporary storage per job must be bounded by configurable limits; initial defaults are 256 MiB of generated images and 512 MiB of total job artifacts. | Load and integration test |

### 5.9 Maintainability

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-MNT-001 | MVP | API, worker, recommendation, code-generation, and storage responsibilities must be separated into testable modules. | Code review |
| NFR-MNT-002 | MVP | Conversion settings and job manifests must use versioned schemas. | Automated test |
| NFR-MNT-003 | MVP | Generated code examples must derive from one canonical completed manifest. | Code review |
| NFR-MNT-004 | MVP | Environment-specific limits and retention settings must not be hardcoded in business logic. | Code review |
| NFR-MNT-005 | MVP | Database or queue migrations must be reversible or safely forward-compatible. | Release-process review |
| NFR-MNT-006 | MVP | The repository must include automated formatting, linting, type checking, and tests for frontend and backend code. | CI inspection |
| NFR-MNT-007 | Should | Architecture decisions with material tradeoffs should be recorded in short decision records. | Documentation inspection |

### 5.10 Observability and operations

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-OBS-001 | MVP | API and worker services must expose health checks. | Integration test |
| NFR-OBS-002 | MVP | Logs must use structured fields including service, environment, job state, duration, and non-sensitive error category. | Log inspection |
| NFR-OBS-003 | MVP | Metrics must include upload failures, analysis failures, queue depth, job duration, conversion failures, cleanup failures, and counter update failures. | Monitoring inspection |
| NFR-OBS-004 | MVP | Alerts must cover unavailable services, sustained queue backlog, elevated failure rates, cleanup failures, and storage errors. | Alert test |
| NFR-OBS-005 | MVP | Error monitoring must separate user validation errors from server failures. | Monitoring inspection |
| NFR-OBS-006 | MVP | Operational logs and metrics must not include image contents, EXIF values, original filenames, or signed URLs. | Privacy inspection |

### 5.11 Data retention and lifecycle

| ID | Priority | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-DAT-001 | MVP | Source images, generated images, and packages must use a documented lifecycle ending in deletion. | Architecture inspection |
| NFR-DAT-002 | MVP | Default completed-job retention must be 24 hours. | Integration test |
| NFR-DAT-003 | MVP | Failed and cancelled job artifacts should be deleted sooner than completed-job artifacts. | Integration test |
| NFR-DAT-004 | MVP | Cleanup status must be observable and retryable. | Failure-injection test |
| NFR-DAT-005 | MVP | Local configuration data must be clearable by the user and invalidated when its schema becomes incompatible. | End-to-end test |
| NFR-DAT-006 | MVP | Object-storage versioning, replication, backups, and lifecycle rules must not retain source or generated file copies beyond the documented retention policy. | Cloud configuration and deletion test |

## 6. Data requirements

### 6.1 Temporary job record

The job record must support:

- Job identifier or capability reference
- Current state
- Created, updated, completed, and expiration timestamps
- Source object reference
- Safe display filename
- Source analysis
- Validated conversion configuration
- Output manifest
- ZIP object reference
- Retry and failure category
- Cancellation state
- Whether the public counter was incremented
- Schema version

The job record must not expose internal storage keys directly to the browser.

### 6.2 Local configuration record

The browser may store:

- Schema version
- Selected formats
- Selected widths
- Quality settings
- Image role
- Suggested or edited `sizes`
- Code-example preferences
- Progressive-section completion state
- Last update time

The browser must not store:

- Source image bytes
- Output image bytes
- EXIF values
- Signed download URLs
- Storage keys
- Server secrets
- Permanent job credentials

### 6.3 Completed output manifest

The manifest must include:

- Manifest version
- Safe source summary
- Selected settings
- One record per generated asset
- Filename
- Format
- Width and height
- Byte size
- Whether transparency is preserved or flattened
- Whether the output is upscaled
- Storage reference usable only by trusted backend components
- ZIP contents
- Expiration timestamp

Code generation and Results rendering must consume this manifest.

## 7. Business rules

| ID | Rule |
| --- | --- |
| BR-001 | One source image creates one logical job. |
| BR-002 | One completed source job increments the public counter once. |
| BR-003 | Generated variants never increment the public counter. |
| BR-004 | At least one output format and one output width are required. |
| BR-005 | Output widths preserve source aspect ratio. |
| BR-006 | Upscaling requires explicit confirmation. |
| BR-007 | Transparent input converted to JPEG requires a background color. |
| BR-008 | EXIF orientation is applied before metadata is removed. |
| BR-009 | A job is not Completed until all requested outputs and the ZIP exist. |
| BR-010 | Generated code references only completed manifest assets. |
| BR-011 | Files expire 24 hours after completion by default. |
| BR-012 | Local autosave is convenience state, not an account or durable cloud project. |
| BR-013 | SVG is outside the MVP input and processing boundary. |
| BR-014 | A job may contain at most the configured number of unique widths and format-width variants. |
| BR-015 | A job fails safely if generated images or total temporary artifacts exceed configured byte limits. |

## 8. Requirement traceability

| Product area | Functional requirement groups | Primary flow coverage |
| --- | --- | --- |
| Trust and privacy | FR-LND, FR-CNT, FR-EXP | UF-02, UF-34–UF-39 |
| Upload | FR-UPL, FR-ANL | UF-03–UF-10 |
| Configuration | FR-CFG, FR-SAV, FR-FMT, FR-SIZ, FR-QLT, FR-ROL | UF-11–UF-18 |
| Processing | FR-JOB, FR-CNV, FR-PKG | UF-19–UF-23 |
| Results | FR-RES, FR-DWL | UF-24–UF-27 |
| Code generation | FR-COD | UF-28–UF-33 |
| Errors and cleanup | FR-ERR, FR-EXP | UF-05–UF-09, UF-21–UF-23, UF-34–UF-36 |

## 9. Key decisions

- **Progressive Configure screen:** Sections revealed sequentially; completed sections remain editable; dependent settings recalculate on changes.
- **Local autosave:** Browser storage for non-sensitive settings only; degrades gracefully when unavailable.
- **All-or-nothing completion:** A package is successful only when every requested output and the ZIP exist.
- **Technical:** HTTP-only session cookie + Redis job grants; random job IDs (not bearer tokens); cancellation disabled after Packaging; bounded retries plus stale-job reconciliation; signed URLs on demand; 8-width/32-variant and artifact-byte limits; internal-only synthetic test exclusion; 60-second counter cache; PostgreSQL/WebSockets/direct-to-storage deferred.

## 10. Release gate

All MVP requirements must pass (or have approved exceptions), including security, privacy, accessibility, cleanup, idempotency, encoder verification, cross-browser autosave, test-image matrix coverage, and generated-code validation. Full release gates in the [Test Plan](./test-plan-and-test-image-matrix.md) §32.
