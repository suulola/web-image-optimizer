# Conversion and Recommendation Rules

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
- [Screen-Level UX Specification](./screen-level-ux-specification.md)
- [Technical System Specification](./technical-system-specification.md)
- [Test Plan and Test-Image Matrix](./test-plan-and-test-image-matrix.md)

## 1. Purpose

This document defines the deterministic rules used to:

- Analyze a supported raster source image
- Recommend output formats, widths, and quality settings
- Validate user overrides
- Convert and name generated assets
- Select fallbacks for generated code
- Generate responsive image and loading guidance
- Explain recommendations, warnings, and blocking errors

It is the shared behavioral contract for the frontend, API, worker, code generator, and automated tests.

Encoder flags and infrastructure details belong in the technical system specification. Screen layout and interaction details belong in the screen-level UX specification.

## 2. MVP boundaries

The rules apply to one source image per job.

### 2.1 Supported input

- JPEG
- PNG
- WebP
- Static images only

### 2.2 Supported output

- AVIF
- WebP
- JPEG
- PNG

### 2.3 Excluded

- SVG input, optimization, or generation
- GIF input or output
- Animated WebP or AVIF
- Video conversion
- Cropping or art direction
- Height-based resizing
- AI classification
- Per-field metadata preservation
- Automatic perceptual quality targeting

## 3. Rule principles

| ID | Principle |
| --- | --- |
| CR-001 | Recommendations must be deterministic, explainable, and reproducible from the same analysis and configuration. |
| CR-002 | Recommendations are defaults, not guarantees; users may override technically valid choices. |
| CR-003 | Safety and validity rules take precedence over preferences and restored local settings. |
| CR-004 | The application must not silently upscale, flatten transparency, omit requested outputs, or invent unsupported capabilities. |
| CR-005 | Generated code must reference only assets in the completed output manifest. |
| CR-006 | File-size savings must be measured from actual generated files, never estimated or guaranteed. |
| CR-007 | When classification is uncertain, the application must use conservative source-compatible recommendations and state the uncertainty. |
| CR-008 | Restored settings must be revalidated whenever the source image changes. |

## 4. Rule evaluation order

Rules must run in this order:

1. Validate the uploaded file and configured service limits.
2. Decode the source and detect animation.
3. Apply EXIF orientation to establish canonical display dimensions.
4. Analyze transparency, format, color information, and content signals.
5. Classify the source as likely photograph, likely graphic, or unknown.
6. Build recommended formats.
7. Build recommended responsive widths.
8. Apply quality defaults.
9. Revalidate restored or user-edited settings.
10. Derive warnings, confirmations, and blocking errors.
11. Validate the final configuration on the server.
12. Generate every requested format-and-width combination.
13. Build the completed manifest from actual outputs.
14. Generate results, code, and package contents from the manifest.

Later stages must not rely only on client-side validation.

## 5. Source validation and canonical analysis

### 5.1 Upload limits

Default deployment limits are:

| Limit | Default |
| --- | --- |
| File size | 25 MB |
| Maximum width or height | 12,000 pixels |
| Maximum decoded pixels | 80 megapixels |

Limits must be configurable and the displayed limits must match server enforcement.

### 5.2 Validation rules

| ID | Condition | Result |
| --- | --- | --- |
| VAL-001 | More than one file is submitted | Reject; one source image is allowed per job. |
| VAL-002 | Content does not decode as JPEG, PNG, or WebP | Reject as unsupported or corrupt. |
| VAL-003 | Claimed extension or MIME type differs from decoded type | Trust the decoded type; reject if the mismatch is suspicious or unsafe. |
| VAL-004 | Source is animated | Reject and recommend MP4 or WebM for website animation. |
| VAL-005 | A configured size, dimension, or pixel limit is exceeded | Reject and report both the detected value and active limit. |
| VAL-006 | SVG or another unsupported format is submitted | Reject and list JPEG, PNG, and WebP as supported input. |
| VAL-007 | Decoding fails or produces invalid dimensions | Reject as corrupt or unsupported. |

### 5.3 Canonical dimensions

EXIF orientation must be applied before reporting dimensions or calculating output sizes.

After orientation:

