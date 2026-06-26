# Product Requirements Document

## Web Image Optimizer

**Status:** Implementation baseline
**Version:** 0.2  
**Last updated:** June 25, 2026  
**Primary platform:** Web  
**Processing model:** Server-side  
**Related rule specification:** [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md)
**Related UX specification:** [Screen-Level UX Specification](./screen-level-ux-specification.md)
**Related technical specification:** [Technical System Specification](./technical-system-specification.md)
**Related test plan:** [Test Plan and Test-Image Matrix](./test-plan-and-test-image-matrix.md)

## 1. Product summary

Web Image Optimizer is a web application that converts large source images into production-ready website assets.

A user uploads an image, selects output formats and responsive widths, and receives optimized files, implementation code, and loading recommendations. The product is intended to help developers and website owners improve page speed and Core Web Vitals without requiring detailed knowledge of image encoding or responsive image markup.

The product is not only a format converter. Its primary value is generating a complete, website-ready image package.

## 2. Problem statement

Preparing images for the web currently requires several disconnected decisions and tools:

- Choosing suitable image formats
- Selecting compression quality
- Creating multiple responsive sizes
- Preserving transparency when required
- Avoiding accidental image upscaling
- Writing correct `picture`, `srcset`, and `sizes` markup
- Selecting the correct loading strategy
- Packaging and naming all generated files consistently

Users often upload a single oversized JPEG or PNG directly to a website. This increases page weight, slows rendering, and can negatively affect Largest Contentful Paint and other performance metrics.

Existing converters commonly produce one converted file but do not explain how to use it correctly in a website.

## 3. Product vision

Enable a user to turn one large source image into a complete set of optimized, responsive, and implementation-ready website assets in a few minutes.

## 4. Goals

### 4.1 MVP goals

- Accept common raster image uploads.
- Analyze the source image and display useful metadata.
- Recommend output formats based on image characteristics.
- Allow users to choose output formats.
- Explain the use case and tradeoffs of each format.
- Generate multiple responsive image widths.
- Allow users to configure compression quality.
- Process conversions on the server.
- Show generated file sizes and savings.
- Generate valid HTML for `picture` and responsive `img` elements.
- Generate Next.js `Image`, reusable React, and Tailwind CSS examples.
- Generate loading recommendations based on the image's role.
- Allow individual asset downloads and a ZIP download.
- Delete uploaded and generated files automatically after a defined retention period.
- Display a truthful count of successfully processed source images.

### 4.2 Success criteria

- A first-time user can complete a conversion without external guidance.
- Generated assets are materially smaller than the source when optimization is possible.
- Generated HTML references the correct filenames and dimensions.
- The service does not upscale an image unless the user explicitly enables it.
- Large or expensive conversions do not block API request handling.
- Failed jobs produce understandable recovery guidance.

## 5. Non-goals for the MVP

- User accounts and authentication
- Saved projects or permanent asset hosting
- Real-time CDN image transformation
- Cloudinary, imgix, or CMS publishing integrations
- Full image editing such as filters, drawing, or background removal
- Raster-to-vector conversion
- SVG input or processing
- SVG creation from raster uploads
- SVG sanitization and optimization
- Animated GIF-to-video conversion
- Video transcoding
- Batch upload of multiple source images
- Team collaboration
- Public conversion API access

These items may be considered after the core conversion workflow is validated.

## 6. Target users

### 6.1 Primary users

#### Frontend developers

Developers who need optimized responsive assets and correct implementation code without manually running image tools.

#### Designers and no-code website builders

Users who export large assets from design software and need smaller website-ready versions.

#### Small business owners and content managers

Non-specialists who maintain websites and need guidance about formats, dimensions, and loading behavior.

### 6.2 User needs

- “I want to reduce image file size without visibly damaging quality.”
- “I need AVIF and WebP versions with a safe fallback.”
- “I need several widths for responsive layouts.”
- “I do not know which format is appropriate.”
- “I need code I can paste into my website.”
- “I need to know whether this image should be lazy-loaded.”

## 7. Product principles

- **Recommend, then allow control:** Provide sensible defaults while allowing users to override them.
- **Explain decisions:** Format and loading options must include concise, practical guidance.
- **Prevent harmful defaults:** Do not upscale by default or recommend PNG for photographic content.
- **Keep implementation connected to output:** Generated code must always match the actual files.
- **Protect user data:** Files are temporary and should not be publicly discoverable.
- **Make progress visible:** Uploading, conversion, packaging, and failure states must be clear.

## 8. Primary user journey

1. The user opens the application.
2. The user uploads one supported image.
3. The application validates the file and creates a conversion job.
4. The server analyzes the image.
5. The application displays:
   - Preview
   - Original filename
   - Format
   - File size
   - Pixel dimensions
   - Aspect ratio
   - Transparency status
6. The application recommends formats and responsive widths.
7. The user chooses:
   - Output formats
   - Responsive widths
   - Quality settings
   - Image role/loading strategy
8. The user starts conversion.
9. The application displays conversion progress.
10. The application displays the generated assets and file-size savings.
11. The application generates implementation code.
12. The user downloads individual files or the complete ZIP package.

## 9. Functional requirements

The complete testable requirements are defined in the [Functional and Non-Functional Requirements](./functional-and-non-functional-requirements.md) document (241 requirements with stable IDs for traceability).

Key capabilities at a glance:

- **Upload:** Drag-and-drop or file picker; one image per job; JPEG, PNG, WebP input; content-based validation; configurable limits (25 MiB displayed as 25 MB / 12,000 px / 80 MP defaults)
- **Analysis:** Actual format, dimensions, aspect ratio, transparency, EXIF orientation, color profile, animation detection, rule-based photo/graphic classification
- **Format selection:** AVIF, WebP, JPEG, PNG output; source-based defaults; transparency-to-JPEG requires background color
- **Responsive widths:** Presets at 400/800/1200/1600 px; custom widths; no upscaling by default; aspect ratio preserved; default limits of 8 unique widths and 32 variants
- **Quality:** Lossy defaults (AVIF 50, WebP 75, JPEG 80); PNG lossless; metadata stripped; EXIF orientation applied first
- **Image role:** Hero/LCP, above-fold, below-fold, logo/icon — controls loading attributes and preload guidance
- **Processing:** Async worker jobs with 10 defined states; polling-based status; cancellation support; bounded retries
- **Results:** Per-asset file size and savings; best format per width; warnings for upscaling or transparency flattening
- **Naming:** `{sanitized-base-name}-{width}.{extension}` with `.jpg` for JPEG
- **Generated code:** HTML `<picture>`, responsive `<img>`, Next.js `Image`, React component, Tailwind markup — all derived from the completed manifest
- **ZIP package:** All generated images, code examples, and a README
- **Processed-image counter:** Durable, atomic, truthful count of successful source jobs

## 10. Recommendation rules

The complete deterministic recommendation engine — format selection, width algorithms, quality presets, fallback logic, and code-generation rules — is defined in the [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md).

Core principle: recommendations are advice, not guarantees. The engine is deterministic and explainable. Users can override any technically valid choice.

## 11. Error handling

Every error must explain what happened in plain language, indicate whether retrying may help, and suggest a corrective action. Errors must never expose stack traces, storage paths, secrets, or internal hostnames. See FR-ERR requirements in the [Functional Requirements](./functional-and-non-functional-requirements.md) and error states in the [UX Specification](./screen-level-ux-specification.md).

## 12. Security and privacy requirements

Files are private, temporary, and automatically deleted (24-hour default retention). The upload page must display: **”Uploaded and generated files are private, temporary, and automatically deleted.”**

Key controls: content-based validation, randomized storage keys, time-limited signed downloads, rate limiting, worker isolation, dependency patching, and no logging of image contents or signed URLs. Full security architecture is in the [Technical System Specification](./technical-system-specification.md) §21–22; testable requirements are NFR-SEC and NFR-PRI in the [Functional Requirements](./functional-and-non-functional-requirements.md).

## 13. Accessibility requirements

Target: WCAG 2.2 AA. All controls keyboard accessible, drag-and-drop has a file-picker alternative, states announced to assistive technology, no color-only indicators. Detailed requirements: NFR-ACC in the [Functional Requirements](./functional-and-non-functional-requirements.md); interaction details in the [UX Specification](./screen-level-ux-specification.md) §13.

## 14. Performance and reliability requirements

Initial targets: API p95 < 500 ms, analysis < 3 s, typical conversion < 30 s, status updates visible within 2 s. CPU-heavy encoding runs in workers only. Failed jobs are retryable for transient failures. All processing is idempotent. Targets must be validated against representative images before launch.

## 15. Analytics and product metrics

Track privacy-conscious lifecycle events (upload, conversion, download, code copy) without collecting image content or original filenames. Primary success metrics: conversion completion rate, ZIP download rate, code copy rate, median file-size reduction, and percentage of users accepting defaults.

## 16. MVP screens

Five primary screens: **Landing/upload**, **Configure**, **Processing**, **Results**, and **Error/expired**. Detailed layout, content, states, and interaction behavior are defined in the [Screen-Level UX Specification](./screen-level-ux-specification.md).

## 17. Dependencies and assumptions

- The backend will use FastAPI.
- Image transformations will use pyvips backed by libvips.
- CPU-heavy work will run in separate worker processes.
- Redis will provide initial queue and job-state infrastructure.
- Generated files will use S3-compatible object storage.
- The frontend will use Next.js with TypeScript.
- The deployment environment must include libvips with the encoders required for AVIF, WebP, JPEG, and PNG.
- Encoder availability must be verified at application startup.

## 18. Acceptance criteria

The MVP is ready for release when all 22 criteria pass — covering upload validation, source analysis, format/width selection, conversion correctness (aspect ratio, orientation, transparency), generated code accuracy, downloads, worker isolation, retention/cleanup, keyboard accessibility, the privacy statement, and counter integrity. The full testable criteria are in the [Functional Requirements](./functional-and-non-functional-requirements.md); release gates are in the [Test Plan](./test-plan-and-test-image-matrix.md) §32.

## 19. Risks

Key operational risks: AVIF CPU cost, decompression bombs, memory pressure from high-res images, aggressive quality defaults, and cleanup failures. Implementation values requiring benchmarks: S3 provider, Redis persistence, AVIF concurrency limits, libvips codec packages, and final quality/classifier thresholds. Details in the [Technical System Specification](./technical-system-specification.md) §32.

## 20. Future opportunities

See the [MVP Scope and Future Feature List](./mvp-scope-and-future-features.md) §11 for the full prioritized roadmap including batch processing, SVG optimization, additional framework targets, accounts, API, and integrations.
