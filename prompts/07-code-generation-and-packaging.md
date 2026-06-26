# Prompt 07: Code Generation & ZIP Packaging

## Context

The conversion worker generates all format×width assets, verifies them, and builds a canonical manifest. The job reaches `packaging` state but the actual code generation, README, and ZIP creation are not yet implemented. The manifest structure is defined and stored in S3.

## What to Build

Build the code generation engine and ZIP packager. The code generator is a pure Python module — no image processing, no S3 reads — that takes a manifest and user preferences and returns deterministic code snippets. The packager assembles everything into a downloadable ZIP.

### Module: `python/web_image_optimizer/codegen/`

#### `generator.py` — Canonical code generator

A pure function that accepts:
- Sanitized completed manifest (assets, source info, configuration)
- Asset path prefix (default `/images/`)
- Alt text (default `""`)
- Decorative flag (default `false`)
- `sizes` expression
- Code targets to generate

Returns a dict of generated code strings.

**HTML `<picture>` element** (when 2+ formats exist):
- `<source>` elements ordered: AVIF first, then WebP, then remaining formats
- Do NOT add a `<source>` for the fallback format (it goes in the `<img>`)
- Each `<source>` has `type`, `srcset` (width descriptors, ascending), and `sizes`
- The `<img>` fallback uses the selected fallback format with `src` (largest width), `srcset`, `sizes`, `alt`, `width`, `height`
- Loading attributes based on image role (see below)

**HTML responsive `<img>`** (always available):
- Uses the fallback format
- `srcset` with `w` descriptors when 2+ widths exist
- Omit `srcset` for single-width output
- `sizes`, `alt`, `width`, `height`
- Role-based loading attributes

**Role-based loading attributes:**

| Role | `loading` | `fetchpriority` | `decoding` |
|---|---|---|---|
| `hero_lcp` | omit (eager default) | `high` | omit |
| `above_fold` | omit (eager default) | omit | omit |
| `below_fold` | `lazy` | omit | `async` |
| `logo_icon` | omit (eager default) | omit | `async` |

**HTML preload snippet** (optional, for hero_lcp only):
```html
<link rel="preload" as="image" href="{path}/{best-format-largest}.{ext}" type="image/{format}" fetchpriority="high" />
```

**React component:**
- Uses `<picture>` when multi-format, otherwise `<img>`
- Valid JSX attributes: `srcSet`, `className`, `fetchPriority`
- Exported as a named function component
- Must be valid TypeScript/JSX

**Next.js `Image` component:**
- `import Image from "next/image"`
- Uses manifest dimensions
- `sizes` from user input
- Uses `fetchPriority="high"` for `hero_lcp` by default
- Uses `preload` only when the validated configuration explicitly enables it
- Never combines `preload` with `loading` or `fetchPriority`
- Does not emit the deprecated `priority` prop when the pinned target is Next.js 16 or later
- Does NOT claim that generated static files are automatically consumed by `next/image`

**Tailwind HTML:**
- Same as HTML but adds `class="h-auto max-w-full"` to `<img>`
- No `object-cover` or crop classes

**Tailwind React:**
- Same as React but adds `className="h-auto max-w-full"`

#### `escaping.py` — Output escaping

- HTML-escape alt text and paths for HTML output (quotes, angle brackets, ampersands)
- JSX-escape for React/Next.js output
- Never allow code injection through alt text or path values

#### `sizes.py` — Suggested sizes

Generate a default `sizes` expression:
- General/Hero/Above/Below: `(max-width: {largest-width}px) 100vw, {largest-width}px`
- Logo/icon: `{largest-width}px`

### Module: `python/web_image_optimizer/codegen/`

#### `packaging.py` — ZIP creation

Build a function that takes the verified manifest draft and generated code strings, streams/spools assets from S3, and creates the ZIP without holding all assets and the full archive in memory:

```
image-package/
├── images/
│   ├── hero-photo-400.avif
│   ├── hero-photo-800.avif
│   └── ...
├── examples/
│   ├── picture.html
│   ├── responsive-img.html
│   ├── preload.html          (only for hero_lcp)
│   ├── next-image.tsx
│   ├── responsive-picture.tsx
│   ├── tailwind-picture.html
│   └── tailwind-picture.tsx
└── README.txt
```

**README.txt** contents:
- Source filename, format, dimensions
- Selected formats and widths
- Quality settings
- Image role and loading recommendation
- Expiration policy (24-hour default)
- Reminders: customize paths, `sizes`, and alt text

**ZIP rules:**
- Original upload is NOT included
- Entry paths are generated internally (never from user input)
- No absolute paths, `..`, or backslashes
- Missing or duplicate entries fail the packaging step
- Track total job artifacts and fail with `output_limit` before exceeding the configured 512 MiB default.
- Upload the completed ZIP to `jobs/{job_id}/package/{safe-name}-image-pack.zip`

### Integration with conversion worker

After the conversion worker enters `packaging` state and builds the manifest:
1. Call the code generator with the manifest and the code preferences from the validated configuration
2. Call the packager to create and upload the ZIP
3. Update the manifest with the package info (filename, size_bytes, storage_ref, entries list)
4. Upload the final manifest to S3
5. Call `finalize_completed` so state transition and counter update happen atomically
6. If `synthetic_test_job` is trusted and true, complete the job without incrementing the public counter

### Tests

- **Snapshot tests** for each code target (HTML picture, HTML img, React, Next.js, Tailwind HTML, Tailwind React) with a representative manifest. Verify output matches expected snapshots.
- Unit test: `<picture>` source ordering — AVIF before WebP, fallback format in `<img>` not in `<source>`.
- Unit test: Hero/LCP role → no `loading="lazy"`, has `fetchpriority="high"`.
- Unit test: Below-fold role → has `loading="lazy"` and `decoding="async"`.
- Unit test: Single-width output omits `srcset`.
- Unit test: Alt text with `<script>` tags is escaped, not executed.
- Unit test: Transparent source uses PNG fallback; opaque uses JPEG.
- Unit test: Next.js Hero/LCP uses `fetchPriority="high"` by default; explicit preload uses `preload` without `loading`/`fetchPriority`; deprecated `priority` is absent for Next.js 16+.
- Integration test: Duplicate finalization produces one Completed state and at most one counter increment.
- Integration test: A trusted synthetic test job completes without incrementing the public counter.
- Integration test: Full conversion → packaging → ZIP is valid, contains all declared images and examples, no original source.
- Unit test: README contains source info, settings, and expiration reminder.

## Reference Documentation

- `docs/conversion-and-recommendation-rules.md` §13 (fallback selection), §14 (responsive code rules), §15 (role/loading rules), §16 (code-target rules)
- `docs/technical-system-specification.md` §19 (code generation and ZIP)

## Technical Constraints

- The code generator is a pure function — it reads no files or network. It operates solely on the manifest data.
- The same generator module is used by the worker (for ZIP examples), the API code-preview endpoint (prompt 08), and snapshot tests.
- Generated code must reference only assets that exist in the completed manifest. Never invent an ungenerated asset.
- Alt text is never invented from image content. Default is `alt=""`.
- ZIP entries must be safe against path traversal (no `../`, no absolute paths).

## Acceptance Criteria

1. Code generator produces valid HTML that parses without errors.
2. React/Next.js output is valid JSX that compiles against the pinned framework version.
3. AVIF appears before WebP in `<picture>` source elements.
4. Role-based loading attributes are correct for all 4 roles.
5. Alt text containing `<script>alert('xss')</script>` is properly escaped in all code targets.
6. ZIP contains all manifest-declared images plus all example files plus README.
7. ZIP does not contain the original source image.
8. All snapshot and unit tests pass.
