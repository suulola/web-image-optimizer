# MVP Scope and Future Feature List

## Web Image Optimizer

**Status:** Draft  
**Version:** 0.2  
**Last updated:** June 25, 2026  
**Related documents:**

- [Product Requirements Document](./product-requirements.md)
- [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md)
- [Screen-Level UX Specification](./screen-level-ux-specification.md)
- [Technical System Specification](./technical-system-specification.md)
- [Test Plan and Test-Image Matrix](./test-plan-and-test-image-matrix.md)

## 1. Purpose

This document defines the boundary of the first usable release and prioritizes features that may follow it.

The MVP must validate one central product assumption:

> A user will upload one large image and use the product to obtain a complete, optimized, responsive, and implementation-ready website image package.

Features that do not directly validate this workflow should not delay the first release.

## 2. MVP definition

The MVP is an unauthenticated web application that processes one raster image per job.

The user can:

1. Upload a JPEG, PNG, or WebP image.
2. Review the image's detected properties.
3. Select AVIF, WebP, JPEG, or PNG output.
4. Select responsive widths and quality settings.
5. Identify how the image will be used on the website.
6. Start a server-side conversion job.
7. Review generated assets and file-size savings.
8. Copy valid HTML, Next.js, React, and Tailwind implementation examples.
9. Download individual files or a ZIP package.

Uploaded and generated files are private, temporary, and automatically deleted.

The MVP processes raster images only. SVG upload, sanitization, optimization, generation, and raster-to-vector conversion are outside the MVP.

## 3. MVP user outcome

At the end of a successful job, the user must have:

- Optimized image files in the selected formats and widths
- Predictable filenames
- A summary of dimensions and file sizes
- A valid responsive `picture` example when multiple formats are generated
- A valid responsive `img` example
- Next.js `Image`, reusable React, and Tailwind CSS examples
- Loading guidance appropriate to the image role
- A downloadable ZIP containing the assets and code examples

If the product produces converted images but does not explain how to implement them, the MVP is incomplete.

## 4. MVP feature scope

### 4.1 Upload and validation

#### Included

- Drag-and-drop upload
- Standard file-picker upload
- One source image per job
- JPEG input
- PNG input
- WebP input
- Validation using decoded file contents
- Configurable upload, dimension, and pixel-count limits
- Corrupt-file detection
- Animated-image detection and rejection
- Upload progress
- Upload cancellation where supported
- Clear validation errors

#### Default limits

- Maximum file size: 25 MB
- Maximum width or height: 12,000 pixels
- Maximum decoded image size: 80 megapixels

#### Excluded

- Multiple-file upload
- Folder upload
- Upload by remote URL
- HEIC or HEIF input
- TIFF input
- PSD input
- PDF input
- SVG input
- GIF input beyond detecting and rejecting it
- Clipboard paste
- Camera capture

### 4.2 Source analysis

#### Included

- File format
- Filename
- File size
- Width and height
- Aspect ratio
- EXIF orientation
- Alpha-channel detection
- Animation detection
- Color profile inspection when available
- Preview image

#### Included as a simple rule-based capability

- Likely photograph versus likely graphic recommendation

This classification is advisory. The user remains able to choose any technically valid output.

#### Excluded

- AI-based image classification
- Subject detection
- Face detection
- Automatic focal-point detection
- Content moderation
- Duplicate-image detection
- Visual quality scoring

### 4.3 Output formats

#### Included

- AVIF
- WebP
- JPEG
- PNG
- Multiple selected formats in one job
- Transparency preservation where supported
- Configurable background color when flattening transparency into JPEG
- Format-specific explanatory text
- Format recommendations based on source properties

#### Excluded

- SVG generation
- SVG sanitization
- JPEG XL
- GIF output
- Animated WebP
- Animated AVIF
- MP4
- WebM
- Other video formats

### 4.4 Responsive resizing

#### Included

