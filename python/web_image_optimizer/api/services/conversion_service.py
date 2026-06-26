from __future__ import annotations

import json
import re
from typing import Any

from web_image_optimizer.api import tasks
from web_image_optimizer.api.errors import ProblemException
from web_image_optimizer.api.services.job_service import fingerprint_payload
from web_image_optimizer.config import Settings
from web_image_optimizer.conversion.pipeline import OutputFormat
from web_image_optimizer.jobs.idempotency import IdempotencyConflictError, IdempotencyRepository
from web_image_optimizer.jobs.repository import Job, JobConflictError, JobRepository
from web_image_optimizer.jobs.states import JobState
from web_image_optimizer.manifests.builder import FORMAT_ORDER

SUPPORTED_OUTPUT_FORMATS: tuple[OutputFormat, ...] = ("avif", "webp", "jpeg", "png")
HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


class ConversionService:
    """Validates and submits conversion configurations.

    Handles server-side re-validation of formats, widths, quality, transparency,
    upscaling confirmation, and resource limits. On success, stores the immutable
    configuration and enqueues the Celery conversion task.
    """

    def __init__(
        self,
        jobs: JobRepository,
        idempotency: IdempotencyRepository,
        settings: Settings,
    ) -> None:
        self.jobs = jobs
        self.idempotency = idempotency
        self.settings = settings

    def submit_conversion(
        self,
        job_id: str,
        job: Job,
        session_hash: str,
        idempotency_key: str,
        *,
        formats: list[OutputFormat],
        widths: list[int],
        quality: dict[str, int],
        jpeg_background: str | None,
        confirmed_upscaled_widths: list[int],
        image_role: str,
        sizes: str | None,
        asset_path: str,
        alt_text: str,
        decorative: bool,
        include_preload: bool,
        code_targets: list[str],
        configuration_schema_version: int,
    ) -> dict[str, Any]:
        validated = self._validate_conversion(
            job=job,
            formats=formats,
            widths=widths,
            quality=quality,
            jpeg_background=jpeg_background,
            confirmed_upscaled_widths=confirmed_upscaled_widths,
            image_role=image_role,
            sizes=sizes,
            asset_path=asset_path,
            alt_text=alt_text,
            decorative=decorative,
            include_preload=include_preload,
            code_targets=code_targets,
            configuration_schema_version=configuration_schema_version,
        )
        fingerprint = fingerprint_payload({"job_id": job_id, **validated})

        try:
            replay, result = self.idempotency.check_or_set(
                session_hash, f"submit_conversion:{job_id}", idempotency_key, fingerprint
            )
        except IdempotencyConflictError as exc:
            raise ProblemException(
                status_code=409,
                code="idempotency_conflict",
                title="Idempotency key conflict",
                detail="This Idempotency-Key was already used with different conversion input.",
            ) from exc

        if replay and result is not None:
            return result

        if job.state != JobState.READY_FOR_CONFIGURATION:
            raise ProblemException(
                status_code=409,
                code="job_state_conflict",
                title="Job state conflict",
                detail="Conversion can only be submitted after source analysis completes.",
            )

        try:
            self.jobs.update_job(
                job_id,
                validated_configuration_json=json.dumps(
                    validated, sort_keys=True, separators=(",", ":")
                ),
                configuration_hash="sha256:" + fingerprint,
            )
            self.jobs.transition(job_id, JobState.READY_FOR_CONFIGURATION, JobState.QUEUED)
        except JobConflictError as exc:
            raise ProblemException(
                status_code=409,
                code="job_state_conflict",
                title="Job state conflict",
                detail="The job state changed before conversion could be queued.",
            ) from exc

        tasks.enqueue_conversion(job_id)
        result = {
            "job_id": job_id,
            "state": JobState.QUEUED.value,
            "variant_count": len(validated["formats"]) * len(validated["widths"]),
        }
        self.idempotency.record_result(
            session_hash, f"submit_conversion:{job_id}", idempotency_key, result
        )
        return result

    def _validate_conversion(
        self,
        job: Job,
        *,
        formats: list[OutputFormat],
        widths: list[int],
        quality: dict[str, int],
        jpeg_background: str | None,
        confirmed_upscaled_widths: list[int],
        image_role: str,
        sizes: str | None,
        asset_path: str,
        alt_text: str,
        decorative: bool,
        include_preload: bool,
        code_targets: list[str],
        configuration_schema_version: int,
    ) -> dict[str, Any]:
        analysis = _loads_json(job.get("analysis_json"))
        source_width = int(analysis.get("source_width", 0) or 0)
        has_transparency = bool(
            analysis.get("has_alpha") or analysis.get("meaningful_transparency")
        )
        sorted_formats = sorted(set(formats), key=lambda f: FORMAT_ORDER[f])
        sorted_widths = sorted(set(widths))

        _validate_width_limits(sorted_widths, self.settings)
        _validate_variant_count(sorted_formats, sorted_widths, self.settings)
        normalized_quality = _normalize_quality(quality, sorted_formats, self.settings)
        _validate_jpeg_background(sorted_formats, has_transparency, jpeg_background)
        _validate_upscaling(sorted_widths, source_width, confirmed_upscaled_widths)

        largest_width = max(sorted_widths)
        return {
            "configuration_schema_version": configuration_schema_version,
            "formats": sorted_formats,
            "widths": sorted_widths,
            "quality": normalized_quality,
            "jpeg_background": jpeg_background,
            "confirmed_upscaled_widths": sorted(set(confirmed_upscaled_widths)),
            "image_role": image_role,
            "sizes": sizes or f"(max-width: {largest_width}px) 100vw, {largest_width}px",
            "asset_path": asset_path,
            "alt_text": alt_text,
            "decorative": decorative,
            "include_preload": include_preload,
            "code_targets": list(dict.fromkeys(code_targets)),
        }


