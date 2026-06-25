# Product Requirements Document

## Web Image Optimizer

**Status:** Draft  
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

### 9.1 Upload

The application must:

- Accept drag-and-drop and file-picker uploads.
- Accept one source image per job.
- Support JPEG, PNG, and WebP inputs in the MVP.
- Detect the actual file type from its contents rather than trusting the extension or browser-provided MIME type.
- Reject unsupported, corrupt, or suspicious files.
- Display the maximum file-size and dimension limits before upload.
- Show upload progress.
- Allow the user to cancel an upload.
- Prevent executable content from being treated as an image.

Initial limits should be configurable by deployment environment. Recommended MVP defaults:

- Maximum upload size: 25 MB
- Maximum width or height: 12,000 pixels
- Maximum total pixels: 80 megapixels

### 9.2 Source image analysis

After upload, the server must determine:

- Actual image format
- Width and height
- Aspect ratio
- File size
- Color space when available
- EXIF orientation
- Whether the image has an alpha channel
- Whether the image is animated

The application should classify the source as likely photographic or likely graphical when reliable enough to do so. This classification may inform recommendations but must not prevent the user from choosing another valid format.

### 9.3 Format selection

The MVP must support these output formats:

| Format | Default recommendation | User-facing guidance |
| --- | --- | --- |
| AVIF | Recommended for photographs | Usually produces the smallest photographic files. Encoding can take longer. Use with a fallback for older clients. |
| WebP | Recommended modern default | Strong compression, broad modern support, and supports transparency. A practical default for most websites. |
| JPEG | Recommended photographic fallback | Suitable for photographs and broad compatibility. Does not support transparency. |
| PNG | Recommended only when justified | Best for lossless graphics, screenshots with sharp edges, or transparency. Usually too large for photographs. |

The application must:

- Allow one or more output formats to be selected.
- Select sensible defaults based on the source.
- Warn before converting an image with transparency to JPEG because transparent pixels require a background color.
- Allow the user to choose that JPEG background color when necessary.
- Explain that converting a raster image to SVG is not supported.
- Explain that animated GIF should generally be replaced with MP4 or WebM, while noting that video conversion is outside the MVP.

Recommended defaults:

- Photograph without transparency: AVIF, WebP, and JPEG
- Image with transparency: AVIF, WebP, and PNG
- Screenshot or flat graphic: WebP and PNG

### 9.4 Responsive widths

The application must:

- Allow the user to create multiple output widths.
- Provide recommended width presets.
- Preserve the original aspect ratio.
- Calculate output heights automatically.
- Deduplicate identical widths.
- Sort widths from smallest to largest.
- Exclude widths greater than the source width by default.
- Warn if the user explicitly requests upscaling.
- Allow custom widths within configured limits.

Recommended default width candidates:

- 400 px
- 800 px
- 1200 px
- 1600 px

Only widths less than or equal to the source width should be selected automatically.

### 9.5 Quality and optimization controls

The application must provide:

- A simple quality control for lossy formats
- A default quality preset suitable for general website use
- An advanced section for format-specific settings when needed
- Metadata removal enabled by default

The MVP will remove unnecessary metadata, including embedded EXIF metadata, from generated outputs. It will not provide per-field EXIF inspection or preservation controls. User-selectable EXIF privacy controls are planned for a later release.

Initial default quality targets:

- AVIF: 50
- WebP: 75
- JPEG: 80
- PNG: lossless with optimized compression

Quality scales differ between encoders. The interface must not imply that the same numeric value produces equivalent quality across formats.

The server must:

- Apply EXIF orientation before resizing.
- Convert unsupported color profiles to a web-safe output profile where appropriate.
- Preserve transparency for formats that support it.
- Avoid unnecessary metadata.
- Use high-quality downsampling.

### 9.6 Image role and loading strategy

The user must select or confirm an image role:

| Role | Generated recommendation |
| --- | --- |
| Hero or LCP image | Do not lazy-load. Use `fetchpriority="high"`. Consider preload when the image is discovered late. |
| Above-the-fold content | Load eagerly. Do not add high priority unless it is the likely LCP image. |
| Below-the-fold content | Use `loading="lazy"` and `decoding="async"`. |
| Logo or icon | Preserve transparency when required. Prefer SVG when an original vector asset exists. |

The interface must explain:

- Lazy loading reduces initial bandwidth for below-the-fold images.
- The likely LCP image should not be lazy-loaded.
- Explicit width and height reduce layout shift.
- Preload should be used selectively, not for every image.

### 9.7 Conversion jobs

Image processing must run outside the API request process.

Each conversion job must have one of these states:

- Uploading
- Analyzing
- Ready for configuration
- Queued
- Processing
- Packaging
- Completed
- Failed
- Expired
- Cancelled

The application must:

- Return a job identifier.
- Allow the frontend to retrieve job status.
- Report progress when the worker can provide meaningful progress.
- Avoid showing fabricated percentage progress when only state changes are known.
- Allow cancellation before completion where technically feasible.
- Preserve enough failure information to provide a useful user-facing error without exposing sensitive server details.

### 9.8 Results

For every generated asset, show:

- Filename
- Format
- Width and height
- File size
- Percentage reduction compared with the source
- Download action

The results page must also show:

- Original file size
- Total generated package size
- Best-performing format at each width
- Any warnings or compromises, such as JPEG transparency flattening
- Job expiration time

### 9.9 Naming convention

Generated filenames must be predictable and safe.

Default convention:

```text
{sanitized-base-name}-{width}.{extension}
```

Example:

```text
hero-400.avif
hero-800.avif
hero-1200.avif
hero-400.webp
hero-800.webp
hero-1200.webp
hero-1200.jpg
```

Filename requirements:

- Remove unsafe characters.
- Use lowercase extensions.
- Avoid collisions.
- Keep the original base name when safely possible.
- Use `.jpg` consistently for JPEG output.

### 9.10 Generated implementation code

The application must generate code based on the files actually produced.

#### Picture element

Generate a `picture` example when multiple formats are selected:

```html
<picture>
  <source
    type="image/avif"
    srcset="hero-400.avif 400w, hero-800.avif 800w, hero-1200.avif 1200w"
    sizes="(max-width: 600px) 100vw, 1200px"
  />
  <source
    type="image/webp"
    srcset="hero-400.webp 400w, hero-800.webp 800w, hero-1200.webp 1200w"
    sizes="(max-width: 600px) 100vw, 1200px"
  />
  <img
    src="hero-1200.jpg"
    srcset="hero-400.jpg 400w, hero-800.jpg 800w, hero-1200.jpg 1200w"
    sizes="(max-width: 600px) 100vw, 1200px"
    alt=""
    width="1200"
    height="630"
  />
</picture>
```

Rules:

- Modern sources must appear before fallback formats.
- AVIF should appear before WebP.
- The `img` element must provide the fallback.
- Generated width and height must match the selected default image.
- `srcset` must include only generated assets.
- The user must be prompted to write meaningful alt text rather than receiving invented alt text.
- Empty `alt=""` must be described as appropriate only for decorative images.

#### Responsive image element

Generate an `img` example when a single format or simple responsive setup is selected:

```html
<img
  src="photo-800.jpg"
  srcset="photo-400.jpg 400w, photo-800.jpg 800w, photo-1200.jpg 1200w"
  sizes="(max-width: 600px) 400px, 800px"
  alt=""
  width="800"
  height="600"
  loading="lazy"
  decoding="async"
/>
```

The code generator must modify loading attributes according to the chosen image role.

#### Hero or LCP example

For a hero or likely LCP image:

- Do not generate `loading="lazy"`.
- Generate `fetchpriority="high"`.
- Optionally generate a matching preload snippet.

```html
<link
  rel="preload"
  as="image"
  href="hero-1200.avif"
  type="image/avif"
  fetchpriority="high"
/>
```

