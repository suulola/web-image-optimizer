# MVP Scope and Future Feature List

## Web Image Optimizer

**Status:** Implementation baseline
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

**Included:** Drag-and-drop and file-picker upload, one JPEG/PNG/WebP per job, content-based validation, configurable limits (25 MiB displayed as 25 MB / 12,000 px / 80 MP defaults), corrupt and animated detection, progress, cancellation.

**Excluded:** Multiple/folder/URL upload, HEIC/TIFF/PSD/PDF/SVG/GIF input, clipboard paste, camera capture.

### 4.2 Source analysis

**Included:** Format, dimensions, aspect ratio, EXIF orientation, alpha detection, animation detection, color profile, preview, rule-based photo/graphic classification (advisory only).

**Excluded:** AI classification, subject/face detection, focal-point detection, content moderation, quality scoring.

### 4.3 Output formats

**Included:** AVIF, WebP, JPEG, PNG; multiple formats per job; transparency preservation; JPEG background color for transparent input; format-specific guidance.

**Excluded:** SVG, JPEG XL, GIF, animated formats, video (MP4/WebM).

### 4.4 Responsive resizing

**Included:** Presets at 400/800/1200/1600 px, custom widths, auto height calculation, aspect-ratio preservation, high-quality downsampling, dedup/sort, no upscaling by default (explicit confirmation required), and configurable defaults of 8 unique widths and 32 generated variants.

**Excluded:** Cropping (manual, smart, art-direction), focal-point controls, height-based resizing, fill/contain/cover, AI super-resolution.

### 4.5 Quality and optimization

**Included:** Quality presets (Balanced default: AVIF 50, WebP 75, JPEG 80, PNG lossless), optional numeric override, metadata removal by default, EXIF orientation correction, web-safe color handling.

**Excluded:** Perceptual quality targeting, side-by-side slider, encoder speed/chroma/lossless controls, user-defined metadata preservation. Final defaults require test-image validation before release.

### 4.6 Image role and loading guidance

**Included roles:** Hero/LCP, above-fold, below-fold, logo/icon — with lazy-load, fetch-priority, preload, width/height, alt-text, and SVG guidance.

**Excluded:** Automated Lighthouse/LCP detection, URL auditing, Core Web Vitals monitoring.

### 4.7 Processing jobs

**Included:** FastAPI API, separate pyvips/libvips worker, Redis queue and state, S3-compatible storage, 10 job states, polling-based updates, retries, timeouts, idempotency, cancellation.

**Excluded:** WebSocket/SSE updates, priority queues, paid tiers, multi-region, GPU, job history, user-configurable retention. Polling is sufficient because conversion jobs are short-lived.

### 4.8 Results and comparison

**Included:** Per-asset metrics (format, dimensions, size, % change), individual + ZIP download, best format per width, warnings, expiration timestamp.

**Excluded:** Visual comparison slider, SSIM/perceptual metrics, historical comparison, estimated bandwidth/CWV savings.

### 4.9 Generated code

**Included:** HTML `<picture>` and `<img>`, Next.js `Image`, React component, Tailwind markup — all with `srcset`, `sizes`, role-based loading, preload, copy-to-clipboard, and path/alt-text reminders. Correct JSX attributes (`srcSet`, `fetchPriority`).

**Excluded:** Vue, Svelte, Astro, Nuxt, CSS background-image, email markup, CMS snippets. All framework examples derive from the same canonical manifest.

### 4.10 Downloads and packaging

**Included:** Individual asset + complete ZIP download, `images/` and `examples/` directories, README, signed time-limited URLs, 24-hour retention, automatic cleanup.

**Excluded:** Permanent hosting, public URLs, custom ZIP structure, direct storage/CDN/GitHub publishing, email delivery.

### 4.11 Interface and accessibility

**Included:** 5 screens (Landing/upload, Configure, Processing, Results, Error/expired), responsive layouts, WCAG 2.2 AA target, keyboard access, screen-reader announcements, privacy statement near upload, processed-image counter.

**Excluded:** Native/desktop apps, browser extension, localization, dark mode (launch requirement), themes.

### 4.12 Privacy, security, and operations

**Included:** Private storage, random keys, content validation, path-traversal prevention, timeouts, rate limiting, signed downloads, worker isolation, secret management, cleanup, structured logs, health checks, monitoring, durable atomic counter.

**Excluded:** Formal compliance certification, enterprise audit logs, customer-managed encryption, data residency, SSO.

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

Extends the core workflow without changing the product model:

- **Visual comparison:** Interactive before/after at selected width and format
- **Saved local presets:** Format, width, quality preferences in browser storage (no account)
- **HEIC/HEIF input:** Common phone/design exports (requires codec licensing review)
- **Improved recommendations:** Warn on inefficient choices using observed output sizes
- **EXIF privacy controls:** Inspect and selectively preserve metadata; strip-all remains the default

### 11.2 Medium-term: Version 1.2–1.x

Supports repeat and larger workflows:

- **Batch processing:** Multiple source images, shared settings, combined package
- **Framework generators:** Vue, Svelte, Astro, Nuxt (same canonical manifest)
- **CSS background-image:** `image-set()` examples
- **Advanced quality:** Encoder speed, lossless modes, chroma subsampling, sharpen
- **Perceptual quality analysis:** Objective comparisons to guide quality selection
- **CLI:** Same conversion pipeline from the command line

### 11.3 Accounts and durable workflows: Version 2

Changes the data model — requires database, auth, and billing:

- User accounts, saved presets, job history, longer retention
- Saved projects with re-run and version comparison
- Team workspaces with roles and permissions
- Billing and usage plans

### 11.4 Integrations and publishing: Version 2+

Requires credential handling, permission scopes, and failure recovery:

- **Direct publishing:** S3, Cloudflare R2, Vercel Blob
- **CDN/image services:** Cloudinary, imgix, Vercel, Cloudflare Images
- **CMS:** WordPress, Contentful, Sanity, Strapi
- **Repository:** GitHub PR, directory export, manifest-based asset replacement

### 11.5 New asset types: Version 2+

Each new decoder increases attack surface and test requirements:

- **SVG optimization** (separate security pipeline)
- **Animated GIF → MP4/WebM** with poster image
- **Smart crop and focal point** (manual + attention-based)
- **Additional inputs:** TIFF, PSD preview, PDF rasterization, RAW formats

### 11.6 Platform and API: Later

- **Public API:** Keys, versioned endpoints, webhooks, quotas, SDKs
- **On-demand transformation:** URL-based, CDN-cached (distinct product model)
- **Multi-region processing:** Geography-based routing (demand-driven, not preemptive)

## 12. Future-feature decision framework

Prioritize by: user value, MVP usage evidence, pipeline reusability, and whether it introduces persistent data, new decoders, or third-party credentials. Features adding auth, billing, durable storage, new media types, or external publishing require a separate architecture and security review.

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

Moving a deferred feature into the MVP requires: identifying the user problem, justifying why MVP cannot validate without it, estimating implementation/testing impact, assessing new risks, and identifying which milestone is delayed. The default is to keep the current boundary.
