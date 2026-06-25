# Test Plan and Test-Image Matrix

## Web Image Optimizer

**Status:** Draft  
**Version:** 0.1  
**Last updated:** June 25, 2026  
**Scope:** MVP release verification  
**Related documents:**

- [Product Requirements Document](./product-requirements.md)
- [MVP Scope and Future Feature List](./mvp-scope-and-future-features.md)
- [User Flows](./user-flows.md)
- [Functional and Non-Functional Requirements](./functional-and-non-functional-requirements.md)
- [User Stories and Acceptance Criteria](./user-stories-and-acceptance-criteria.md)
- [Conversion and Recommendation Rules](./conversion-and-recommendation-rules.md)
- [Screen-Level UX Specification](./screen-level-ux-specification.md)
- [Technical System Specification](./technical-system-specification.md)

## 1. Purpose

This document defines how the Web Image Optimizer MVP is verified before release.

It establishes:

- Test scope and quality objectives
- Requirement traceability
- Test levels and ownership
- Test environments and data controls
- The canonical test-image matrix
- Functional, API, worker, and browser scenarios
- Security, privacy, accessibility, performance, and reliability testing
- Retention and cleanup verification
- Release gates and evidence requirements

The plan is intentionally implementation-oriented. Individual automated test cases may live in source files or a test-management system, but each must retain the identifiers and traceability defined here.

## 2. Quality objectives

| ID | Objective |
| --- | --- |
| TQ-001 | Every MVP requirement has passing evidence or an explicitly approved release exception. |
| TQ-002 | Every supported input can produce every technically valid requested output. |
| TQ-003 | Unsupported, corrupt, animated, oversized, or malicious inputs fail safely. |
| TQ-004 | Generated assets match requested formats, dimensions, transparency, quality configuration, and metadata policy. |
| TQ-005 | Results, code examples, downloads, manifest, and ZIP remain mutually consistent. |
| TQ-006 | Duplicate requests, retries, crashes, and concurrent finalization cannot duplicate outputs or counter increments. |
| TQ-007 | Unauthorized users cannot access job state, previews, manifests, code, or files. |
| TQ-008 | Source and generated artifacts become inaccessible and are deleted according to retention policy. |
| TQ-009 | The core workflow meets WCAG 2.2 AA and works across the supported browser and device matrix. |
| TQ-010 | Production-equivalent infrastructure meets defined response, analysis, conversion, and state-visibility targets. |
| TQ-011 | Logs, analytics, browser storage, and public APIs contain no prohibited sensitive data. |
| TQ-012 | Release evidence is reproducible from pinned code, containers, configuration, and fixture versions. |

## 3. Scope

### 3.1 In scope

- Landing, trust, privacy, limits, and processed-image counter
- JPEG, PNG, and WebP source upload
- Static-image validation and analysis
- Source preview
- Deterministic recommendations
- Progressive configuration and local autosave
- AVIF, WebP, JPEG, and PNG generation
- Responsive widths and optional confirmed upscaling
- Quality presets and numeric settings
- Orientation, color, transparency, and metadata behavior
- Image-role loading recommendations
- Queueing, polling, retries, cancellation, and packaging
- Results, comparisons, warnings, and downloads
- HTML, React, Next.js, and Tailwind examples
- Manifest and ZIP consistency
- Anonymous session and job authorization
- Private object storage and signed downloads
- Retention, expiration, and cleanup
- Accessibility, compatibility, performance, security, privacy, observability, and operations

### 3.2 Out of scope

The MVP test plan does not certify:

- SVG processing
- GIF or video conversion
- Batch uploads
- HEIC, TIFF, PSD, PDF, or camera-raw processing
- Accounts or cross-device recovery
- Permanent hosting
- Public conversion API
- CDN publishing
- Smart cropping, art direction, or visual editing
- Framework targets other than HTML, React, Next.js, and Tailwind
- Multi-region disaster recovery
- Formal regulatory compliance certification

Unsupported-format rejection remains in scope.

## 4. Requirement baseline

The primary verification baseline is the functional and non-functional requirements document.

Current baseline:

| Requirement group | Count |
| --- | ---: |
| Functional requirements | 157 |
| Non-functional requirements | 76 |
| Total | 233 |

Counts must be recalculated automatically in CI when requirements change.

### 4.1 Traceability rule

Every MVP requirement must map to one or more:

- Automated test IDs
- Manual test IDs
- Inspection checklist IDs
- Load or security test IDs
- Approved exception IDs

Every test must map back to:

- Requirement IDs
- User story or flow where applicable
- Fixture IDs where applicable
- Environment and build under test

### 4.2 Test identifier format

```text
{AREA}-{TYPE}-{NUMBER}
```

Examples:

```text
UPL-E2E-001
CNV-INT-014
SEC-AUTH-006
PERF-LOAD-003
A11Y-SR-004
CLEAN-TIME-002
```

### 4.3 Evidence record

Each release test result records:

- Test ID and title
- Requirement IDs
- Build commit and image digest
- Environment
- Fixture IDs and fixture-manifest version
- Configuration version
- Start and completion time
- Pass, fail, blocked, or approved exception
- Relevant output, screenshot, trace, log, metric, or report
- Defect link when failed
- Reviewer for manual or security evidence

## 5. Test strategy

### 5.1 Test pyramid

The test suite should favor fast deterministic tests while preserving full workflow coverage.

| Level | Primary purpose | Typical execution |
| --- | --- | --- |
| Static checks | Formatting, types, schema, dependency, and configuration defects | Every change |
| Unit tests | Rules, validation, naming, calculations, transitions, serializers, and generators | Every change |
| Component tests | Frontend states, progressive sections, forms, and accessibility semantics | Every change |
| Contract tests | OpenAPI, public manifest, problem responses, and task schemas | Every change |
| Integration tests | Redis, storage, worker, queue, cleanup, and signed downloads | Every change or merge |
| End-to-end tests | Browser workflows across real API and worker services | Merge and release |
| Specialized tests | Security, accessibility, compatibility, performance, resilience, and usability | Scheduled and release |

