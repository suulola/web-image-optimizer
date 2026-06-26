# Prompt 02: Image Processing Core

## Context

The monorepo is scaffolded with FastAPI, Celery, Next.js, Redis, and MinIO running via Docker Compose. No application logic exists yet.

## What to Build

Build the core image processing module in `python/web_image_optimizer/conversion/` using pyvips (backed by libvips). This is the engine that all later conversion work depends on.

### Module: `python/web_image_optimizer/conversion/`

#### `encoder.py` — Encoder verification

- At explicit startup/readiness time, verify that libvips supports JPEG, PNG, WebP decode/encode and AVIF encode. Avoid import-time side effects that make unrelated tooling fail before configuration is loaded.
- Provide a `verify_encoders()` function that raises a clear error if any required codec is missing.
- This will be called during API and worker readiness checks.

#### `pipeline.py` — Core processing pipeline

Build a `ProcessingPipeline` class (or set of functions) that:

1. **Loads** a source image from bytes or a file path using pyvips.
2. **Applies EXIF orientation** — rotate/flip the pixel data so the image is correctly oriented, then strip the orientation tag. After this, `width` and `height` are the canonical display dimensions.
3. **Resizes** to a target width while preserving aspect ratio. Use high-quality downsampling (e.g., `vips_resize` with a Lanczos kernel). Calculate output height as `round(source_height * target_width / source_width)`, minimum 1px.
4. **Encodes** to a target format with the specified quality:
   - **AVIF**: Use `heifsave_buffer` with `compression=pyvips.enums.ForeignHeifCompression.AV1`, quality parameter.
   - **WebP**: Use `webpsave_buffer` with quality parameter.
   - **JPEG**: Use `jpegsave_buffer` with quality parameter. If the source has transparency, flatten against the provided background color first.
   - **PNG**: Use `pngsave_buffer` with optimized compression (e.g., compression=9, palette where appropriate).
5. **Strips metadata** — remove EXIF, IPTC, XMP, comments, embedded thumbnails from the output. Orientation must be applied *before* stripping.
6. **Preserves transparency** for AVIF, WebP, and PNG. For JPEG, flatten transparency against a provided RGB background color.

#### `analysis.py` — Source analysis

Build functions to analyze a loaded pyvips image:

- `get_format(buffer: bytes) -> str` — detect actual format from decoded content (not extension/MIME). Return `"jpeg"`, `"png"`, or `"webp"`. Raise for unsupported.
- `get_dimensions(image) -> tuple[int, int]` — return canonical (oriented) width and height.
- `has_alpha(image) -> bool` — check if the image has an alpha channel.
- `has_meaningful_transparency(image) -> bool` — check if any pixel is not fully opaque (not just an alpha channel that's all 255).
- `is_animated(buffer: bytes) -> bool` — detect animation (multi-frame) in the source.
- `get_orientation(image) -> int` — read EXIF orientation tag (1-8), default to 1.
- `get_color_profile(image) -> str | None` — report the ICC profile name if present.

#### `naming.py` — Safe filename generation

Implement the naming convention from the docs:

1. Take the original filename, strip directory and extension.
2. Unicode-normalize, lowercase, replace whitespace/unsafe chars with `-`.
3. Collapse repeated hyphens, trim leading/trailing hyphens.
4. Fall back to `"image"` if nothing usable remains.
5. Limit the base to 80 characters.
6. Output pattern: `{safe-base}-{width}.{ext}` where JPEG always uses `.jpg`.

### Tests

Write unit tests in `tests/unit/test_conversion/`:

- Test orientation correction for orientations 1, 3, 6, 8 in this slice; Prompt 16 expands the release matrix to all orientations 1–8.
- Test resize preserves aspect ratio and calculates correct height.
- Test transparency detection (opaque PNG, transparent PNG, JPEG).
- Test encoding to all 4 formats produces valid output (non-zero bytes, correct format signature).
- Test JPEG flattening with a background color.
- Test metadata stripping removes EXIF GPS sentinel values.
- Test safe filename generation with the cases from `docs/test-plan-and-test-image-matrix.md` §9.9:
  - `"Hero Photo.JPG"` → `"hero-photo"`
  - `"../../secret.jpg"` → `"secret"`
  - `"---.webp"` → `"image"`
  - Very long filename → truncated to 80 chars

For testing, create a small helper that generates simple test images programmatically using pyvips (solid color rectangles with/without alpha).

## Reference Documentation

- `docs/conversion-and-recommendation-rules.md` §5 (validation and analysis), §10 (pipeline rules), §11 (naming)
- `docs/technical-system-specification.md` §16 (conversion pipeline, processing graph, encoder verification)
- `docs/test-plan-and-test-image-matrix.md` §9.9 (filename fixtures), §11 (output verification)

## Technical Constraints

- Every resize must derive from the canonical oriented source, never from a smaller generated variant.
- Metadata removal must happen *after* orientation correction and color transformations.
- The pipeline must not load the entire maximum-size file (25 MiB compressed, 80 MP decoded) into a Python pixel array — use pyvips lazy evaluation and bounded file/spool handling.
- Quality scales differ between encoders — do not equate them.
- JPEG always uses `.jpg` extension, never `.jpeg`.

## Acceptance Criteria

1. `verify_encoders()` passes without error in the worker Docker container.
2. A 2400×1600 JPEG can be resized to 400px wide and encoded as AVIF, WebP, JPEG, and PNG — all producing valid, decodable output.
3. An orientation-6 JPEG (90° clockwise) produces a correctly oriented output with swapped width/height.
4. A transparent PNG resized and encoded as PNG preserves transparency; encoded as JPEG with `#ffffff` background produces an opaque result.
5. Metadata stripping removes synthetic EXIF GPS values from the output.
6. Safe filename generation passes all test cases.
7. All unit tests pass with `pytest tests/unit/test_conversion/`.