- Preset widths: 400, 800, 1200, and 1600 pixels
- Custom width entry
- Multiple widths per job
- Automatic output-height calculation
- Aspect-ratio preservation
- High-quality downsampling
- Automatic duplicate removal
- Width sorting
- No upscaling by default
- Optional upscaling after an explicit warning
- Removal of preset widths larger than the source

#### Excluded

- Manual cropping
- Smart cropping
- Art-direction crops
- Per-breakpoint aspect ratios
- Focal-point controls
- Height-based resizing
- Fill, contain, or cover canvas controls
- AI super-resolution

### 4.5 Quality and optimization

#### Included

- Recommended default quality for each lossy format
- Simple quality presets
- Optional numeric quality adjustment
- Metadata removal enabled by default
- EXIF orientation correction
- Web-safe color handling
- PNG lossless compression
- Format-specific warnings

Generated outputs have unnecessary metadata, including EXIF metadata, removed by default. The MVP does not include per-field EXIF inspection or preservation controls.

Initial defaults:

| Format | MVP default |
| --- | --- |
| AVIF | Quality 50 |
| WebP | Quality 75 |
| JPEG | Quality 80 |
| PNG | Lossless optimized compression |

The final values must be confirmed with a representative test-image suite before release.

#### Excluded

- Automatic perceptual quality targeting
- Side-by-side quality slider
- Encoder speed controls
- Chroma subsampling controls
- Color-profile selection
- Lossless AVIF controls
- Lossless WebP controls
- Format-specific expert settings
- User-defined metadata preservation

### 4.6 Image role and loading guidance

#### Included roles

- Hero or likely LCP image
- Above-the-fold image
- Below-the-fold image
- Logo or icon

#### Included guidance

- Whether to lazy-load
- Whether to use `fetchpriority="high"`
- Whether preload may be appropriate
- Why width and height should be included
- Why meaningful alt text is required
- When an original vector asset is preferable

#### Excluded

- Automated Lighthouse analysis
- Automatic LCP detection from a live website
- URL-based page auditing
- Core Web Vitals monitoring
- Personalized performance scoring

### 4.7 Processing jobs

#### Included

- FastAPI API
- Separate image-processing worker
- pyvips and libvips conversion pipeline
- Redis-backed queue and temporary job state
- S3-compatible private object storage
- Job identifier
- Polling-based job status
- Explicit job states
- Retry for selected transient failures
- Job timeout
- Idempotency or duplicate-execution protection
- Status-based progress
- Cancellation before processing completes where feasible

MVP job states:

- Uploading
- Analyzing
- Ready for configuration
- Queued
- Processing
- Packaging
- Completed
- Failed
- Cancelled
- Expired

#### Excluded

- WebSocket updates
- Server-sent event updates
- Priority queues
- Paid processing tiers
- Multi-region workers
- GPU processing
- User-visible job history
- User-configurable job retention

Polling is sufficient for the MVP because conversion jobs are short-lived and the additional complexity of persistent realtime connections does not validate the core product assumption.

### 4.8 Results and comparison

#### Included

- Original file metadata
- Generated asset list
- Filename
- Format
- Width and height
- File size
- Percentage size reduction
- Individual download
- Total generated package size
- Best-performing generated format at each width
- Warning when an output is larger than the source
- Job expiration timestamp

#### Excluded

- Interactive visual comparison slider
- Structural Similarity Index measurement
- Perceptual quality metrics
- Historical comparison across jobs
- Estimated bandwidth-cost savings
- Estimated Core Web Vitals improvement

### 4.9 Generated code

#### Included

- Responsive `picture` markup
- Responsive `img` markup
- `srcset`
- Suggested `sizes`
- Explicit width and height
- Role-based loading attributes
- Optional preload example for hero/LCP use
- Copy-to-clipboard action
- Reminder to customize asset paths
- Reminder to write meaningful alt text
- Next.js `Image` example
- Reusable React `picture` component
- Tailwind-specific HTML and React markup
- Correct JSX attributes such as `srcSet`, `className`, and `fetchPriority`
- Explanation of how Next.js runtime optimization relates to the generated static assets