### 5.2 Automation principle

Automate when a result is deterministic and repeatable.

Retain human review for:

- Visual compression quality
- First-time-user usability
- Screen-reader experience
- Content clarity
- Cloud permission review
- Threat-model review
- Operational runbook exercises

Manual review must use a checklist and produce evidence.

### 5.3 Independent oracles

Do not validate outputs only with the same library that generated them.

Use independent checks where practical:

- File signatures and MIME inspection
- Independent image decoding
- Metadata inspection
- ZIP inspection
- HTML validation
- TypeScript and framework builds
- Object-storage API checks
- Redis state assertions
- Browser accessibility tree inspection

## 6. Test ownership

| Area | Primary owner | Required reviewer |
| --- | --- | --- |
| Product rules and UX acceptance | Product/front-end engineer | Product owner |
| API and schemas | Backend engineer | Front-end or integration owner |
| Conversion and fixtures | Image-processing engineer | Backend engineer |
| Queue, storage, and cleanup | Backend/platform engineer | Security or operations reviewer |
| Security and privacy | Security owner or designated engineer | Independent technical reviewer |
| Accessibility | Front-end accessibility owner | Manual assistive-technology tester |
| Performance and capacity | Platform/backend engineer | Technical lead |
| Release decision | Technical lead | Product owner |

One person may hold multiple roles in a small team, but launch-blocking security and accessibility evidence should receive a second review.

## 7. Test environments

### 7.1 Local

Purpose:

- Unit and component development
- Fast integration checks
- Fixture debugging

May use:

- Containerized Redis
- S3-compatible local object storage
- Local API and worker

Local results do not satisfy production performance or cloud-permission release gates.

### 7.2 CI

Purpose:

- Deterministic automated verification
- Service integration
- Container and codec tests

CI must use:

- Pinned dependencies
- Ephemeral Redis
- Ephemeral S3-compatible storage
- Production application containers where practical
- Fixed fixture-manifest version

### 7.3 Staging

Purpose:

- Production-equivalent end-to-end testing
- Browser/device testing
- Load and failure injection
- Cloud permission and lifecycle verification
- Monitoring and alert testing

Staging must use:

- Production container images
- Production-equivalent Redis configuration
- Production-equivalent object storage
- HTTPS and real reverse-proxy routing
- The same encoder build as production
- Non-production credentials and isolated buckets

### 7.4 Production smoke environment

Purpose:

- Post-deployment health verification
- Minimal synthetic workflow

Production smoke tests:

- Use dedicated marked test jobs
- Do not increment the public processed-image counter
- Use non-sensitive synthetic images
- Clean up immediately
- Avoid sustained load

## 8. Test data management

### 8.1 Fixture repository

Canonical fixtures live under:

```text
tests/fixtures/images/
```

Recommended structure:

```text
tests/fixtures/images/
├── valid/
│   ├── jpeg/
│   ├── png/
│   └── webp/
├── orientation/
├── color/
├── transparency/
├── animation/
├── limits/
├── corrupt/
├── unsupported/
├── security/
└── generated/
```

### 8.2 Fixture manifest

Each fixture is registered in a version-controlled manifest:

```json
{
  "fixture_version": 1,
  "id": "IMG-JPEG-PHOTO-01",
  "path": "valid/jpeg/photo-landscape-baseline.jpg",
  "sha256": "...",
  "license": "project-generated",
  "expected": {
    "format": "jpeg",
    "width": 2400,
    "height": 1600,
    "animated": false,
    "transparency": "none",
    "orientation": 1
  }
}
```

The manifest must include:

- Stable fixture ID
- Relative path
- SHA-256 digest
- Provenance and license
- Expected decode facts
- Sensitive or restricted handling marker
- Applicable test groups

CI fails if a fixture digest changes without a manifest update.

### 8.3 Fixture privacy

- Use generated, public-domain, or appropriately licensed assets.
- Do not use personal customer images.
- Do not embed real GPS, owner, device serial, or identity data.
- Metadata-removal fixtures use synthetic sentinel values.
- Malicious fixtures remain in restricted test storage when repository security tooling would expose or execute them unsafely.

### 8.4 Generated boundary fixtures

Large and boundary fixtures may be generated deterministically during test setup to avoid repository bloat.

Generation scripts must:

- Use a pinned toolchain
- Record parameters and expected digest
- Avoid uncontrolled memory usage
- Never run against production storage

## 9. Canonical test-image matrix

### 9.1 Valid JPEG fixtures

| Fixture ID | Description | Key properties | Primary coverage |
| --- | --- | --- | --- |
| IMG-JPEG-PHOTO-01 | Baseline landscape photograph | 2400×1600, sRGB, opaque | Photo recommendations, all outputs, responsive widths |
| IMG-JPEG-PHOTO-02 | Progressive portrait photograph | 1600×2400, sRGB | Progressive decode, portrait aspect ratio |
| IMG-JPEG-SMALL-01 | Small source | 320×213 | Source-width recommendation, single-width code |
| IMG-JPEG-850-01 | Near-preset source | 850×567 | 10% near-source width rule |
| IMG-JPEG-GRAY-01 | Grayscale JPEG | 1200×800 | Color handling and output validity |
| IMG-JPEG-CMYK-01 | CMYK JPEG | 1600×1000, embedded profile | Web-safe color conversion |
| IMG-JPEG-ICC-01 | Non-sRGB ICC profile | 1800×1200 | Profile normalization |
| IMG-JPEG-META-01 | Synthetic EXIF/IPTC/XMP | GPS and device sentinel metadata | Metadata stripping and log/privacy checks |

### 9.2 EXIF orientation fixtures

Use one asymmetric image with visible corner labels for each orientation.