def _validate_width_limits(widths: list[int], settings: Settings) -> None:
    if len(widths) > settings.max_output_widths:
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail=f"At most {settings.max_output_widths} unique widths are allowed.",
            field="widths",
        )
    if any(w > settings.max_width for w in widths):
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail=f"Output widths must be less than or equal to {settings.max_width}px.",
            field="widths",
        )


def _validate_variant_count(
    formats: list[OutputFormat], widths: list[int], settings: Settings
) -> None:
    if len(formats) * len(widths) > settings.max_variants:
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail=f"At most {settings.max_variants} generated variants are allowed.",
            field="formats",
        )


def _normalize_quality(
    requested: dict[str, int], formats: list[OutputFormat], settings: Settings
) -> dict[str, int | str]:
    allowed = set(SUPPORTED_OUTPUT_FORMATS)
    for fmt, value in requested.items():
        if fmt not in allowed:
            raise ProblemException(
                status_code=422,
                code="invalid_conversion_configuration",
                title="Invalid conversion configuration",
                detail=f"Unsupported quality format: {fmt}.",
                field=f"quality.{fmt}",
            )
        if not 1 <= int(value) <= 100:
            raise ProblemException(
                status_code=422,
                code="invalid_conversion_configuration",
                title="Invalid conversion configuration",
                detail="Quality values must be integers from 1 through 100.",
                field=f"quality.{fmt}",
            )

    defaults = {
        "avif": settings.default_avif_quality,
        "webp": settings.default_webp_quality,
        "jpeg": settings.default_jpeg_quality,
    }
    quality: dict[str, int | str] = {}
    for fmt in formats:
        if fmt == "png":
            quality[fmt] = "lossless"
        else:
            quality[fmt] = requested.get(fmt, defaults[fmt])
    return quality


def _validate_jpeg_background(
    formats: list[OutputFormat], has_transparency: bool, jpeg_background: str | None
) -> None:
    if (
        "jpeg" in formats
        and has_transparency
        and (not jpeg_background or not HEX_COLOR_PATTERN.match(jpeg_background))
    ):
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail=(
                "jpeg_background must be a hex color when JPEG is selected "
                "for a transparent source."
            ),
            field="jpeg_background",
        )


def _validate_upscaling(widths: list[int], source_width: int, confirmed: list[int]) -> None:
    if not source_width:
        return
    upscaled = [w for w in widths if w > source_width]
    confirmed_set = set(confirmed)
    unconfirmed = [w for w in upscaled if w not in confirmed_set]
    if unconfirmed:
        raise ProblemException(
            status_code=422,
            code="invalid_conversion_configuration",
            title="Invalid conversion configuration",
            detail="Upscaled widths must be explicitly confirmed.",
            field="confirmed_upscaled_widths",
        )


def _loads_json(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    loaded = json.loads(value)
    return loaded if isinstance(loaded, dict) else {}