#### Excluded

- Nuxt Image
- Vue component generation
- Svelte component generation
- Astro component generation
- CSS background-image examples
- Email-compatible image markup
- CMS-specific snippets

Standards-based HTML remains the canonical output. Framework-specific examples must be generated from the same job manifest so filenames, dimensions, and loading behavior remain consistent.

### 4.10 Downloads and packaging

#### Included

- Download each generated asset
- Download a complete ZIP package
- `images/` directory in the ZIP
- `examples/` directory in the ZIP
- Plain-text package README
- Predictable safe filenames
- Signed, time-limited download URLs
- 24-hour default retention
- Automatic cleanup
- Next.js, React, and Tailwind examples in the ZIP

#### Excluded

- Permanent hosting
- Public asset URLs
- Custom ZIP structure
- Direct upload to the user's storage provider
- GitHub repository export
- Deployment to a CDN
- Email delivery

### 4.11 Interface and accessibility

#### Included screens

- Landing and upload
- Configure
- Processing
- Results
- Error
- Expired job

#### Included requirements

- Responsive desktop and mobile layouts
- Keyboard-accessible controls
- Accessible upload alternative
- Screen-reader status announcements
- Clear focus states
- Labels and descriptions for controls
- Accessible errors
- Code copy controls
- Public count of successfully processed source images
- Prominent upload-page statement: “Uploaded and generated files are private, temporary, and automatically deleted.”
- WCAG 2.2 AA target

#### Excluded

- Native mobile application
- Desktop application
- Browser extension
- Localization
- Dark mode as a release requirement
- User-selectable themes

### 4.12 Privacy, security, and operations

#### Included

- Private object storage
- Random internal storage keys
- File-signature and decode validation
- Path traversal prevention
- Processing timeouts
- Resource limits
- Rate limiting
- Signed downloads
- Worker isolation
- Secret management
- File cleanup
- Structured application logs
- Health checks
- Error monitoring
- Basic operational metrics
- Durable atomic processed-image counter
- Counter persistence across deployments and service restarts

#### Excluded

- Formal compliance certification
- Enterprise audit logs
- Customer-managed encryption keys
- Data residency selection
- Single sign-on
- Organization-level policies

## 5. MVP product decisions

The following decisions close open scope questions for the first release:

| Question | MVP decision | Reason |
| --- | --- | --- |
| Accounts | No accounts | Removes authentication, persistence, and account-recovery work. |
| Batch processing | One source image per job | Keeps the main workflow and resource controls simple. |
| Input formats | JPEG, PNG, and WebP | Covers common website source assets. |
| Output formats | AVIF, WebP, JPEG, and PNG | Covers modern delivery, fallback, lossless graphics, and transparency. |
| Live job updates | Polling | Reliable and sufficient for short jobs. |
| Storage | Temporary private object storage | Supports worker separation without becoming a hosting product. |
| Retention | 24 hours | Gives users time to download while limiting storage and privacy exposure. |
| Code output | HTML, Next.js, React, and Tailwind | Supports both browser fundamentals and the primary developer workflows targeted by the product. |
| `sizes` handling | Recommended preset with editable text | A universal perfect value cannot be inferred without the page layout. |
| Quality controls | Presets plus optional numeric values | Gives beginners a safe path without blocking experienced users. |
| Visual comparison | Not required for MVP | Useful, but not necessary to validate the website-ready package workflow. |
| HEIC/HEIF | Deferred | Adds codec and deployment complexity without being central to web delivery. |
| Processed-image counter | Count successful source jobs only | Provides a truthful trust signal without inflating the number through generated variants. |
| SVG | No SVG processing | SVG requires a separate sanitization and security pipeline. |
| Configure layout | Progressive sections | Reduces decision density while keeping completed choices reviewable. |
| Configuration persistence | Local browser autosave | Preserves settings without introducing accounts or durable cloud projects. |

## 6. MVP technical boundary

The initial production system consists of:

```text
Browser
  |
  | HTTPS
  v
Next.js frontend
  |
  v
FastAPI API
  | \
  |  \--> Private S3-compatible object storage
  |
  \----> Redis queue and job state
             |
             v
       Python image worker
       pyvips + libvips
             |
             v
       Generated files and ZIP
```

### Required services

- Frontend web application
- FastAPI service
- Redis
- Image-processing worker
- S3-compatible object storage
- Automated cleanup task
- Logging and error monitoring

### Not required for the MVP

- PostgreSQL
- Authentication provider
- Billing provider
- Email provider
- CDN transformation service
- Kubernetes
- Multiple worker regions

A relational database should not be introduced until durable users, projects, billing records, or long-lived job history require it.

## 7. Suggested implementation sequence

### Milestone 1: Conversion proof

Goal: prove the image toolchain and container image.

- Load JPEG, PNG, and WebP with pyvips
- Read dimensions, orientation, and alpha status
- Resize while preserving aspect ratio
- Export AVIF, WebP, JPEG, and PNG
- Verify encoder availability at startup
- Produce a deterministic filename
- Measure processing time and memory

Exit condition: the service can reliably generate valid outputs from the test-image matrix.

### Milestone 2: Processing API

Goal: prove the asynchronous server-side pipeline.

- Create upload and job APIs
- Add validation and limits
- Add private object storage
- Add Redis queue
- Add worker lifecycle
- Add status polling
- Add retry and timeout behavior
- Add cleanup

Exit condition: a client can upload an image, submit a job, poll it, and download generated assets.

### Milestone 3: User workflow

Goal: complete the core product experience.

- Build upload screen
- Display source analysis
- Build format and width selectors
- Build quality and role controls
- Display processing states
- Display result metrics
- Add individual downloads

Exit condition: a first-time user can complete a conversion without direct assistance.

### Milestone 4: Website-ready package

Goal: deliver the product's differentiating value.

- Generate `picture` markup
- Generate responsive `img` markup
- Generate Next.js `Image` markup
- Generate reusable React components
- Generate Tailwind-specific HTML and React markup
- Generate preload guidance
- Create ZIP structure
- Add package README
- Add code-copy interactions

Exit condition: downloaded code references exactly the assets produced by the job.

### Milestone 5: Hardening and launch

Goal: make the system safe and operable.

- Complete security tests
- Complete accessibility review
- Complete test-image matrix
- Benchmark AVIF concurrency
- Add rate limits
- Add monitoring and alerts
- Test cleanup and expiration
- Test failure recovery
- Write privacy and retention copy

Exit condition: all launch-blocking acceptance criteria pass.

## 8. Launch-blocking requirements

The MVP must not launch publicly if any of the following are unresolved:

- File validation can be bypassed.
- Decompression-bomb limits are absent or ineffective.
- CPU-heavy conversion runs in the API process.
- Job execution can create uncontrolled duplicate work.
- Temporary files are not reliably deleted.
- Download URLs expose private assets indefinitely.
- Generated code references missing files.
- EXIF orientation produces incorrectly rotated output.
- Transparency is silently lost.
- Resource limits allow one job to exhaust the service.
- Core workflows cannot be completed with a keyboard.
- Encoder availability differs between test and production environments.

## 9. MVP release criteria

The MVP is release-ready when:

- All PRD acceptance criteria pass.
- The supported input and output matrix passes automated tests.
- Representative images produce valid files in every supported output format.
- Generated HTML passes markup validation.
- ZIP contents match the completed job manifest.
- Job retries do not create duplicate user-visible assets.
- Expired files can no longer be downloaded.
- Cleanup has been tested after successful, failed, and cancelled jobs.
- Conversion limits have been tested with oversized and malicious samples.
- AVIF worker concurrency has been load-tested on production-equivalent infrastructure.
- Error monitoring and basic operational alerts are active.
- User-facing privacy and retention information is published.
- The exact privacy statement is visible near the upload control.
- The processed-image counter is durable, auditable, and increments once per successful source job.

