from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from tempfile import NamedTemporaryFile
from typing import Any, BinaryIO, Literal, cast
from uuid import uuid4

from web_image_optimizer.config import Settings, get_settings
from web_image_optimizer.conversion.analysis import (
    SupportedSourceFormat,
    get_color_profile,
    has_alpha,
    has_meaningful_transparency,
)
from web_image_optimizer.conversion.pipeline import ProcessingPipeline
from web_image_optimizer.jobs.repository import JobConflictError, JobRepository, to_timestamp
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.recommendations import SourceRecommendationInput, recommend
from web_image_optimizer.storage.s3 import S3StorageClient, preview_key, quarantine_source_key
from web_image_optimizer.worker import celery_app

FailureCategory = Literal[
    "animated_image",
    "unsupported_format",
    "source_unreadable",
    "source_too_large",
]


@dataclass(frozen=True)
class AnalysisRejection(Exception):
    category: FailureCategory
    detail: str


@dataclass(frozen=True)
class ContainerInspection:
    animated: bool = False
    unsupported: bool = False
    candidate_format: SupportedSourceFormat | None = None


@celery_app.task(name="web_image_optimizer.analysis.analyze_source")  # type: ignore[untyped-decorator]
def analyze_source(job_id: str) -> str:
    return analyze_source_job(job_id)


def analyze_source_job(
    job_id: str,
    *,
    jobs: JobRepository | None = None,
    storage: S3StorageClient | None = None,
    settings: Settings | None = None,
) -> str:
    """Decode, validate, classify, and preview a source image.

    Downloads the source from S3 quarantine, checks format/animation/dimensions,
    builds recommendations, generates a bounded preview, and transitions the job
    to ready_for_configuration. Repositories are optional for test injection.
    """
    active_settings = settings or get_settings()
    repository = jobs or JobRepository()
    storage_client = storage or S3StorageClient()
    attempt_id = str(uuid4())

    job = repository.get_job(job_id)
    if job is None:
        return "missing"
    if job.state == JobState.READY_FOR_CONFIGURATION:
        return "already_ready"
    if job.state != JobState.ANALYZING:
        return f"skipped_{job.state.value}"

    if not repository.acquire_lease(job_id, attempt_id, active_settings.analysis_lease_ttl_ms):
        return "lease_held"

    try:
        return _analyze_with_lease(
            job_id,
            attempt_id=attempt_id,
            jobs=repository,
            storage=storage_client,
            settings=active_settings,
        )
    finally:
        repository.release_lease(job_id, attempt_id)


def _analyze_with_lease(
    job_id: str,
    *,
    attempt_id: str,
    jobs: JobRepository,
    storage: S3StorageClient,
    settings: Settings,
) -> str:
    source_key = quarantine_source_key(job_id)

    with NamedTemporaryFile(prefix=f"wio-analysis-{job_id}-", suffix=".source") as source_file:
        try:
            storage.download_fileobj(source_key, cast(BinaryIO, source_file))
            source_file.flush()
            source_file.seek(0)
        except Exception as exc:
            _fail_job(
                job_id,
                attempt_id=attempt_id,
                jobs=jobs,
                category="source_unreadable",
                detail="The uploaded source could not be read from temporary storage.",
            )
            return f"failed_source_unreadable:{exc.__class__.__name__}"

        try:
            result = analyze_source_file(source_file.name, settings=settings)
        except AnalysisRejection as rejection:
            _fail_job(
                job_id,
                attempt_id=attempt_id,
                jobs=jobs,
                category=rejection.category,
                detail=rejection.detail,
            )
            return f"failed_{rejection.category}"

    if not jobs.has_current_lease(job_id, attempt_id):
        return "stale_lease"

    preview_object_key = preview_key(job_id)
    storage.upload_object(preview_object_key, result.preview_bytes, "image/webp")

    try:
        jobs.update_job(
            job_id,
            analysis_json=json.dumps(result.analysis, sort_keys=True, separators=(",", ":")),
            recommendations_json=json.dumps(
                result.recommendations,
                sort_keys=True,
                separators=(",", ":"),
            ),
            preview_object_key=preview_object_key,
            preview_size_bytes=len(result.preview_bytes),
        )
        jobs.transition(
            job_id,
            JobState.ANALYZING,
            JobState.READY_FOR_CONFIGURATION,
            analyzed_at=to_timestamp(datetime.now(UTC)),
        )
    except JobConflictError:
        storage.delete_object(preview_object_key)
        return "state_conflict"

    return "ready_for_configuration"


@dataclass(frozen=True)
class SourceAnalysisResult:
    analysis: dict[str, Any]
    recommendations: dict[str, Any]
    preview_bytes: bytes