| Fixture ID | EXIF orientation | Expected canonical behavior |
| --- | ---: | --- |
| IMG-ORIENT-01 | 1 | No transform |
| IMG-ORIENT-02 | 2 | Horizontal mirror |
| IMG-ORIENT-03 | 3 | Rotate 180° |
| IMG-ORIENT-04 | 4 | Vertical mirror |
| IMG-ORIENT-05 | 5 | Transpose |
| IMG-ORIENT-06 | 6 | Rotate 90° clockwise |
| IMG-ORIENT-07 | 7 | Transverse |
| IMG-ORIENT-08 | 8 | Rotate 90° counterclockwise |

For orientations 5–8, reported width and height must reflect the oriented display dimensions.

### 9.3 Valid PNG fixtures

| Fixture ID | Description | Key properties | Primary coverage |
| --- | --- | --- | --- |
| IMG-PNG-GRAPHIC-01 | Flat graphic | Opaque RGB, sharp edges and text | Graphic recommendation, WebP/PNG |
| IMG-PNG-SCREEN-01 | Screenshot | Opaque RGB, many sharp edges | Screenshot quality and PNG warning behavior |
| IMG-PNG-ALPHA-01 | Meaningful alpha | RGBA with partial and fully transparent pixels | Transparency recommendations and preservation |
| IMG-PNG-OPAQUE-ALPHA-01 | Fully opaque alpha channel | RGBA, alpha always 255 | Meaningful-transparency distinction |
| IMG-PNG-PALETTE-01 | Indexed-color PNG | Palette plus transparency entry | Palette decode and alpha |
| IMG-PNG-GRAY-01 | Grayscale PNG | 8-bit grayscale | Decode and color handling |
| IMG-PNG-16BIT-01 | 16-bit PNG | High bit depth | Down-conversion policy and visual validation |
| IMG-PNG-INTERLACED-01 | Interlaced PNG | Static | Decode compatibility |
| IMG-PNG-META-01 | PNG metadata sentinels | Text chunks and profile | Metadata removal |

### 9.4 Valid WebP fixtures

| Fixture ID | Description | Key properties | Primary coverage |
| --- | --- | --- | --- |
| IMG-WEBP-LOSSY-01 | Lossy photograph | Opaque | Unknown WebP recommendation and conversion |
| IMG-WEBP-LOSSLESS-01 | Lossless graphic | Opaque | Decode and graphic outputs |
| IMG-WEBP-ALPHA-01 | WebP with meaningful alpha | Lossy or lossless alpha | Transparency preservation |
| IMG-WEBP-META-01 | Metadata-bearing WebP | Synthetic EXIF/XMP/ICC | Metadata removal and color handling |

### 9.5 Animated fixtures

| Fixture ID | Format | Expected result |
| --- | --- | --- |
| IMG-ANIM-GIF-01 | Animated GIF | Reject as unsupported animated input with MP4/WebM guidance |
| IMG-ANIM-WEBP-01 | Animated WebP | Detect animation and reject |
| IMG-ANIM-PNG-01 | APNG | Detect animation where decoder supports it and reject |

Static GIF remains unsupported and is covered under unsupported formats.

### 9.6 Unsupported-format fixtures

| Fixture ID | Input | Expected result |
| --- | --- | --- |
| IMG-UNSUP-SVG-01 | Benign SVG | Reject; explain SVG is outside MVP |
| IMG-UNSUP-SVG-02 | SVG containing script/external reference | Reject without rendering or executing |
| IMG-UNSUP-GIF-STATIC-01 | Static GIF | Reject; list supported input |
| IMG-UNSUP-HEIC-01 | HEIC | Reject; list supported input |
| IMG-UNSUP-TIFF-01 | TIFF | Reject; list supported input |
| IMG-UNSUP-PDF-01 | PDF with image | Reject; list supported input |
| IMG-UNSUP-PSD-01 | PSD | Reject; list supported input |
| IMG-UNSUP-TEXT-01 | Plain text renamed `.jpg` | Reject by content |
| IMG-UNSUP-EXEC-01 | Executable header renamed `.png` | Reject by content |

### 9.7 Corrupt and suspicious fixtures

| Fixture ID | Description | Expected result |
| --- | --- | --- |
| IMG-CORR-JPEG-01 | Truncated JPEG | Safe decode failure |
| IMG-CORR-PNG-01 | Invalid PNG chunk or CRC | Safe decode failure |
| IMG-CORR-WEBP-01 | Truncated RIFF/WebP | Safe decode failure |
| IMG-CORR-ZERO-01 | Zero-byte file | Reject |
| IMG-CORR-RANDOM-01 | Random bytes | Reject |
| IMG-CORR-POLYGLOT-01 | Valid image signature with suspicious appended content | Decode safely or reject according to policy; never execute content |
| IMG-CORR-HUGE-META-01 | Excessive metadata payload within byte limit | Bound parsing and remove metadata |
| IMG-CORR-DECOMP-01 | High expansion-ratio image | Enforce dimension/pixel/resource limits |

### 9.8 Limit and boundary fixtures

These are generated for the active deployment limits.

| Fixture ID | Boundary | Expected result |
| --- | --- | --- |
| IMG-LIMIT-BYTES-MINUS | Maximum bytes minus 1 | Eligible if otherwise valid |
| IMG-LIMIT-BYTES-EXACT | Exact maximum bytes | Eligible if limit is inclusive |
| IMG-LIMIT-BYTES-PLUS | Maximum bytes plus 1 | Reject with 413 or safe limit error |
| IMG-LIMIT-WIDTH-EXACT | Width exactly 12,000 | Eligible if pixels and bytes valid |
| IMG-LIMIT-WIDTH-PLUS | Width 12,001 | Reject |
| IMG-LIMIT-HEIGHT-EXACT | Height exactly 12,000 | Eligible if pixels and bytes valid |
| IMG-LIMIT-HEIGHT-PLUS | Height 12,001 | Reject |
| IMG-LIMIT-PIXELS-MINUS | 79,999,999 pixels or nearest practical below-boundary dimensions | Eligible |
| IMG-LIMIT-PIXELS-EXACT | 80,000,000 pixels | Eligible if inclusive |
| IMG-LIMIT-PIXELS-PLUS | More than 80,000,000 pixels | Reject before conversion |