- `source_width` is the displayed pixel width.
- `source_height` is the displayed pixel height.
- `aspect_ratio` is `source_width / source_height`.
- All resize calculations use these canonical values.

### 5.4 Transparency states

The analyzer must distinguish:

- **No alpha channel**
- **Alpha channel present but fully opaque**
- **Meaningful transparency**, where at least one decoded pixel is not fully opaque

Format recommendations and JPEG flattening rules use meaningful transparency. A fully opaque alpha channel may be removed during output optimization.

### 5.5 Color handling

The analyzer should report the source color profile when available.

Generated outputs must:

- Render consistently in web browsers
- Convert unsupported or non-web-safe color spaces to sRGB where required
- Preserve essential color information needed for correct rendering
- Remove unnecessary EXIF, IPTC, XMP, comments, thumbnails, and editor metadata

Metadata removal must occur after orientation and required color transformations.

## 6. Content classification

### 6.1 Classification values

The recommendation engine may return:

- `likely_photograph`
- `likely_graphic`
- `unknown`

Classification is advisory and must never block a valid format choice.

### 6.2 Explainable signals

The MVP classifier may use:

- Decoded source format
- Meaningful transparency
- Sampled color complexity
- Sampled edge and tonal-transition characteristics

It must not use remote AI services, face detection, subject detection, or user image content for analytics.

### 6.3 Confidence rule

A photograph-or-graphic label may be shown only when the configured rule threshold is met. Otherwise the result must be `unknown`.

Initial behavior:

- JPEG is a strong photograph signal.
- Meaningful transparency is a strong graphic/transparency signal, but does not prove the image is non-photographic.
- PNG alone is not sufficient to classify an image as a graphic.
- WebP alone is not sufficient to classify an image.
- Sample-based thresholds must be calibrated against the test-image matrix before release.

The explanation must name the practical signal, for example:

> Recommended because the image appears photographic and does not use transparency.

The UI must not present the classification as a factual description of image content.

## 7. Format recommendations

### 7.1 Recommendation precedence

Apply the first matching rule:

| ID | Source condition | Preselected formats | Explanation |
| --- | --- | --- | --- |
| FMT-001 | Meaningful transparency | AVIF, WebP, PNG | Preserve transparency while providing modern compressed formats and a lossless fallback. |
| FMT-002 | Likely photograph without transparency | AVIF, WebP, JPEG | Provide efficient modern formats with a broadly compatible photographic fallback. |
| FMT-003 | Likely graphic or screenshot without transparency | WebP, PNG | Use efficient modern compression and a lossless fallback for sharp edges and flat color. |
| FMT-004 | Unknown opaque JPEG source | AVIF, WebP, JPEG | Preserve a photographic-compatible fallback while offering modern formats. |
| FMT-005 | Unknown opaque PNG source | WebP, PNG | Preserve a lossless source-compatible fallback without assuming the image is photographic. |
| FMT-006 | Unknown opaque WebP source | WebP | Avoid inventing a content assumption; present AVIF, JPEG, and PNG as optional choices with guidance. |

Users may change these selections, subject to validation.

### 7.2 Format guidance

| Format | Recommended use | Main tradeoff |
| --- | --- | --- |
| AVIF | Photographs and other images where smallest practical delivery size matters | Slower encoding; should normally be paired with another format. |
| WebP | General modern web delivery, including transparency | A strong default, but not always the smallest or best lossless result. |
| JPEG | Opaque photographs and compatibility fallback | No transparency; poor fit for sharp text and flat graphics. |
| PNG | Lossless graphics, screenshots, and transparency fallback | Often much larger for photographs. |

### 7.3 Transparency and JPEG

When meaningful transparency exists and JPEG is selected:

1. Display a warning that JPEG cannot preserve transparency.
2. Require an explicit background color.
3. Block conversion until a valid opaque color is provided.
4. Flatten against that color before JPEG encoding.
5. Record `transparency_flattened: true` and the background color in the trusted configuration and manifest.
6. Display the compromise on the Results screen and in the package README.

The initial suggested background may be white (`#ffffff`), but it must not be applied without user confirmation.

### 7.4 Inefficient-choice warnings

Warnings do not block conversion:

| ID | Condition | Warning |
| --- | --- | --- |
| FMT-W01 | PNG selected for a likely photograph without transparency | PNG will probably be larger; consider AVIF, WebP, or JPEG. |
| FMT-W02 | JPEG selected for a likely graphic | JPEG may introduce artifacts around text and sharp edges. |
| FMT-W03 | AVIF is the only selected format | AVIF-only delivery may not match the user's compatibility requirements. |
| FMT-W04 | PNG is the only selected format for a large opaque image | The result may remain large; consider WebP or AVIF. |
| FMT-W05 | Modern formats are selected without a separate fallback | Confirm the target browser requirements. |

### 7.5 Output order

Canonical format order is:

1. AVIF
2. WebP
3. JPEG
4. PNG

This order controls manifest presentation and `picture` source ordering, but fallback selection follows Section 13.

## 8. Responsive width recommendations

### 8.1 Presets

MVP width presets are:

- 400 px
- 800 px
- 1200 px
- 1600 px

### 8.2 Recommended-width algorithm

Given canonical `source_width`:

1. Include every preset less than or equal to `source_width`.
2. Include `source_width` as the maximum recommended width when it is not already included.
3. If `source_width` is within 10% of the largest included preset, keep `source_width` and remove that nearby preset.
4. Deduplicate and sort widths from smallest to largest.
5. If the source is narrower than 400 px, recommend only `source_width`.

Examples:

| Source width | Recommended widths |
| --- | --- |
| 320 | 320 |
| 800 | 400, 800 |
| 850 | 400, 850 |
| 1000 | 400, 800, 1000 |
| 1200 | 400, 800, 1200 |
| 2400 | 400, 800, 1200, 1600, 2400 |

Including the source width provides a maximum-size optimized asset without upscaling.

### 8.3 Custom widths

A custom width must:

- Be a positive whole number
- Be within the active output-dimension and pixel limits
- Produce a calculated height of at least 1 pixel
- Be unique after normalization

### 8.4 Height calculation

For each requested width:

```text
output_height = round(source_height × output_width / source_width)
```

The output height must be at least 1 pixel. The worker's actual output dimensions are authoritative and must be recorded in the manifest.

### 8.5 Upscaling

A requested width greater than `source_width`:

- Must not be selected automatically
- Requires explicit confirmation for the current job
- Must explain that upscaling adds pixels but not real detail
- Must still comply with configured dimension, pixel, time, and memory limits
- Must be marked `upscaled: true` in the manifest and Results screen

Autosaved upscaling consent must not carry to a new source image or job.

### 8.6 Width warnings

- Zero selected widths is a blocking error.
- One selected width is valid, but the UI must explain that `srcset` has limited or no benefit.
- Very closely spaced custom widths may trigger a non-blocking warning because they add files with little responsive benefit.
- The number of generated assets is `selected formats × selected widths`.

## 9. Quality recommendations

### 9.1 Initial balanced defaults

| Format | Default |
| --- | --- |
| AVIF | Quality 50 |
| WebP | Quality 75 |
| JPEG | Quality 80 |
| PNG | Optimized lossless compression |

These values must be confirmed against the release test-image suite and may be changed through versioned configuration.

### 9.2 Presets

| Preset | AVIF | WebP | JPEG | Purpose |
| --- | ---: | ---: | ---: | --- |
| Smaller file | 40 | 65 | 70 | More compression where download size is the priority |
| Balanced | 50 | 75 | 80 | General website use |
| Higher quality | 65 | 85 | 90 | Reduced visible loss at a larger file size |

PNG remains lossless in every preset.

### 9.3 Numeric validation

For the MVP:

- AVIF, WebP, and JPEG accept whole-number quality values from 1 through 100.
- PNG does not expose a lossy quality value.
- The UI must explain that equal numbers are not visually equivalent across encoders.
- The server must reject unsupported values rather than clamp them silently.

Encoder-specific mappings belong in the technical system specification and must be covered by fixture tests.

### 9.4 Quality limitations

The product must not claim:

- A guaranteed percentage reduction
- Visually lossless output
- Equivalent quality across formats
- That a higher quality number always creates a better website result

If a generated file is larger than the source, retain it when requested and report the actual increase honestly.

## 10. Conversion pipeline rules

For each valid format-and-width combination, the worker must:

1. Decode the source once where the processing library permits.
2. Apply EXIF orientation.
3. Normalize color handling when required.
4. Resize using a high-quality downsampling method.
5. Preserve meaningful transparency for AVIF, WebP, and PNG.
6. Flatten transparency for JPEG using the confirmed background.
7. Encode with the validated format settings.
8. Remove unnecessary metadata.
9. Verify the output decodes successfully.
10. Record actual dimensions, byte size, format, and warnings.

The worker must not repeatedly resize from smaller generated variants. Every size should derive from the canonical oriented source or an equivalent high-quality processing graph.

### 10.1 All-or-nothing completion

The MVP succeeds only when:

- Every requested asset was generated
- Every asset matches the validated configuration
- Every asset exists in private storage
- The manifest is complete
- The ZIP package is complete

An encoder failure must not silently remove a requested asset. Partial files must not be presented as a successful package.

## 11. Output naming and ordering

### 11.1 Safe base name

The source base name must be normalized as follows:

1. Remove directory components and the final extension.
2. Normalize Unicode text.
3. Convert to lowercase.
4. Replace whitespace and unsupported character runs with `-`.
5. Retain only safe letters, numbers, and hyphens after normalization.
6. Collapse repeated hyphens and trim leading or trailing hyphens.
7. Use `image` if no usable base remains.
8. Limit the normalized base to 80 characters before adding the width and extension.

The original filename may be shown safely in the UI, but it must not be used as an internal storage path.

### 11.2 Asset pattern

```text
{safe-base}-{width}.{extension}
```

Rules:

- JPEG always uses `.jpg`.
- Other extensions are `.avif`, `.webp`, and `.png`.
- Extensions are lowercase.
- Widths are decimal integers without padding.
- Internal storage uses randomized keys independent of display filenames.

### 11.3 Collision handling

The complete asset filename must be unique within a job. If normalization or future package additions create a collision, append a deterministic suffix before the width rather than overwriting a file.

### 11.4 Manifest order

Assets are ordered by:

1. Format order from Section 7.5
2. Width ascending within each format

## 12. Results and savings calculations

For each generated asset:

```text
size_change_percent =
  ((source_bytes - output_bytes) / source_bytes) × 100
```

Presentation rules:

- Positive values mean a reduction.
- Zero means no measured size change after rounding.
- Negative values mean the output is larger and must be labeled as an increase.
- Do not compare one generated variant with another as if it were the source.
- Identify the smallest generated format at each width using actual bytes.
- Total package size is the sum of packaged generated files and package support files as defined by the ZIP manifest.
- Do not describe an upscaled asset as a quality improvement.

## 13. Fallback and default-asset selection

### 13.1 Fallback selection

The `img` fallback format is selected from generated formats in this order:

For sources requiring transparency:

1. PNG
2. WebP
3. AVIF

For opaque sources:

1. JPEG
2. PNG
3. WebP
4. AVIF

If JPEG was explicitly generated by flattening transparency, it may be used only when the user intentionally wants an opaque fallback; otherwise a transparency-preserving format remains preferred.

### 13.2 Default asset

The default `src` is the largest generated width in the selected fallback format.

Its actual width and height become the default intrinsic `width` and `height` attributes in generated code.

### 13.3 `picture` sources

Generate a `picture` example when two or more formats were produced.

- Do not add a `source` element for the format already used by the fallback `img`.
- Order remaining sources using AVIF, WebP, JPEG, then PNG.
- Each `srcset` contains only generated assets for that format.
- Use MIME types `image/avif`, `image/webp`, `image/jpeg`, and `image/png`.

If only one format was generated, use an `img` example rather than a redundant `picture`.

## 14. Responsive code rules

### 14.1 `srcset`

- With two or more widths, include every generated width for the chosen format using `w` descriptors.
- Sort candidates by width ascending.
- Never invent an ungenerated candidate.
- With one width, omit `srcset` unless a future code target requires it.

### 14.2 Suggested `sizes`

For general content, Hero/LCP, Above-the-fold, and Below-the-fold roles:

```text
(max-width: {largest-width}px) 100vw, {largest-width}px
```

For Logo/icon:

```text
{largest-width}px
```

