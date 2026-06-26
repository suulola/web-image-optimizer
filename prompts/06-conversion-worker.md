# Prompt 06: Conversion Worker

## Context

The backend has upload, validation, source analysis, and recommendations working end-to-end. A user can upload an image and get back analysis results with recommended formats, widths, and quality. The image processing core (pyvips pipeline) can decode, resize, and encode images. The job state machine supports all 10 states with atomic transitions.

## What to Build

Implement the Celery conversion task that processes all requested format×width combinations, verifies every output, and constructs the canonical manifest draft. This is the core value-producing worker. Prompt 07 adds packaging and final completion.

### Module: `python/web_image_optimizer/conversion/`

#### `tasks.py` — Celery conversion task

Register a Celery task `run_conversion` that:

1. **Acquires a processing lease** (Redis `SET NX PX`, renewable).
2. **Loads the immutable validated configuration** from the job record (formats, widths, quality, jpeg_background, confirmed_upscaled_widths, image_role).
3. **Revalidates resource limits:** maximum eight unique widths and 32 format×width variants by default.
4. **Transitions** the job from `queued` to `processing`.
5. **Downloads/spools and decodes** the source from quarantine.
6. **Applies orientation and color normalization** once.
7. **For each format×width combination:**
   a. Check the **cancellation flag** (`job:{job_id}:cancel`). If set, transition to `cancelled` and schedule cleanup.
   b. Resize to the target width (from the canonical source, not a previous resize).
   c. Encode with the specified quality and format settings.
   d. For JPEG with transparent source: flatten against the validated background color.
   e. Preserve transparency for AVIF, WebP, PNG.
   f. Strip metadata.
   g. Generate the deterministic asset ID from `job_id + config_hash + format + width`.
   h. Generate the safe display filename using the naming module.
   i. Upload to `jobs/{job_id}/outputs/{asset_id}/{safe-filename}`.
   j. **Verify** the uploaded object: exists, decodes, correct format, correct dimensions, positive byte size.
   k. Record the asset in a growing manifest list.
   l. Report progress: `completed_units / total_units`.
   m. Track cumulative generated-image bytes and fail with `output_limit` before exceeding 256 MiB by default.
8. **Enter Packaging** — transition to `packaging` state. Cancellation is now disabled.
9. Build and store the canonical manifest draft at `jobs/{job_id}/manifest/manifest.json`.
10. Call a packaging interface that is initially allowed to raise a clear `packaging_not_implemented` development error. Prompt 07 implements this interface, updates the final manifest, and calls atomic completion.

Do not mark a job `completed` in this prompt. Completion requires the ZIP and final manifest from Prompt 07.

### Module: `python/web_image_optimizer/manifests/`

#### `builder.py` — Manifest construction

Build the canonical internal manifest from verified outputs:

```json
{
  "manifest_version": 1,
  "job_id": "...",
  "rule_version": "1",
  "template_version": "1",
  "configuration_hash": "sha256:...",
  "source": {
    "display_filename": "hero-photo.jpg",
    "format": "jpeg",
    "size_bytes": 7340032,
    "width": 2400,
    "height": 1260,
    "transparency": "none",
    "classification": "likely_photograph"
  },
  "configuration": {
    "formats": ["avif", "webp", "jpeg"],
    "widths": [400, 800, 1200, 1600, 2400],
    "quality": { "avif": 50, "webp": 75, "jpeg": 80 },
    "image_role": "hero_lcp",
    "sizes": "(max-width: 2400px) 100vw, 2400px",
    "fallback_format": "jpeg"
  },
  "assets": [
    {
      "asset_id": "...",
      "filename": "hero-photo-400.avif",
      "format": "avif",
      "mime_type": "image/avif",
      "width": 400,
      "height": 210,
      "size_bytes": 18420,
      "quality": 50,
      "transparency": "not_applicable",
      "upscaled": false,
      "storage_ref": "jobs/{job_id}/outputs/{asset_id}/hero-photo-400.avif"
    }
  ],
  "default_asset_id": "...",
  "warnings": [],
  "package": null,
  "completed_at": null,
  "expires_at": null
}
```

**Fallback selection** (for the `img` src):
- Transparent sources: PNG > WebP > AVIF
- Opaque sources: JPEG > PNG > WebP > AVIF

**Default asset:** The largest generated width in the selected fallback format.

**Asset ordering:** By format (AVIF, WebP, JPEG, PNG), then by width ascending within each format.

### Retry and failure handling

- **Retryable failures:** Temporary S3 errors, temporary Redis errors, worker interruption before a terminal commit. Max 3 total attempts with exponential backoff + jitter.
- **Non-retryable failures:** Corrupt source, dimension/pixel/time limit exceeded, deterministic encode failure, user cancellation, expired job.
- On terminal failure: transition to `failed` with the appropriate `failure_category` and `failure_retryable` flag. Schedule cleanup of partial outputs.

### All-or-nothing rule

If any single requested output cannot be generated (encoder fails for one format×width), the entire job fails. No partial package is ever presented as successful.

### Tests

- Integration test: Submit a conversion for a 2400×1600 JPEG with formats=[avif, webp, jpeg] and widths=[400, 800] → 6 assets generated, all verifiable in S3, manifest draft stored, and job reaches `packaging`.
- Integration test: Submit with a transparent PNG and JPEG format → verify JPEG output is flattened with the specified background color, manifest records `transparency: "flattened"`.
- Integration test: Set cancellation flag before processing starts → job transitions to `cancelled`, no outputs remain.
- Integration test: More than eight widths or 32 variants is rejected before processing.
- Integration test: Crossing the generated-image byte limit fails with `output_limit` and exposes no successful partial package.
- Unit test: Fallback selection for opaque (JPEG first) and transparent (PNG first) sources.
- Unit test: Asset ordering in manifest (AVIF before WebP, widths ascending).
- Unit test: Progress reporting calculates correct completed/total units.

## Reference Documentation

- `docs/conversion-and-recommendation-rules.md` §10 (pipeline rules), §11 (naming), §12 (savings calculations), §13 (fallback selection)
- `docs/technical-system-specification.md` §16 (conversion pipeline), §17 (retries and cancellation), §13.5–13.7 (lease, cancellation flag, counter)

## Technical Constraints

- Every resize derives from the canonical oriented source, never from a smaller generated variant.
- The worker must check the cancellation flag before each format×width unit and before entering Packaging.
- Once Packaging begins, cancellation is rejected.
- Processing time and memory must be bounded — configurable hard timeout (default 120s).
- Asset IDs are deterministic from job_id + config_hash + format + width, so duplicate workers write to the same keys.

## Acceptance Criteria

1. A 3-format × 5-width conversion produces exactly 15 verified assets in S3.
2. The manifest contains correct dimensions, byte sizes, and format for every asset.
3. The job reaches `packaging` only after all requested assets and the manifest draft verify.
4. Cancellation during processing stops the job and cleans up partials.
5. A simulated encoder failure for one asset fails the entire job (no partial package).
6. Retry after a transient S3 failure succeeds without duplicate visible outputs.
7. All tests pass.