If a provider or decoder cannot safely create an exact fixture, use deterministic header-level or generated dimensions that exercise the same server boundary without weakening the production check.

### 9.9 Filename fixtures

| Fixture ID | Source name | Expected safe base |
| --- | --- | --- |
| IMG-NAME-01 | `Hero Photo.JPG` | `hero-photo` |
| IMG-NAME-02 | `../../secret.jpg` | `secret` or safe equivalent with no path components |
| IMG-NAME-03 | `résumé image.png` | Deterministic normalized safe base |
| IMG-NAME-04 | `---.webp` | `image` |
| IMG-NAME-05 | Very long filename | Base truncated to configured limit |
| IMG-NAME-06 | HTML/script-like filename | Escaped in UI and safely normalized for output |
| IMG-NAME-07 | Windows path separators | Directory components removed |
| IMG-NAME-08 | Repeated spaces and punctuation | Collapsed hyphens |

Expected Unicode transliteration or retention must be fixed by the naming implementation and fixture manifest before release.

## 10. Output matrix

### 10.1 Required format coverage

Every valid source format must be tested against every output:

| Input | AVIF | WebP | JPEG | PNG |
| --- | --- | --- | --- | --- |
| JPEG | Required | Required | Required | Required |
| PNG opaque | Required | Required | Required | Required |
| PNG transparent | Required | Required | Required with confirmed background | Required |
| WebP opaque | Required | Required | Required | Required |
| WebP transparent | Required | Required | Required with confirmed background | Required |

### 10.2 Required width coverage

For representative fixtures, test:

- One width
- All valid presets
- Source width added
- Custom width
- Duplicate widths
- Unsorted widths
- Width near source threshold
- Width greater than source without confirmation
- Width greater than source with confirmation
- Width at configured maximum
- Width above configured maximum

### 10.3 Required quality coverage

For AVIF, WebP, and JPEG:

- Smaller-file preset
- Balanced preset
- Higher-quality preset
- Numeric minimum 1
- Numeric maximum 100
- Invalid 0
- Invalid 101
- Fractional value
- String and null values

For PNG:

- Optimized lossless behavior
- Rejection or absence of lossy numeric quality

## 11. Image-output verification

Every generated asset test should assert:

- File exists
- Byte size is greater than zero
- Signature and MIME match requested format
- Independent decoder can open it
- Width and height match the manifest
- Aspect ratio matches expected rounded calculation
- Orientation is visually and structurally correct
- Transparency is preserved or flattened as configured
- JPEG uses `.jpg`
- Safe filename follows convention
- Unnecessary metadata is absent
- Required color rendering remains acceptable
- `upscaled` and `transparency_flattened` flags are correct

### 11.1 Transparency oracle

For alpha-preserving formats:

- Compare designated transparent, partial-alpha, and opaque sample pixels.
- Permit format-appropriate color tolerance.
- Alpha values must remain semantically equivalent.

For JPEG flattening:

- Transparent sample pixels match the selected background within lossy tolerance.
- Non-transparent sample regions remain visually consistent.
- Manifest records flattening and background.

### 11.2 Orientation oracle

Orientation fixtures use visible corner labels.

Pass conditions:

- Output pixel matrix has orientation applied.
- Output dimensions are canonical.
- Orientation metadata is absent or normalized so browsers do not rotate again.

### 11.3 Metadata oracle

Inspect generated files for:

- EXIF
- GPS
- IPTC
- XMP
- Comments
- Embedded thumbnails
- Editor-specific metadata

Synthetic sentinel values must be absent.

Required color-profile information may remain only when necessary for correct rendering and allowed by the color policy.

### 11.4 Visual quality review

Human review uses a calibrated or consistent display and 100% zoom for:

- Faces and skin gradients
- Fine texture
- Sky or smooth gradients
- High-contrast edges
- Small text in screenshots
- Transparency edges
- Color-profile conversion

Review the three presets for representative photo, screenshot, graphic, and transparent fixtures.

Release outcome:

- Defaults may be adjusted before release.
- Changes require rule-version and snapshot updates.
- The product must not expose internal perceptual scores as user guarantees.

### 11.5 Automated quality regression

Internal-only image metrics may detect major regressions.

Suitable checks:

- Pixel comparison for lossless PNG
- Alpha-plane comparison
- Structural or perceptual similarity thresholds for lossy outputs
- Edge preservation on screenshot fixtures
- Color-difference thresholds for profile conversion

Thresholds are fixture-specific and must not replace human default-quality review.

## 12. Unit-test plan

### 12.1 Recommendation rules

Cover:

- All FMT-001 through FMT-006 precedence cases
- Classification unknown behavior
- Transparency precedence
- Width recommendation examples
- Near-source deduplication threshold
- Quality defaults and presets
- Fallback selection
- Source and output format ordering
- Suggested `sizes`
- Image-role loading behavior
- Message severity and reason codes

### 12.2 Validation

Cover:

- File and configuration schemas
- Exact boundary inclusion
- Width normalization and sorting
- Quality validation
- JPEG background validation
- Upscaling confirmation scope
- Alt, path, and `sizes` escaping
- Unknown fields and schema versions

### 12.3 Calculations

Cover:

- Aspect ratio
- Output-height rounding
- Variant count
- Size-change percentage
- Larger-than-source labeling
- Smallest-format selection by width
- Expiration timestamps

### 12.4 Naming

Cover:

- Path stripping
- Unicode normalization
- Lowercasing
- Unsupported-character replacement
- Hyphen collapsing
- Empty fallback to `image`
- Maximum length
- Extension mapping
- Collision suffixes

### 12.5 Job state machine

Cover every allowed and forbidden transition.

Assertions:

- Terminal states are immutable.
- Failed-to-Queued requires retry authorization.
- Packaging cannot cancel.
- Stale lease cannot finalize.
- Finalization increments counter once.

### 12.6 Code generator

Snapshot and semantic tests cover:

- One and multiple formats
- One and multiple widths
- Transparent and opaque fallback
- All image roles
- Preload on and off
- Decorative and informative alt states
- Escaped paths and alt text
- HTML, React, Next.js, Tailwind HTML, and Tailwind React
- Framework-valid property names

Snapshots must be supplemented with parsers, type checks, or builds.

## 13. Frontend component tests

Cover:

- Upload initial, drag-over, progress, analyzing, cancelled, and error states
- Progressive-section availability and summaries
- Format-card checkbox semantics
- JPEG transparency controls
- Width chips, custom entry, and upscaling dialog
- Quality presets and advanced fields
- Role radio group and behavior preview
- Autosave status and restoration messages
- Error summary and focus targets
- Processing stages, reconnecting, retry, and cancellation
- Results table and mobile cards
- Code tabs and sub-options
- Copy and download local pending states
- Expired and lost-access screens

Component tests include automated accessibility checks, but automated checks do not replace manual screen-reader testing.

## 14. API contract tests

### 14.1 General contract

Verify:

- `/api/v1` versioning
- JSON and problem media types
- RFC 3339 timestamps
- Stable enum values
- Unknown response-field tolerance
- `X-Request-ID`
- `Cache-Control`
- Safe status codes
- No internal fields in public serializers

### 14.2 Session

Verify:

- Session creation sets Secure, HTTP-only, SameSite cookie
- Existing session refresh is idempotent
- Invalid or expired cookie returns safe authorization result
- Raw cookie is absent from logs and Redis key names

### 14.3 Job creation and upload

Verify:

- Idempotent job creation
- Declared values are not trusted
- Session receives job grant
- Unauthorized session cannot upload
- Upload streams in bounded memory
- Disconnect aborts partial multipart upload
- State changes to Analyzing only after source commit

### 14.4 Status and preview

Verify:

- Sanitized source analysis
- Correct link availability by state
- Preview requires grant
- Preview is bounded and metadata-free
- Original source cannot be fetched through preview route
- Unauthorized and nonexistent jobs have equivalent responses

### 14.5 Conversion submission

Verify:

- Full server-side revalidation
- Immutable configuration hash
- Correct variant count
- Same idempotency key returns original result
- Same key with changed payload returns 409
- New submission after queueing returns 409

### 14.6 Cancellation and retry

Verify:

- Allowed cancellation states
- Packaging cancellation returns 409
- UI cannot infer cancellation before confirmed state
- Retry available only for retryable Failed jobs
- Retry preserves logical job and configuration

### 14.7 Manifest, code, and downloads

Verify:

- Manifest only for Completed and unexpired jobs
- No storage references or signed URLs in public manifest
- Code endpoint does not persist shared edits
- Asset download validates manifest membership
- Package download references correct object
- Signed URL lifetime is configured correctly
- Expired job cannot refresh a URL

## 15. Integration-test plan

### 15.1 Redis

Verify:

- Atomic transitions
- Lease acquisition and expiration
- Stale-worker rejection
- Idempotency-key behavior
- Cancellation flag
- TTL application
- Persistent counter
- Non-eviction configuration in staging

### 15.2 Object storage

Verify:

- Bucket is private
- Public listing and anonymous GET fail
- Quarantine source is inaccessible through signed-download API
- Worker writes only allowed prefixes
- API cannot create public ACLs
- Cleanup role deletes only assigned prefixes
- Lifecycle safeguard is configured

### 15.3 Queue and worker

Verify:

- At-least-once duplicate delivery
- Late acknowledgement behavior
- Worker restart and requeue
- Retry backoff and attempt ceiling
- Missing encoder readiness failure
- Graceful shutdown
- Queue depth and oldest-job metrics

### 15.4 Packaging

Verify:

- ZIP derives from completed manifest
- Every declared image exists
- Every expected example exists
- README includes required settings and reminders
- Original upload is absent
- Duplicate and missing entries fail the job
- Archive entry paths are safe

### 15.5 Cleanup

Verify:

- Success, failure, cancellation, abandonment, and expiration paths
- Deleting already-missing objects is successful
- Transient storage error retries
- Persistent error alerts
- Sensitive Redis fields removed
- Expired tombstone remains only as configured

## 16. End-to-end browser scenarios

### E2E-01: Recommended photograph flow

1. Upload IMG-JPEG-PHOTO-01.
2. Verify AVIF, WebP, and JPEG recommendations.
3. Accept recommended widths and balanced quality.
4. Select Hero/LCP.
5. Convert.
6. Verify factual processing stages.
7. Verify assets, code, ZIP, downloads, and expiration.
8. Verify counter increments once.

### E2E-02: Transparent graphic flow

1. Upload IMG-PNG-ALPHA-01.
2. Verify AVIF, WebP, and PNG recommendations.
3. Confirm JPEG is not preselected.
4. Convert and verify preserved alpha.
5. Verify PNG fallback in `<picture>`.

### E2E-03: Transparent source to JPEG

1. Select JPEG.
2. Verify blocking background requirement.
3. Confirm a background.
4. Convert.
5. Verify flattened pixels and persistent Results warning.

### E2E-04: Responsive-width editing

- Add unordered and duplicate widths.
- Verify normalization.
- Add an upscaled width.
- Decline, then repeat and confirm.
- Verify manifest and Results marker.

### E2E-05: Autosave and refresh

- Change every permitted setting.
- Refresh.
- Verify compatible restoration.
- Upload a source with different dimensions/transparency.
- Verify revalidation and renewed confirmations.

### E2E-06: Processing refresh and reopen

- Start conversion.
- Refresh during Processing.
- Verify polling resumes.
- Close and reopen the results route in the same browser.
- Clear cookies and verify safe lost-access behavior.

### E2E-07: Cancellation

- Cancel while Queued.
- Cancel at safe Processing boundary.
- Attempt cancellation during Packaging.
- Verify no partial downloads or counter increments.

### E2E-08: Retryable failure

- Inject temporary storage or worker failure.
- Verify automatic retry state.
- Verify one manifest, one package, and one counter increment.

### E2E-09: Terminal failure