## 10. Features intentionally excluded from MVP

The following features are explicitly deferred and should not be added opportunistically during MVP development:

- Authentication and accounts
- Batch jobs
- Saved presets
- Conversion history
- Permanent asset hosting
- Public API
- Billing
- SVG processing
- Animated image or video processing
- HEIC/HEIF input
- Smart crop
- Live website performance analysis
- Third-party publishing integrations
- AI-generated recommendations
- Localization

Adding one of these features requires a scope review because it changes the product, security, data, or infrastructure boundary.

## 11. Future feature prioritization

Future work is grouped by expected product value and dependency order. Priority labels are directional and should be revised using MVP analytics and user research.

### 11.1 Near-term: Version 1.1

These features extend the core workflow without changing the product model substantially.

#### Visual before-and-after comparison

Provide an interactive source/output comparison at a selected width and format.

Reason to prioritize:

- Builds trust in quality settings
- Helps users select compression levels

Constraints:

- Preview must not imply quality at a different rendered size.
- Large previews must not significantly increase page bandwidth.

#### Saved local presets

Store format, width, quality, and loading preferences in browser storage without requiring an account.

Reason to prioritize:

- Helps repeat users
- Avoids authentication and persistent backend data

#### HEIC/HEIF input

Allow common phone and design-export images to be used as source files.

Reason to prioritize:

- Expands input usefulness

Constraints:

- Confirm codec licensing and container support.
- Add orientation and color-profile test coverage.

#### Improved recommendations

Refine the deterministic recommendation rules using observed output size and source characteristics.

Examples:

- Warn when PNG output is substantially larger than WebP.
- Suggest dropping a format that produces no meaningful savings.
- Recommend a smaller maximum width based on source dimensions.

#### EXIF privacy controls

Add user-selectable metadata handling:

- Inspect detected EXIF categories before conversion.
- Clearly identify potentially sensitive location, timestamp, device, owner, and camera serial-number metadata.
- Offer “strip all metadata” as the recommended default.
- Allow selective preservation of safe fields when a user explicitly opts in.
- Show how much metadata contributes to file size where measurable.
- Confirm in the results whether sensitive metadata was removed.

The system must never display sensitive EXIF values in public logs, analytics, URLs, or the processed-image counter.

### 11.2 Medium-term: Version 1.2–1.x

These features improve repeat usage and support broader development workflows.

#### Batch processing

- Upload multiple source images
- Apply shared settings
- Show per-image progress and errors
- Download one combined package

Dependencies:

- Stronger job manifests
- Aggregate resource limits
- Batch cancellation semantics
- More capable packaging and cleanup

#### Framework code generators

- Vue
- Svelte
- Astro
- Nuxt Image

Each generator must be based on the same canonical job manifest to prevent inconsistent filenames or loading behavior.

#### CSS background-image guidance

Generate `image-set()` examples for cases where a background image is technically necessary.

The interface should continue to recommend semantic `img` or `picture` markup for meaningful content.

#### Advanced quality controls

- Encoder effort/speed
- Lossless modes
- Chroma subsampling where supported
- Sharpen-after-resize
- Metadata selection

These controls should remain behind an advanced section.

#### Perceptual quality analysis

Show objective or perceptual comparisons between outputs at different quality settings.

Potential uses:

- Recommend a quality target
- Identify diminishing returns
- Avoid excessively aggressive compression

#### CLI

Provide the same conversion manifest and output package from a command-line tool.

Dependencies:

- Stable public job configuration schema
- Reusable conversion core
- Versioned output manifest

### 11.3 Accounts and durable workflows: Version 2

These features change the data model and introduce long-lived user data.

#### User accounts

- Authentication
- Profile
- Saved presets
- Job history
- Longer retention

#### Saved projects

- Group related assets
- Re-run a conversion with new settings
- Compare versions
- Re-download previous packages

#### Team workspaces

- Shared projects
- Roles and permissions
- Team presets
- Usage visibility

#### Billing and usage plans