The value is a starting point only. The UI and README must tell users to match it to the rendered layout. User edits must update all compatible examples.

Basic validation may catch empty values, unbalanced parentheses, or clearly malformed expressions, but the product must not claim to prove layout correctness.

### 14.3 Alt text

- Never generate a descriptive alt value from the image.
- Default examples use `alt=""`.
- Explain that empty alt text is correct only for decorative images.
- Prompt the user to write meaningful alt text for informative images.
- Shared user-entered alt text must be escaped correctly for each code target.

### 14.4 Asset paths

The default example path is `/images/{filename}`.

Users must be prompted to change it for their project. A shared path edit should update all compatible generated examples.

## 15. Image-role and loading rules

| Role | `loading` | Fetch priority | Decoding | Preload guidance |
| --- | --- | --- | --- | --- |
| Hero or likely LCP | Omit lazy loading; eager is acceptable | High | Default or async according to target template | Offer selectively |
| Above the fold | Eager or omit because eager is the browser default | Do not set high automatically | Default or async | Do not recommend by default |
| Below the fold | Lazy | Do not set high | Async | Do not recommend |
| Logo or icon | Depends on placement; default to eager | Do not set high automatically | Async where appropriate | Do not recommend by default |

### 15.1 Hero/LCP

- Never generate `loading="lazy"`.
- Generate high fetch priority using the valid syntax for the code target.
- Explain that only likely critical images should receive high priority.
- Offer preload only as optional guidance when discovery may be delayed.

### 15.2 Above the fold

- Load eagerly.
- Do not automatically add high priority.
- Explain that high priority is reserved for the likely LCP image.

### 15.3 Below the fold

- Generate `loading="lazy"`.
- Generate `decoding="async"`.
- Do not generate preload or high fetch priority.

### 15.4 Logo/icon

- Preserve transparency when required.
- Remind the user to use the original SVG when a safe vector source exists.
- Do not imply that raster-to-SVG conversion is available.
- Loading depends on placement; the MVP default is eager because prominent site logos are commonly above the fold.

## 16. Code-target rules

### 16.1 HTML `picture`

Available when two or more formats exist.

It must include:

- Ordered `source` elements
- A valid fallback `img`
- Manifest-derived `src`, `srcset`, `sizes`, width, and height
- Role-based loading attributes
- Escaped alt text and paths

### 16.2 Responsive HTML `img`

Always available for a completed job.

It uses:

- The selected fallback format by default
- `srcset` and `sizes` only when multiple widths exist
- The largest fallback asset as `src`
- Role-based loading attributes

### 16.3 React

React output follows the HTML rules but must use valid JSX properties, including:

- `srcSet`
- `className`
- `fetchPriority`

The generated component must pass the repository's configured type or build validation.

### 16.4 Tailwind

Tailwind HTML and React examples may add:

```text
h-auto max-w-full
```

They must not add cropping or fixed-aspect behavior such as `object-cover` unless a future crop feature explicitly supplies that configuration.

### 16.5 Next.js

The Next.js example must:

- Import `Image` from `next/image`
- Use manifest-derived dimensions
- Include the selected `sizes` value
- Use the implementation's supported high-priority pattern only for Hero/LCP
- Avoid high priority for other roles
- Explain that Next.js runtime optimization does not automatically consume the generated `picture` source set

Because framework APIs change, the exact high-priority property must be selected and tested against the Next.js version used by the application when implementation begins.

## 17. Recommendation messages

Every recommendation must provide:

- A stable reason code
- A short user-facing explanation
- A severity
- The setting or source characteristic that triggered it

Severities:

| Severity | Meaning |
| --- | --- |
| `info` | Educational guidance with no action required |
| `recommended` | A preselected default the user may change |
| `warning` | A valid choice with a material tradeoff |
| `confirmation_required` | A potentially harmful choice requiring explicit consent |
| `blocking` | Invalid or incomplete configuration |

Example reason codes:

- `photo_modern_with_fallback`
- `transparency_preserved`
- `graphic_lossless_fallback`
- `classification_uncertain`
- `jpeg_flattens_transparency`
- `png_may_be_large_for_photo`
- `width_near_source_deduplicated`
- `upscaling_adds_no_detail`
- `single_width_limited_srcset`
- `hero_must_not_lazy_load`