The interface must explain that preload is most useful when the browser discovers the image late, such as through CSS or JavaScript.

#### Next.js Image component

Generate a Next.js example using `next/image`:

```tsx
import Image from "next/image";

export function HeroImage() {
  return (
    <Image
      src="/images/hero-1200.jpg"
      alt=""
      width={1200}
      height={630}
      sizes="(max-width: 600px) 100vw, 1200px"
      priority
    />
  );
}
```

Rules:

- Use `priority` only for the hero or likely LCP role.
- Use the generated dimensions.
- Explain that Next.js can perform its own runtime format negotiation and responsive optimization.
- Explain that the generated AVIF and WebP files are primarily intended for direct static delivery or custom loaders; the example must not imply that `next/image` automatically consumes the generated `picture` sources.
- Prompt the user to replace the empty alt text.

#### React component

Generate a reusable React component using JSX and the generated `picture` sources:

```tsx
export function ResponsiveHero() {
  return (
    <picture>
      <source
        type="image/avif"
        srcSet="/images/hero-400.avif 400w, /images/hero-800.avif 800w, /images/hero-1200.avif 1200w"
        sizes="(max-width: 600px) 100vw, 1200px"
      />
      <source
        type="image/webp"
        srcSet="/images/hero-400.webp 400w, /images/hero-800.webp 800w, /images/hero-1200.webp 1200w"
        sizes="(max-width: 600px) 100vw, 1200px"
      />
      <img
        src="/images/hero-1200.jpg"
        alt=""
        width={1200}
        height={630}
        fetchPriority="high"
      />
    </picture>
  );
}
```

The generated JSX must use React attribute names such as `srcSet`, `className`, and `fetchPriority`.

#### Tailwind CSS markup

Generate Tailwind-specific HTML and React examples that use conservative layout classes without assuming the user's visual design:

```html
<img
  src="/images/photo-800.jpg"
  srcset="/images/photo-400.jpg 400w, /images/photo-800.jpg 800w"
  sizes="(max-width: 600px) 100vw, 800px"
  alt=""
  width="800"
  height="600"
  loading="lazy"
  decoding="async"
  class="h-auto max-w-full"
/>
```

Tailwind output must not add cropping classes such as `object-cover` unless the user explicitly selects a crop behavior in a future feature.

### 9.11 ZIP package

The complete ZIP download should contain:

```text
image-package/
├── images/
│   ├── hero-400.avif
│   ├── hero-800.avif
│   ├── hero-1200.avif
│   ├── hero-400.webp
│   └── ...
├── examples/
│   ├── picture.html
│   ├── responsive-img.html
│   ├── preload.html
│   ├── next-image.tsx
│   ├── responsive-picture.tsx
│   └── tailwind-picture.html
└── README.txt
```

The README should summarize:

- Original source information
- Selected formats and widths
- Quality settings
- Loading recommendation
- File expiration policy
- A reminder to customize paths, `sizes`, and alt text

### 9.12 Processed-image counter

The landing page must display a public processed-image counter using wording such as:

> 5,000 images processed

The counter must:

- Count successfully completed source-image jobs, not the number of generated variants.
- Increment once per completed source image.
- Exclude failed, cancelled, rejected, test, and retried duplicate jobs.
- Use a durable, atomic counter so concurrent workers cannot lose updates.
- Persist the counter across deployments and service restarts.
- Never use a fabricated or manually inflated value.
- Start from the truthful current value, including zero.
- Be formatted for readability without implying more precision than the stored count.
- Expose only the aggregate count and no user or image information.

The counter is a trust signal, but it must remain auditable and factually accurate.

## 10. Recommendation rules

The first recommendation engine should be deterministic and explainable.

Examples:

- If the image appears photographic and has no transparency, recommend AVIF, WebP, and JPEG.
- If the image has transparency, recommend AVIF, WebP, and PNG; do not select JPEG by default.
- If the image is a screenshot or flat graphic, recommend WebP and PNG.
- If the original width is less than a preset width, omit that preset.
- If only one responsive width remains, explain that `srcset` may not provide meaningful value.
- If a PNG appears photographic and has no transparency, warn that WebP, AVIF, or JPEG will likely be smaller.
- If a JPEG output is requested from transparent input, require a background color.
- If the source is animated, reject it in the MVP with guidance about MP4 or WebM.

Recommendations must be presented as advice, not as guarantees.

## 11. Error handling

The application must provide specific messages for:

- Unsupported format
- File exceeds size limit
- Image exceeds pixel or dimension limit
- Corrupt image
- Animated image not supported
- Upload interrupted
- Conversion timed out
- Encoder unavailable
- Storage failure
- Job expired
- Package generation failure

Error messages must:

- Explain what happened in plain language.
- Indicate whether retrying may help.
- Suggest a corrective action when possible.
- Avoid exposing stack traces, storage paths, secrets, or internal hostnames.

## 12. Security and privacy requirements

The service must:

- Validate file signatures and decoded image content.
- Enforce file-size, dimension, pixel-count, and processing-time limits.
- Use randomized internal object keys.
- Prevent path traversal through filenames.
- Store uploads in private object storage.
- Use time-limited signed download URLs.
- Apply rate limits by client and job.
- Isolate image workers from the public API.
- Restrict worker permissions.
- Keep processing dependencies patched.
- Delete source files and generated assets after expiration.
- Avoid logging image contents or signed download URLs.
- Publish a clear retention policy.
- Display this statement prominently on the upload page and near the upload control: **“Uploaded and generated files are private, temporary, and automatically deleted.”**

Recommended MVP retention period: 24 hours after job completion.

## 13. Accessibility requirements

- All controls must be keyboard accessible.
- Drag-and-drop must have a file-picker alternative.
- Upload and conversion states must be announced to assistive technology.
- Format selection must not rely on color alone.
- Explanatory text must be associated with its control.
- Code blocks must support keyboard selection and copying.
- The interface must prompt users to supply meaningful alt text.
- Error messages must identify the related field or action.

Target compliance: WCAG 2.2 AA for the application interface.

## 14. Performance and reliability requirements

Initial service targets:

- API health and status requests: p95 under 500 ms, excluding network latency
- Initial image analysis after upload: target under 3 seconds for typical files
- Typical conversion job: target under 30 seconds
- Job status updates visible within 2 seconds
- No API process should perform CPU-heavy encoding directly
- Failed worker jobs should be retryable when the failure is transient
- Job processing must be idempotent or protected against duplicate execution

These targets should be validated against representative source images before launch.

## 15. Analytics and product metrics

Track privacy-conscious events such as:

- Upload started
- Upload validation failed
- Upload completed
- Recommended formats shown
- Formats selected
- Widths selected
- Conversion started
- Conversion completed
- Conversion failed by failure category
- Individual file downloaded
- ZIP downloaded
- Code copied by snippet type
- Successfully processed source-image counter incremented

Do not collect image content or original filenames for analytics.

Primary product metrics:

- Conversion completion rate
- Median conversion duration
- Conversion failure rate
- ZIP download rate
- Code copy rate
- Median file-size reduction by format
- Percentage of users accepting recommended settings

## 16. MVP screens

### 16.1 Landing and upload

- Product value statement
- Supported formats and limits
- Drag-and-drop upload area
- Public count of successfully processed source images
- Prominent statement: “Uploaded and generated files are private, temporary, and automatically deleted.”
- Link to retention details

### 16.2 Configure

- Image preview and source metadata
- Recommended settings summary
- Progressive sections for formats, responsive widths, quality, image role, and review
- Format cards with use-case guidance
- Responsive width controls
- Quality controls
- Image role selector
- Local autosave of non-sensitive configuration
- Ability to revisit completed sections before conversion
- Conversion action

### 16.3 Processing