- Inject deterministic encoder failure.
- Verify safe terminal message and no partial package.

### E2E-10: Expiration

- Complete a job under shortened test retention.
- Verify exact expiration time.
- Advance controlled clock.
- Verify access revocation, failed signed-URL renewal, Expired screen, deletion, and unchanged historical counter.

### E2E-11: Counter unavailable

- Fail counter read.
- Verify upload and conversion remain operational.

### E2E-12: Unsupported and invalid inputs

- Exercise SVG, animated WebP, corrupt JPEG, oversized file, dimension breach, and pixel breach.
- Verify specific safe guidance.

## 17. Generated-code verification

### 17.1 HTML

Verify:

- Markup parses and validates.
- AVIF precedes WebP.
- Fallback is correct.
- `srcset` contains only generated assets.
- Width descriptors match files.
- `sizes`, width, height, alt, loading, decoding, and fetch priority match configuration.
- One-width output omits redundant `srcset`.

### 17.2 React

Verify:

- JSX parses and type checks.
- Uses `srcSet`, `className`, and `fetchPriority`.
- Escaping prevents code injection.
- Component compiles in the supported React project.

### 17.3 Next.js

Verify against the repository-pinned Next.js version:

- Import is valid.
- Component type checks and builds.
- Width, height, and `sizes` are correct.
- Current supported high-priority syntax appears only for Hero/LCP.
- Generated text accurately explains runtime optimization.

### 17.4 Tailwind

Verify:

- HTML and React variants compile where applicable.
- Conservative classes are present.
- Crop classes are absent.
- Classes are discoverable by the configured Tailwind build.

### 17.5 Injection cases

Test alt text and path values containing:

- Quotes
- Apostrophes
- Ampersands
- Angle brackets
- Newlines
- Unicode
- JSX-like expressions
- Script-like strings

Output must remain syntactically valid and semantically escaped.

## 18. Security test plan

### 18.1 Authorization

Test:

- Job ID without cookie
- Wrong session cookie
- Expired session
- Revoked grant
- Guessed random IDs
- Cross-job asset ID
- Manifest, preview, code, and download routes
- Equivalent nonexistent/unauthorized response behavior

### 18.2 CSRF and origin

Test state-changing requests with:

- Missing Origin
- Untrusted Origin
- Cross-site form submission
- Disallowed content type
- Spoofed forwarded host
- Valid same-origin request

### 18.3 Upload attacks

Test:

- MIME and extension spoofing
- Polyglot files
- Truncated files
- Excessive metadata
- Decompression bomb
- Slow upload
- Client disconnect
- Multiple multipart files
- Path-like filenames
- Unsupported SVG containing active content

### 18.4 Resource exhaustion

Test:

- Maximum accepted dimensions
- Maximum accepted pixels
- Many output combinations within limits
- AVIF-heavy concurrent jobs
- Queue saturation
- Worker memory pressure
- Processing hard timeout
- Per-session active-job limit
- Rate limits

### 18.5 Storage and downloads

Test:

- Public bucket access
- Object listing
- Prefix traversal
- Signing arbitrary object keys
- Signing asset from another job
- Signed URL expiry
- Content-Disposition injection
- Public ACL creation

### 18.6 Archive security

Test:

- `../` entry names
- Absolute paths
- Backslash traversal
- Duplicate names
- Unicode path ambiguity
- Original source inclusion

### 18.7 Web injection

Test filenames, metadata, errors, alt text, paths, and `sizes` for:

- HTML injection
- Attribute injection
- React/JSX injection
- Reflected and stored XSS
- Log injection

### 18.8 Dependency and container review

Release evidence includes:

- Dependency vulnerability scan
- Container vulnerability scan
- Non-root execution
- Read-only filesystem verification
- Linux capability review
- Worker egress and ingress review
- Required codec inventory

No unresolved critical vulnerability is permitted without a documented, time-bound exception approved by the technical and security owners.

## 19. Privacy test plan

### 19.1 Browser storage inspection

Inspect local storage, session storage, IndexedDB, Cache Storage, and accessible cookies.

Confirm absence of:

- Source and output bytes
- Preview blobs
- EXIF values
- Signed URLs
- Raw session cookie
- Job grants
- Storage keys

### 19.2 Logging inspection

Run workflows with unique synthetic sentinels in:

- Filename
- EXIF fields
- Alt text
- Asset path
- `sizes`

Search API, worker, edge, monitoring, and analytics outputs. Prohibited sentinels must not appear.

### 19.3 Analytics inspection

Verify events contain only approved names and non-sensitive categories.

Confirm no:

- Filename
- Image metadata
- Job token
- Signed URL
- User-entered code preference

### 19.4 Deletion verification

After cleanup:

- Object keys no longer exist.
- Signed URL renewal fails.
- Old signed URLs fail after their own expiry.
- Sensitive Redis fields are gone.
- Application shows only safe expiration information.
- Backup and provider lifecycle behavior matches the published policy and operational documentation.

## 20. Accessibility test plan

### 20.1 Automated checks

Run accessibility rules on:

- Landing initial and error states
- Upload progress
- Every Configure section
- Blocked submission
- Processing and reconnecting
- Results table/cards
- Code tabs and copy confirmation
- Every Error/Unavailable state

Automated violations fail CI according to agreed severity policy.

### 20.2 Keyboard-only workflow

Complete:

- File-picker upload
- Progressive configuration
- Format and width edits
- Upscaling dialog
- Conversion submission
- Cancellation
- Results navigation
- Code tabs
- Copy actions
- Individual and ZIP downloads
- Start-over action

Verify visible focus and no traps.

### 20.3 Screen-reader matrix

At minimum:

- VoiceOver with Safari on macOS
- NVDA with Firefox or Chrome on Windows

Recommended when available:

- VoiceOver on iOS Safari
- TalkBack on Android Chrome

Verify:

- Page headings and landmarks
- Upload instructions
- Progressive-section state
- Field descriptions and errors
- Error-summary links
- Live-region restraint
- Dialog focus
- Processing-stage announcements
- Table/card comprehension
- Tab semantics
- Copy confirmation

