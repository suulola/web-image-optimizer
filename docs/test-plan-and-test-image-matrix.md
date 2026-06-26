# Test Plan and Test-Image Matrix

## Web Image Optimizer

**Status:** Implementation baseline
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
| Functional requirements | 160 |
| Non-functional requirements | 81 |
| Total | 241 |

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

**Test pyramid:** Static checks → Unit → Component → Contract → Integration → End-to-end → Specialized (security, accessibility, performance, usability). Favor fast deterministic tests; retain human review for visual quality, usability, screen-reader experience, and threat modeling.

**Independent oracles:** Validate outputs with independent tools (not the generating library) — file signatures, independent decoders, metadata inspection, ZIP inspection, HTML validation, TypeScript builds, Redis/storage assertions.

## 6. Test ownership

Each area has a primary owner and required reviewer. Launch-blocking security and accessibility evidence must receive an independent second review. In small teams one person may hold multiple roles.

## 7. Test environments

**Local:** Unit/component development with containerized Redis and S3. Does not satisfy production release gates.
**CI:** Pinned dependencies, ephemeral Redis/S3, production containers, fixed fixture manifest.
**Staging:** Production-equivalent images, Redis, S3, HTTPS, and encoder build with non-production credentials.
**Production smoke:** Marked test jobs that don't increment the counter, clean up immediately.

## 8. Test data management

Fixtures live under `tests/fixtures/images/` organized by category (valid, orientation, color, transparency, animation, limits, corrupt, unsupported, security, generated).

Each fixture has a version-controlled manifest with stable ID, path, SHA-256 digest, license, and expected decode facts. CI fails if a digest changes without a manifest update. Use generated/public-domain assets only — no personal images, no real GPS/device/identity data. Boundary fixtures may be generated deterministically during test setup.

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
| JOB-LIMIT-WIDTHS-EXACT | Eight normalized unique widths | Eligible under the default limit |
| JOB-LIMIT-WIDTHS-PLUS | Nine normalized unique widths | Reject before queueing |
| JOB-LIMIT-VARIANTS-EXACT | 32 format-width combinations | Eligible under the default limit |
| JOB-LIMIT-VARIANTS-PLUS | More than 32 format-width combinations | Reject before queueing |
| JOB-LIMIT-OUTPUT-BYTES | Generated images cross 256 MiB | Fail safely with no successful partial package |
| JOB-LIMIT-ARTIFACT-BYTES | Total temporary job artifacts cross 512 MiB | Fail safely and schedule cleanup |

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
- Eight unique widths at the default limit
- Nine unique widths above the default limit
- Exactly 32 format-width variants
- More than 32 format-width variants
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

Cover: recommendation rules (FMT-001–006, classification, transparency, widths, quality, fallback, loading behavior, reason codes), validation (schemas, boundaries, normalization, escaping), calculations (aspect ratio, height, variant count, size-change %), naming (path stripping, Unicode, collision, length limits, extension mapping), job state machine (all transitions, terminal immutability, lease/finalize/counter), and code generator (all format/width/role/alt combinations, snapshot + type-check validation).

## 13. Frontend component tests