The frontend must not infer severity from message wording.

## 18. Revalidation and overrides

### 18.1 User overrides

Valid overrides are allowed even when they differ from recommendations.

The system must preserve:

- Whether a value came from a recommendation, restored preference, or user edit
- Required confirmations
- Warnings accepted for the current job

### 18.2 Source changes

When a new source is uploaded:

- Recalculate classification and recommendations.
- Remove widths invalid for the new dimensions unless the user reconfirms valid upscaling.
- Reevaluate transparency and JPEG background requirements.
- Reset job-specific confirmations.
- Retain general quality and code preferences only when valid.
- Do not silently submit a restored configuration.

### 18.3 Dependent-setting changes

Changing formats or widths must recalculate:

- Variant count
- Quality controls
- Transparency warnings
- Fallback selection
- Available code examples
- `srcset`
- Suggested `sizes`
- Default dimensions

Changing image role must recalculate generated loading and preload guidance.

## 19. Manifest requirements

The completed manifest is authoritative for Results, downloads, code generation, and ZIP packaging.

Each generated asset record must include:

- Safe filename
- Format and MIME type
- Actual width and height
- Byte size
- Quality or lossless setting used
- Whether transparency was preserved or flattened
- Flattening background when applicable
- Whether the asset was upscaled
- Trusted internal storage reference

The manifest must also include:

- Schema version
- Safe source summary
- Classification and recommendation reason codes
- Final validated configuration
- Fallback format and default asset
- Selected `sizes` value
- Image role
- Warnings and confirmations
- Expiration timestamp
- ZIP contents

Signed download URLs must not be stored as permanent manifest values.

## 20. Determinism and versioning

The following must be versioned:

- Recommendation rules
- Classifier thresholds
- Configuration schema
- Manifest schema
- Quality defaults
- Code templates

The job must record the rule version used so completed results remain explainable after defaults change.

Given the same:

- Canonical source analysis
- Rule version
- Validated configuration
- Encoder build and settings

the system should produce the same recommendation set and logically equivalent manifest.

Exact encoded bytes may differ after encoder upgrades; such changes require regression testing.

## 21. Rule acceptance matrix

| Scenario | Expected recommendation or behavior |
| --- | --- |
| Opaque photographic JPEG, 2400 px wide | AVIF, WebP, JPEG; responsive widths through 2400; balanced lossy defaults |
| Transparent PNG, 1200 px wide | AVIF, WebP, PNG; transparency preserved; JPEG unselected |
| Transparent source with JPEG manually selected | Require confirmed background; record flattening warning |
| Opaque screenshot classified as graphic | WebP and PNG; warn if JPEG may affect sharp edges |
| Opaque PNG with uncertain classification | WebP and PNG; explain uncertainty |
| Opaque WebP with uncertain classification | WebP only by default; offer other formats without assuming content |
| Source width 320 px | Recommend 320 only; explain limited responsive benefit |
| Source width 850 px | Recommend 400 and 850 |
| Requested width above source | Require current-job upscaling confirmation |
| Only one generated width | Omit redundant `srcset`; retain valid `img` example |
| AVIF, WebP, and JPEG generated | `picture` sources use AVIF then WebP; JPEG is the `img` fallback |
| AVIF, WebP, and PNG generated with transparency | `picture` sources use AVIF then WebP; PNG is the `img` fallback |
| Hero/LCP role | No lazy loading; high fetch priority; optional preload guidance |
| Above-the-fold role | Eager loading; no automatic high priority |
| Below-the-fold role | Lazy loading and async decoding |
| Generated output is larger than source | Keep requested output and report the increase honestly |
| Any requested encoder fails | Fail the all-or-nothing job; do not publish an incomplete successful package |

## 22. Decisions to validate before release

The following values are initial product rules and require evidence from the test-image suite:

- Photograph-versus-graphic sampling thresholds
- The 10% near-source width deduplication threshold
- AVIF, WebP, and JPEG quality defaults and presets
- Encoder-specific quality mappings
- Color-profile normalization behavior
- Whether logo/icon decoding should default to async in every generated target

Changes to these values do not require changing the product scope, but they must update the rule version, tests, and user-facing explanations where applicable.
