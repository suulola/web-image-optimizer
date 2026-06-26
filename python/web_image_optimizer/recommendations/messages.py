from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypedDict

Severity = Literal["info", "recommended", "warning", "confirmation_required", "blocking"]


class RecommendationMessage(TypedDict):
    code: str
    text: str
    severity: Severity


@dataclass(frozen=True)
class MessageTemplate:
    code: str
    text: str
    severity: Severity

    def to_dict(self) -> RecommendationMessage:
        return {"code": self.code, "text": self.text, "severity": self.severity}


MESSAGES: dict[str, MessageTemplate] = {
    "transparency_preserved": MessageTemplate(
        code="transparency_preserved",
        text=(
            "Recommended because the image uses transparency; AVIF and WebP preserve it "
            "with PNG as a lossless fallback."
        ),
        severity="recommended",
    ),
    "photo_modern_with_fallback": MessageTemplate(
        code="photo_modern_with_fallback",
        text="Recommended because the image appears photographic and does not use transparency.",
        severity="recommended",
    ),
    "graphic_lossless_fallback": MessageTemplate(
        code="graphic_lossless_fallback",
        text=(
            "Recommended because the image appears graphic-like; WebP is efficient and PNG "
            "keeps a lossless fallback."
        ),
        severity="recommended",
    ),
    "opaque_jpeg_modern_with_fallback": MessageTemplate(
        code="opaque_jpeg_modern_with_fallback",
        text=(
            "Recommended because the opaque JPEG source is compatible with modern formats "
            "and JPEG fallback."
        ),
        severity="recommended",
    ),
    "opaque_png_lossless_fallback": MessageTemplate(
        code="opaque_png_lossless_fallback",
        text="Recommended because the opaque PNG source should keep a lossless fallback.",
        severity="recommended",
    ),
    "classification_uncertain": MessageTemplate(
        code="classification_uncertain",
        text="Recommended conservatively because the source type is uncertain.",
        severity="info",
    ),
    "width_near_source_deduplicated": MessageTemplate(
        code="width_near_source_deduplicated",
        text=(
            "A preset width near the source width was removed to avoid generating nearly "
            "duplicate assets."
        ),
        severity="info",
    ),
    "single_width_limited_srcset": MessageTemplate(
        code="single_width_limited_srcset",
        text=(
            "Only one width is recommended because the source is narrower than the smallest preset."
        ),
        severity="info",
    ),
}


def message_for(code: str) -> RecommendationMessage:
    template = MESSAGES[code]
    return template.to_dict()