- Current job state
- Progress information when available
- Cancel action
- Guidance that the page must remain open only if technically required

### 16.4 Results

- Summary of savings
- Generated asset table
- Preview comparison
- Individual downloads
- ZIP download
- Generated code tabs
- HTML, Next.js, React, and Tailwind code options
- Loading strategy guidance
- Expiration notice

### 16.5 Error and expired job

- Clear explanation
- Retry or upload-another-image action
- Link back to the upload workflow

## 17. Dependencies and assumptions

- The backend will use FastAPI.
- Image transformations will use pyvips backed by libvips.
- CPU-heavy work will run in separate worker processes.
- Redis will provide initial queue and job-state infrastructure.
- Generated files will use S3-compatible object storage.
- The frontend will be implemented separately, likely with Next.js.
- The deployment environment must include libvips with the encoders required for AVIF, WebP, JPEG, and PNG.
- Encoder availability must be verified at application startup.

## 18. Acceptance criteria

The MVP is ready for release when:

1. A user can upload a valid JPEG, PNG, or WebP image.
2. Invalid and oversized uploads are rejected with clear messages.
3. The application displays correct source dimensions, format, and file size.
4. The application detects transparency and adjusts recommendations.
5. A user can choose one or more supported output formats.
6. A user can choose multiple valid widths.
7. Widths greater than the source are excluded unless upscaling is explicitly enabled.
8. The server generates every valid format-and-width combination selected by the user.
9. Generated images preserve aspect ratio and correct EXIF orientation.
10. Transparency is preserved when the selected output supports it.
11. JPEG output from transparent input uses the selected background color.
12. The results page reports correct output dimensions and file sizes.
13. Generated HTML, Next.js, React, and Tailwind code uses correct filenames, dimensions, and role-based loading behavior.
14. Hero/LCP code does not include lazy loading and includes high fetch priority.
15. Below-the-fold code includes lazy loading.
16. Every generated image can be downloaded individually.
17. A ZIP containing all generated assets and examples can be downloaded.
18. CPU-heavy processing occurs in a worker rather than the API process.
19. Jobs and files expire and are deleted according to the retention policy.
20. The core upload, configuration, processing, result, and error workflows are keyboard accessible.
21. The landing page displays the required privacy statement near the upload control.
22. The public counter increments exactly once after a source-image job completes successfully.

## 19. Risks and implementation validation

Product and architecture decisions are recorded in the related scope, rule, UX, and technical specifications.

The following implementation values require benchmarks or provider selection:

- Production S3-compatible storage provider
- Managed Redis provider and persistence policy
- Safe AVIF worker concurrency on the initial infrastructure
- Exact libvips build and codec packages in the production image
- Final quality defaults and classifier thresholds

### 19.1 Operational risks

- AVIF encoding may produce long-running CPU-heavy jobs.
- Malicious images may attempt decompression bombs or exploit decoder vulnerabilities.
- High-resolution images can create substantial temporary storage and memory pressure.
- Aggressive defaults can reduce visible image quality.
- Incorrect `sizes` examples may lead users to download unnecessarily large variants.
- Storage cleanup failures may retain files longer than promised.

## 20. Future opportunities

- Batch image processing
- SVG sanitization and optimization
- Animated GIF-to-MP4/WebM conversion
- Framework examples for Vue, Svelte, Astro, and Nuxt
- User-selectable EXIF privacy controls, including metadata inspection and selective preservation
- User accounts and saved presets
- Team workspaces
- Public API and API keys
- CMS integrations
- Direct publishing to object storage or CDN
- Perceptual quality comparisons
- Automatic focal-point detection and art direction
- On-demand image transformation service
- Command-line interface

## 21. Documentation set

Completed product and implementation specifications:

1. MVP scope and future features
2. User flows
3. Functional and non-functional requirements
4. User stories and acceptance criteria
5. Conversion and recommendation rules
6. Screen-level UX specification
7. Technical system specification
8. Test plan and test-image matrix