- Free limits
- Paid processing quota
- Larger files
- Batch limits
- Longer retention
- Priority processing

Dependencies:

- Durable database
- Authentication
- Usage metering
- Billing provider
- Abuse and refund policies

### 11.4 Integrations and publishing: Version 2+

#### Direct publishing

- Amazon S3
- Cloudflare R2
- Vercel Blob
- User-selected S3-compatible storage

#### CDN and image-service integrations

- Cloudinary
- imgix
- Vercel Image Optimization
- Cloudflare Images

#### CMS integrations

- WordPress
- Contentful
- Sanity
- Strapi

#### Repository integrations

- GitHub pull request
- Download as a repository-ready directory
- Replace local source assets using a manifest

These integrations require explicit credential handling, permission scopes, auditability, and failure recovery.

### 11.5 New asset types and transformations: Version 2+

#### SVG optimization

- Sanitize untrusted SVG
- Remove editor metadata
- Minify paths and markup
- Preserve accessibility information
- Display before-and-after size

SVG must use a separate security pipeline from raster images.

#### Animated GIF replacement

- Detect animation
- Generate MP4
- Generate WebM
- Provide accessible `video` markup
- Optionally generate a poster image

#### Smart crop and focal point

- Manual focal point
- Attention-based crop suggestion
- Per-breakpoint art direction
- Separate mobile and desktop crops

#### Additional input formats

- TIFF
- PSD preview extraction
- PDF page rasterization
- RAW image formats

Each new decoder increases attack surface and test requirements.

### 11.6 Platform and API: Later

#### Public conversion API

- API keys
- Versioned endpoints
- Webhooks
- Usage quotas
- Idempotency keys
- SDKs
- API documentation

#### On-demand transformation service

Transform and cache images from URL parameters at request time.

This is a distinct product model from the initial upload-and-download workflow and requires:

- CDN integration
- Cache-key design
- Origin protection
- Signed transformation URLs
- Abuse controls
- Predictable billing

#### Webhooks

Notify external systems when long-running jobs complete or fail.

#### Multi-region processing

Route uploads and workers by geography for latency, resilience, or data residency.

This should be driven by measured demand rather than added preemptively.

## 12. Future-feature decision framework

A proposed feature should be prioritized using these questions:

1. Does it help users produce better website assets?
2. Does MVP usage data show demand?
3. Does it improve conversion completion, download rate, or repeat use?
4. Can it reuse the existing job manifest and processing pipeline?
5. Does it add persistent user data?
6. Does it introduce a new untrusted file decoder?
7. Does it require third-party credentials?
8. Does it materially increase CPU, storage, or support costs?
9. Can it be released independently?
10. What new failure and cleanup paths does it introduce?

Features that add authentication, billing, durable storage, new media types, or external publishing must receive a separate architecture and security review.

## 13. Proposed roadmap summary

| Phase | Primary outcome | Candidate features |
| --- | --- | --- |
| MVP | Validate the website-ready image package | Single raster upload, AVIF/WebP/JPEG/PNG, responsive widths, HTML/Next.js/React/Tailwind code, ZIP, processed-image counter |
| 1.1 | Improve developer fit and confidence | Visual comparison, local presets, HEIC input, EXIF privacy controls |
| 1.x | Support repeat and larger workflows | Batch jobs, framework snippets, advanced controls, CLI |
| 2.0 | Add durable customer workflows | Accounts, projects, history, teams, billing |
| 2.x | Connect publishing systems | Storage, CDN, CMS, and repository integrations |
| Later | Expand into an image platform | Public API, on-demand transformations, multi-region processing |

## 14. Scope-change process

Before moving a deferred feature into the MVP:

1. Identify the user problem it solves.
2. Explain why the current MVP cannot validate the product without it.
3. Estimate implementation and testing impact.
4. Identify new security, privacy, and operational risks.
5. Identify which existing milestone will be delayed.
6. Update this document and the PRD.

The default decision is to keep the current MVP boundary unless the added feature is necessary for the central upload-to-website-package workflow.