def analyze_source_file(path: str, *, settings: Settings | None = None) -> SourceAnalysisResult:
    active_settings = settings or get_settings()
    inspection = inspect_container(path)
    if inspection.animated:
        raise AnalysisRejection(
            "animated_image",
            "Animated images are not supported. Use MP4 or WebM for website animation.",
        )
    if inspection.unsupported:
        raise AnalysisRejection(
            "unsupported_format",
            "The source format is not supported. Upload a static JPEG, PNG, or WebP image.",
        )

    pipeline = ProcessingPipeline()
    try:
        image = pipeline.load_from_file(path, access="random")
    except Exception as exc:
        raise AnalysisRejection(
            "source_unreadable",
            "The uploaded source could not be decoded as a supported static image.",
        ) from exc

    if _n_pages(image) > 1:
        raise AnalysisRejection(
            "animated_image",
            "Animated images are not supported. Use MP4 or WebM for website animation.",
        )

    source_format = _source_format_from_loader(image)
    if source_format is None:
        raise AnalysisRejection(
            "unsupported_format",
            "The source format is not supported. Upload a static JPEG, PNG, or WebP image.",
        )

    source_width = int(image.width)
    source_height = int(image.height)
    _validate_dimensions(source_width, source_height, settings=active_settings)

    alpha = has_alpha(image)
    meaningful_transparency = has_meaningful_transparency(image)
    analysis: dict[str, Any] = {
        "source_format": source_format,
        "source_width": source_width,
        "source_height": source_height,
        "aspect_ratio": source_width / source_height,
        "has_alpha": alpha,
        "meaningful_transparency": meaningful_transparency,
        "color_profile": get_color_profile(image),
        "animated": False,
    }
    recommendations = recommend(
        SourceRecommendationInput(
            source_format=source_format,
            source_width=source_width,
            meaningful_transparency=meaningful_transparency,
            has_alpha=alpha,
        ),
        active_settings,
    )
    preview_bytes = _make_preview(image, pipeline, settings=active_settings)
    analysis["preview"] = {
        "format": "webp",
        "width": min(source_width, active_settings.preview_max_width),
        "byte_size": len(preview_bytes),
    }

    return SourceAnalysisResult(
        analysis=analysis,
        recommendations=dict(recommendations),
        preview_bytes=preview_bytes,
    )


def inspect_container(path: str) -> ContainerInspection:
    with open(path, "rb") as file:
        header = file.read(64)

    if header.startswith((b"GIF87a", b"GIF89a")):
        return ContainerInspection(animated=_gif_frame_count(path) > 1, unsupported=True)

    if _is_animated_webp_header(header):
        return ContainerInspection(animated=True, candidate_format="webp")

    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return ContainerInspection(candidate_format="webp")

    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        if _png_has_actl(path):
            return ContainerInspection(animated=True, candidate_format="png")
        return ContainerInspection(candidate_format="png")

    if header.startswith(b"\xff\xd8"):
        return ContainerInspection(candidate_format="jpeg")

    return ContainerInspection()


def _validate_dimensions(width: int, height: int, *, settings: Settings) -> None:
    pixels = width * height
    if (
        width < 1
        or height < 1
        or width > settings.max_width
        or height > settings.max_height
        or pixels > settings.max_pixels
    ):
        raise AnalysisRejection(
            "source_too_large",
            "The source dimensions exceed the active service limits.",
        )


def _make_preview(image: Any, pipeline: ProcessingPipeline, *, settings: Settings) -> bytes:
    target_width = min(int(image.width), settings.preview_max_width)
    working = (
        image if target_width == int(image.width) else pipeline.resize_to_width(image, target_width)
    )

    for width_scale in (1.0, 0.75, 0.5, 0.33, 0.25):
        candidate = working
        if width_scale < 1.0:
            reduced_width = max(1, int(target_width * width_scale))
            candidate = pipeline.resize_to_width(image, reduced_width)
        for quality in (75, 65, 55, 45, 35):
            encoded = pipeline.encode(candidate, "webp", quality=quality)
            if len(encoded.data) <= settings.preview_max_bytes:
                return encoded.data

    return pipeline.encode(candidate, "webp", quality=30).data


def _fail_job(
    job_id: str,
    *,
    attempt_id: str,
    jobs: JobRepository,
    category: FailureCategory,
    detail: str,
) -> None:
    if not jobs.has_current_lease(job_id, attempt_id):
        return
    now = datetime.now(UTC)
    try:
        jobs.transition(
            job_id,
            JobState.ANALYZING,
            JobState.FAILED,
            failure_category=category,
            failure_detail=detail,
            failed_at=to_timestamp(now),
            cleanup_due_at=to_timestamp(now),
        )
    except JobConflictError:
        return


def _source_format_from_loader(image: Any) -> SupportedSourceFormat | None:
    try:
        loader = str(image.get("vips-loader")).lower()
    except Exception:
        return None
    if "jpeg" in loader:
        return "jpeg"
    if "png" in loader:
        return "png"
    if "webp" in loader:
        return "webp"
    return None


def _n_pages(image: Any) -> int:
    try:
        return int(image.get("n-pages"))
    except Exception:
        return 1


def _is_animated_webp_header(header: bytes) -> bool:
    return (
        len(header) > 21
        and header[0:4] == b"RIFF"
        and header[8:12] == b"WEBP"
        and header[12:16] == b"VP8X"
        and bool(header[20] & 0b0000_0010)
    )


def _gif_frame_count(path: str) -> int:
    frames = 0
    with open(path, "rb") as file:
        while chunk := file.read(8192):
            frames += chunk.count(b"\x2c")
            if frames > 1:
                return frames
    return frames


def _png_has_actl(path: str) -> bool:
    with open(path, "rb") as file:
        return b"acTL" in file.read(1024 * 1024)