Cover all states for: upload flow, progressive sections, format cards, JPEG transparency, width controls, quality/role selectors, autosave, error summary, processing stages, results table/cards, code tabs, copy/download states, and error/expired screens. Include automated accessibility checks (but these don't replace manual screen-reader testing).

## 14. API contract tests

Verify: versioning, media types, timestamps, status codes, no internal fields in public serializers, session cookie security, idempotent job creation, streaming uploads, bounded memory, sanitized analysis, preview authorization, full server-side revalidation, idempotency-key behavior, cancellation state guards, manifest/code/download authorization, and signed URL lifecycle.

## 15. Integration-test plan

**Redis:** Atomic transitions, lease lifecycle, idempotency, cancellation flags, TTL, persistent counter, non-eviction config.
**Object storage:** Private bucket, no public access, quarantine isolation, prefix-scoped writes, lifecycle safeguards, and no retained noncurrent or replicated file copies beyond policy.
**Queue/worker:** Duplicate delivery, restart/requeue, stale-lease reconciliation, retry limits, missing encoder failure, graceful and forced shutdown.
**Packaging:** ZIP matches manifest, all images and examples present, original upload absent, safe archive paths.
**Cleanup:** All terminal paths, idempotent deletion, transient retries, persistent-error alerts, sensitive field removal.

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

**HTML:** Validates, correct source ordering, `srcset` matches manifest, role-based attributes, single-width omits `srcset`.
**React:** JSX parses, type checks, correct attributes (`srcSet`, `fetchPriority`), compiles.
**Next.js:** Builds against the pinned version, uses `fetchPriority="high"` for Hero/LCP by default, uses `preload` only when explicitly selected, avoids invalid prop combinations, emits no deprecated `priority` prop for Next.js 16+, and accurately explains runtime optimization.
**Tailwind:** Compiles, conservative classes present, no crop classes.
**Injection:** Test alt text and paths with quotes, angle brackets, newlines, Unicode, JSX expressions, and script strings — output must remain syntactically valid and escaped.

## 18. Security test plan

**Authorization:** Job ID without cookie, wrong/expired session, revoked grants, guessed IDs, cross-job access, equivalent nonexistent/unauthorized responses.
**CSRF:** Missing/untrusted Origin, cross-site form submission, disallowed content type.
**Security headers:** HSTS, CSP, MIME-sniffing prevention, frame restrictions, and referrer policy on production-equivalent responses.
**Upload attacks:** MIME/extension spoofing, polyglot files, truncated files, excessive metadata, decompression bombs, SVG with active content.
**Resource exhaustion:** Maximum dimensions/pixels, unique-width and variant limits, cumulative generated-byte and total-artifact limits, AVIF-heavy concurrent jobs, queue saturation, memory pressure, timeouts, rate limits.
**Storage:** Public access attempts, prefix traversal, cross-job signing, signed URL expiry, Content-Disposition injection.
**Archive:** Path traversal (`../`, absolute, backslash), duplicate names, original source inclusion.
**Web injection:** HTML/attribute/JSX injection and XSS through filenames, metadata, errors, alt text, and paths.
**Dependencies:** Vulnerability scans, non-root execution, read-only filesystem, capability review, worker network restrictions. No unresolved critical vulnerability without a documented, time-bound exception.

## 19. Privacy test plan

**Browser storage:** Confirm absence of image bytes, preview blobs, EXIF, signed URLs, session cookie, job grants, and storage keys.
**Logging:** Run workflows with synthetic sentinels in filename/EXIF/alt/path/sizes — search all outputs to confirm absence.
**Analytics:** Verify events contain only approved non-sensitive categories.
**Deletion:** After cleanup, object keys gone, signed URL renewal fails, sensitive Redis fields removed, application shows only safe expiration info.

## 20. Accessibility test plan

**Automated:** Run accessibility rules on all screens and states; violations fail CI.
**Keyboard-only:** Complete full workflow (upload through download) with visible focus and no traps.
**Screen reader:** VoiceOver/Safari (macOS) and NVDA/Chrome (Windows) minimum; verify headings, landmarks, section state, errors, live regions, dialog focus, and copy confirmation.
**Visual:** AA contrast, non-color indicators, 200% zoom, 320px viewport, reduced motion, forced colors.

## 21. Browser and device matrix

Desktop: latest 2 stable versions of Chrome, Edge, Firefox, Safari. Mobile: current iOS Safari + Chrome on Android. Viewports: 320px, 375–390px, tablet portrait, laptop, wide desktop. Core workflows must run in every required browser.

## 22. Performance and capacity plan

Six test profiles from P1 (small JPEG, one output) to P6 (AVIF-heavy concurrent jobs). Measure API latency, upload throughput, analysis/conversion duration, worker memory, and storage I/O.

**Release targets:** API p95 < 500 ms, analysis < 3 s, conversion < 30 s, state visibility < 2 s.

**Concurrency benchmark:** Test P2/P3/P6 workloads at each concurrency level — select based on stable p95, no OOM kills, acceptable CPU, and no sustained queue growth.

**Soak (2+ hours):** No memory leaks, orphan objects, stranded jobs, or counter drift.
**Spike:** Verify backpressure, rate limits, and recovery.

## 23. Reliability and failure-injection plan

Inject failures at: API restart, worker termination (during analysis/conversion/pre-finalization), Redis outage, storage timeout, package upload failure, counter finalization failure, cleanup failure, monitoring failure. Verify: no false Completed, safe retries, no duplicate assets/counter increments, no downloadable partials, alerts trigger.

## 24. Retention and time-controlled tests

Use controllable clocks or shortened retention. Test: upload reservation (30 min), abandoned jobs, completion expiration (24 h), failed/cancelled cleanup, session/URL expiration, storage lifecycle fallback. At least one staging test must validate real scheduler behavior.

## 25. Counter integrity plan

Test: initial zero, single job, multi-variant job, failed/cancelled/rejected jobs, retries, duplicate delivery, concurrent completion, Redis restart, deployment, expiration, cache behavior, authenticated internal smoke-job exclusion, and rejection or ignoring of any public attempt to set the synthetic-test flag. Pass condition: `count = unique non-test source jobs finalized Completed exactly once`.

## 26. Observability and operational tests

Verify health/readiness, missing-encoder failure, metrics coverage, alert fire/recovery, error categorization, request-ID correlation, sensitive-value redaction. Runbook exercises: worker drain, queue recovery, cleanup investigation, credential rotation, deployment rollback.

## 27. Usability testing

5–8 participants (developers, designers, content managers). Core task: convert a large image, choose loading strategy, download package, identify code. Exit criteria: all participants complete without facilitator instruction; no repeated critical misunderstanding; blocking defects fixed before release.

## 28. Visual regression

Stable screenshots for all screens and key states using deterministic fixtures. Mask dynamic values, require review for changes.

## 29. Test execution cadence

**Every change:** Static checks, unit, component, contract, snapshot/compile, targeted integration.
**Merge:** Full suite, e2e, codec smoke, accessibility, ZIP inspection, dependency scan.
**Nightly:** Browser automation, expanded fixtures, failure injection, cleanup tests, performance, security scan.
**Release candidate:** Full traceability report, complete input/output matrix, staging e2e, manual accessibility, browser/device matrix, security/privacy review, load tests, runbook exercises.
**Post-deployment:** Health checks, synthetic smoke (excluded from counter), monitoring verification.

## 30. Defect classification

| Severity | Definition | Release effect |
| --- | --- | --- |
| S0 Critical | Data exposure, code execution, broad outage | Release prohibited; no exceptions |
| S1 High | Core flow broken, private files accessible, corrupt outputs, counter failure | Release prohibited |
| S2 Medium | Important defect with workaround, significant accessibility failure | Fix or explicit exception |
| S3 Low | Cosmetic or low-impact edge defect | May defer with tracking |

WCAG A/AA core-workflow failures are at least S2.

## 31. Test pass and flaky-test policy

A test passes when preconditions are controlled, all expectations match, no prohibited side effects occur, and evidence is retained. Flaky tests are not considered passing on retry — they must be reported, owned, and fixed or quarantined.

## 32. Release gates

All 241 requirements pass (or have approved exceptions), no S0/S1 defects, input/output matrices pass, orientation 1–8 pass, transparency/metadata/encoder/HTML/React/Next.js/ZIP/authorization/counter/cleanup/accessibility/browser/performance/monitoring/privacy tests pass.

## 33. Release exceptions

Must include: requirement/test ID, user impact, security/privacy/accessibility assessment, workaround, scope, owner, target fix date, and lead+owner approvals. S0 cannot receive exceptions; S1 exceptions are not permitted for MVP.

## 34. Traceability map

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
| NFR-MNT, NFR-OBS | 26, 29 |

The automated traceability report must list individual requirement IDs — this grouped map is a summary only.