### 20.4 Visual accessibility

Verify:

- WCAG AA text and control contrast
- Non-color state indicators
- 200% text zoom
- Browser zoom up to 400% where applicable to WCAG reflow checks
- 320 CSS-pixel viewport
- Reduced motion
- High-contrast or forced-colors behavior where supported

## 21. Browser and device matrix

At release time, test the latest two stable versions of:

- Chrome desktop
- Edge desktop
- Firefox desktop
- Safari desktop

Mobile:

- Current iOS Safari on a supported iPhone-size viewport
- Current Chrome on Android

Additional responsive coverage:

- 320 CSS pixels
- 375–390 CSS pixels
- Tablet portrait
- Standard laptop
- Wide desktop

Core workflow tests must run in every required browser. Less critical code-copy and visual variations may use a risk-based subset if documented.

## 22. Performance and capacity plan

### 22.1 Performance profiles

| Profile | Example | Purpose |
| --- | --- | --- |
| P1 Small | 320 px JPEG, one format and width | Minimum overhead |
| P2 Typical photo | 2400×1600 JPEG, three formats, five widths | Primary target |
| P3 Transparent graphic | 1600×1200 RGBA PNG, three formats, four widths | Alpha workload |
| P4 Screenshot | 2560×1440 PNG, WebP and PNG, four widths | Sharp-edge workload |
| P5 Maximum accepted | Near byte/pixel limits, maximum valid outputs | Resource boundary |
| P6 AVIF-heavy | Several large photo jobs with AVIF | CPU saturation |

### 22.2 API load

Measure:

- Health and status p50, p95, p99
- Job creation latency
- Upload throughput and API memory
- Counter endpoint latency and cache behavior
- Download-signing latency
- Error rate

Release target:

- Health and status p95 below 500 ms under expected MVP load.

### 22.3 Analysis and conversion

Measure:

- Queue wait
- Analysis duration
- Per-format encoding duration
- Total job duration
- Peak worker RSS
- Temporary disk
- Object-storage bytes and requests

Release targets:

- Typical analysis under 3 seconds.
- Typical conversion under 30 seconds.
- State changes visible within 2 seconds.

Targets are evaluated on production-equivalent infrastructure with documented concurrency.

### 22.4 Concurrency benchmark

Run each worker concurrency candidate against:

- P2 mixed workload
- P3 transparent workload
- P6 AVIF-heavy workload

Select concurrency based on:

- Stable p95 duration
- No memory-limit kills
- Acceptable CPU saturation
- No sustained queue growth at expected load
- Safe behavior under one worker restart

### 22.5 Soak and spike tests

Soak:

- Sustained expected load for at least two hours
- Verify no memory leak, orphan objects, stranded jobs, or counter drift

Spike:

- Short burst above expected load
- Verify backpressure, rate limits, queue recovery, and API responsiveness

### 22.6 Performance regression

Store baseline results by:

- Commit
- Container digest
- Encoder version
- Worker resources
- Fixture profile

Material regression requires investigation or approved explanation.

## 23. Reliability and failure-injection plan

Inject:

- API restart during upload and polling
- Worker termination during analysis
- Worker termination during conversion
- Worker termination after outputs but before finalization
- Redis temporary outage
- Object-storage timeout
- Object-storage upload failure
- Package upload failure
- Counter finalization failure
- Cleanup deletion failure
- Monitoring endpoint failure

Verify:

- No false Completed state
- Safe retries
- No duplicate visible assets
- No duplicate counter increment
- No stranded jobs beyond recovery threshold
- No downloadable partial outputs
- Alerts trigger where specified

## 24. Retention and time-controlled tests

Use a controllable clock or shortened isolated retention values.

Test:

- Empty upload reservation at 30 minutes
- Abandoned analyzed job
- Completed job at 24 hours
- Failed/cancelled deletion target
- Session expiration
- Signed URL expiration
- Object-storage lifecycle fallback

Do not wait wall-clock production durations in routine CI.

At least one staging release test must validate real scheduler behavior rather than only mocked time.

## 25. Counter integrity plan

Test:

- Initial zero
- One successful job
- Multiple variants in one job
- Failed job
- Cancelled job
- Rejected upload
- Automatic retry
- Duplicate conversion request
- Duplicate Celery delivery
- Concurrent completion of many jobs
- Redis restart
- Application deployment
- Job expiration
- Public cache delay and refresh
- Marked production smoke job exclusion

Pass condition:

```text
public historical count =
unique non-test logical source jobs finalized Completed exactly once
```

## 26. Observability and operational tests

Verify:

- Liveness and readiness behavior
- Missing encoder fails worker readiness
- Redis failure fails readiness appropriately
- Metrics exist for every required category
- Alerts fire and recover
- User validation errors are distinct from server errors
- Request IDs correlate API and worker events
- Sensitive values are redacted
- Queue-age alert triggers
- Cleanup-overdue alert triggers
- Counter-finalization alert triggers

Runbook exercises:

- Drain and restart workers
- Recover a queue backlog
- Investigate a failed cleanup
- Rotate storage or Redis credentials
- Roll back an application deployment

## 27. Usability testing

### 27.1 Participants

Recruit representative participants from:

- Frontend developers
- Designers or no-code users
- Small-site owners or content managers

Recommended formative round:

- Five to eight participants total

### 27.2 Core task

> Turn the supplied large image into responsive website assets, choose an appropriate loading strategy, download the package, and identify the code you would use.

Observe:

- Whether users understand supported inputs
- Whether privacy and retention are noticed
- Whether recommendations reduce uncertainty
- Format and width comprehension
- Quality-control comprehension
- Hero/LCP versus below-the-fold understanding
- Ability to find downloads and code
- Confidence customizing alt text, paths, and `sizes`

### 27.3 Usability exit criteria

- Every participant completes the core flow without facilitator instruction that reveals the next control.
- No repeated critical misunderstanding causes unsafe output.
- Blocking usability defects are fixed or explicitly reviewed before release.

