from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypedDict

from web_image_optimizer.config import Settings, get_settings
from web_image_optimizer.conversion.analysis import SupportedSourceFormat
from web_image_optimizer.conversion.pipeline import OutputFormat
from web_image_optimizer.recommendations.messages import RecommendationMessage, message_for

Classification = Literal["likely_photograph", "likely_graphic", "unknown"]
QualityValue = int | Literal["lossless"]

RULE_VERSION = "1"


class RecommendationResult(TypedDict):
    rule_version: str
    formats: list[OutputFormat]
    widths: list[int]
    quality: dict[str, QualityValue]
    classification: Classification
    reason_codes: list[str]
    messages: list[RecommendationMessage]


@dataclass(frozen=True)
class SourceRecommendationInput:
    source_format: SupportedSourceFormat
    source_width: int
    meaningful_transparency: bool
    has_alpha: bool = False


def classify_source(
    source_format: SupportedSourceFormat,
    *,
    meaningful_transparency: bool,
) -> Classification:
    if source_format == "jpeg" and not meaningful_transparency:
        return "likely_photograph"
    return "unknown"


def recommend(
    source: SourceRecommendationInput,
    settings: Settings | None = None,
) -> RecommendationResult:
    """Build deterministic format, width, and quality recommendations for a source image."""
    active_settings = settings or get_settings()
    classification = classify_source(
        source.source_format,
        meaningful_transparency=source.meaningful_transparency,
    )
    formats, reason_codes = recommend_formats(
        source.source_format,
        classification=classification,
        meaningful_transparency=source.meaningful_transparency,
    )
    widths, width_reason_codes = recommend_widths_with_reasons(
        source.source_width,
        presets=active_settings.width_presets,
        max_widths=active_settings.max_output_widths,
    )
    reason_codes.extend(width_reason_codes)

    return {
        "rule_version": RULE_VERSION,
        "formats": formats,
        "widths": widths,
        "quality": quality_defaults(formats, active_settings),
        "classification": classification,
        "reason_codes": reason_codes,
        "messages": [message_for(code) for code in reason_codes],
    }


def recommend_formats(
    source_format: SupportedSourceFormat,
    *,
    classification: Classification,
    meaningful_transparency: bool,
) -> tuple[list[OutputFormat], list[str]]:
    if meaningful_transparency:
        return ["avif", "webp", "png"], ["transparency_preserved"]

    if classification == "likely_photograph":
        return ["avif", "webp", "jpeg"], ["photo_modern_with_fallback"]

    if classification == "likely_graphic":
        return ["webp", "png"], ["graphic_lossless_fallback"]

    if source_format == "jpeg":
        return ["avif", "webp", "jpeg"], ["opaque_jpeg_modern_with_fallback"]

    if source_format == "png":
        return ["webp", "png"], ["opaque_png_lossless_fallback"]

    return ["webp"], ["classification_uncertain"]


def recommend_widths(
    source_width: int,
    *,
    presets: list[int] | None = None,
    max_widths: int | None = None,
) -> list[int]:
    widths, _reason_codes = recommend_widths_with_reasons(
        source_width,
        presets=presets,
        max_widths=max_widths,
    )
    return widths


def recommend_widths_with_reasons(
    source_width: int,
    *,
    presets: list[int] | None = None,
    max_widths: int | None = None,
) -> tuple[list[int], list[str]]:
    if source_width < 1:
        raise ValueError("source_width must be positive")

    active_presets = sorted(presets or [400, 800, 1200, 1600])
    smallest_preset = active_presets[0]
    reason_codes: list[str] = []

    if source_width < smallest_preset:
        return [source_width], ["single_width_limited_srcset"]

    widths = [preset for preset in active_presets if preset <= source_width]
    if source_width not in widths:
        largest_included_preset = widths[-1] if widths else None
        widths.append(source_width)
        if largest_included_preset is not None and source_width <= int(
            largest_included_preset * 1.10
        ):
            widths.remove(largest_included_preset)
            reason_codes.append("width_near_source_deduplicated")

    widths = sorted(set(widths))
    if max_widths is not None:
        widths = widths[-max_widths:]
    return widths, reason_codes


def quality_defaults(
    formats: list[OutputFormat],
    settings: Settings | None = None,
) -> dict[str, QualityValue]:
    active_settings = settings or get_settings()
    quality: dict[str, QualityValue] = {}
    for output_format in formats:
        if output_format == "avif":
            quality[output_format] = active_settings.default_avif_quality
        elif output_format == "webp":
            quality[output_format] = active_settings.default_webp_quality
        elif output_format == "jpeg":
            quality[output_format] = active_settings.default_jpeg_quality
        elif output_format == "png":
            quality[output_format] = "lossless"
    return quality