Usability findings do not replace accessibility testing.

## 28. Visual regression

Capture stable screenshots for:

- Landing initial and upload-error states
- Configure desktop and mobile
- JPEG transparency warning
- Upscaling dialog
- Processing stages
- Results table and mobile cards
- Code tabs
- Expired and lost-access states

Visual regression:

- Uses deterministic fixture data and fonts
- Masks dynamic timestamps and IDs
- Does not approve changes without review
- Supplements semantic and accessibility tests

## 29. Test execution cadence

### 29.1 Every change

- Formatting and linting
- Type checking
- Unit tests
- Component tests
- Schema and contract tests
- Generated-code snapshot and compile tests
- Targeted integration tests

### 29.2 Merge to main

- Full unit and integration suite
- Core end-to-end workflows
- Container codec smoke tests
- Automated accessibility checks
- ZIP and manifest inspection
- Dependency and container scan

### 29.3 Nightly or scheduled

- Full browser automation
- Expanded fixture matrix
- Failure injection
- Cleanup and time-controlled tests
- Performance smoke
- Security dynamic scan

### 29.4 Release candidate

- Full requirement traceability report
- Complete supported input/output matrix
- Staging end-to-end suite
- Manual accessibility
- Browser/device matrix
- Security and privacy review
- Production-equivalent load tests
- Cleanup and expiration tests
- Alert and runbook exercises
- Usability findings review

### 29.5 Post-deployment

- Health checks
- Synthetic test job excluded from counter
- Upload, analysis, conversion, manifest, and download smoke
- Verify monitoring and no new elevated error rate
- Immediate synthetic cleanup

## 30. Defect classification

| Severity | Definition | Release effect |
| --- | --- | --- |
| S0 Critical | Data exposure, arbitrary code execution, uncontrolled destructive action, or broad outage | Immediate stop; release prohibited |
| S1 High | Core flow unavailable, private files accessible, cleanup broken, corrupt outputs, false Completed state, or counter integrity failure | Release prohibited |
| S2 Medium | Important workflow defect with a workaround, significant accessibility failure, or incorrect guidance | Fix or explicit release exception |
| S3 Low | Cosmetic, minor content, or low-impact edge defect | May defer with tracking |

Any WCAG A or AA failure blocking the core workflow is at least S2 and may be S1 depending on impact.

## 31. Test pass criteria

A test passes only when:

- Preconditions are controlled and recorded.
- Actual result matches every stated expectation.
- No prohibited side effect occurs.
- Required cleanup completes.
- Evidence is retained.

A flaky test is not considered passing merely because a retry succeeds.

Flaky tests must:

- Be reported
- Receive an owner
- Be fixed or quarantined with an expiry
- Not silently disappear from release reporting

## 32. Release gates

Public MVP release is blocked unless all are true:

- All 233 baseline requirements have passing evidence or approved exceptions.
- No open S0 or S1 defect exists.
- No unapproved S2 defect affects core workflow, privacy, security, accessibility, or data integrity.
- JPEG, PNG, and WebP input matrices pass.
- AVIF, WebP, JPEG, and PNG output matrices pass.
- Orientation 1–8 pass.
- Transparency preserve and flatten paths pass.
- Metadata sentinel values are absent from outputs, logs, analytics, and browser storage.
- Required encoder startup and smoke tests pass in the production image.
- Generated HTML validates.
- React and Next.js examples build against pinned versions.
- ZIP and manifest consistency pass.
- Anonymous authorization and signed-download tests pass.
- Counter concurrency and restart tests pass.
- Expiration and cleanup tests pass.
- WCAG 2.2 AA audit has no launch-blocking finding.
- Supported browser and mobile workflows pass.
- Production-equivalent performance targets pass or receive an approved capacity decision.
- Monitoring, alerts, and operational runbooks are verified.
- User-facing privacy and retention copy matches deployed configuration.

## 33. Release exceptions

An exception must include:

- Requirement or test ID
- Defect and user impact
- Security, privacy, accessibility, and data-integrity assessment
- Workaround
- Scope and duration
- Owner
- Target fix date
- Technical lead approval
- Product owner approval
- Security or accessibility approval when applicable

S0 defects cannot receive release exceptions.

S1 exceptions are not permitted for public MVP release.

## 34. Test deliverables

Release evidence includes:

- Requirement traceability report
- Automated suite report
- Fixture manifest and digest report
- Input/output matrix report
- Browser/device report
- Accessibility audit
- Security and privacy report
- Performance and capacity report
- Cleanup and retention report
- Dependency and container scan
- Usability findings
- Open-defect and exception report
- Release sign-off

## 35. Initial traceability map

| Requirement groups | Primary test sections |
| --- | --- |
| FR-LND, FR-UPL, FR-ANL | 9, 13–16 |
| FR-CFG, FR-SAV, FR-FMT, FR-SIZ, FR-QLT, FR-ROL | 12–13, 16, 20, 27 |
| FR-JOB, FR-CNV, FR-PKG | 10–12, 14–16, 23–25 |
| FR-RES, FR-COD, FR-DWL | 11, 13–17 |
| FR-CNT, FR-EXP, FR-ERR | 15–16, 18–19, 23–26 |
| NFR-PER, NFR-SCL | 22–23 |
| NFR-REL, NFR-DAT | 15, 23–25 |
| NFR-SEC, NFR-PRI | 18–19 |
| NFR-ACC, NFR-USA, NFR-COM | 20–21, 27–28 |
| NFR-MNT, NFR-OBS | 26, 29, 34 |

The detailed automated traceability report must list individual requirement IDs. This grouped map is not a substitute for that report.

## 36. Completion criteria for the documentation phase

The documentation phase is complete when:

- This test plan is reviewed against all other product documents.
- No MVP requirement lacks a planned verification method.
- Test fixtures can be created or sourced legally and safely.
- Evidence-dependent architecture values have named benchmark tests.
- The implementation backlog includes test work with feature work rather than postponing testing to the end.

After this point, the project can move into repository scaffolding and implementation planning.
