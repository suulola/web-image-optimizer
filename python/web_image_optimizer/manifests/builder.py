from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, TypedDict

from web_image_optimizer.conversion.pipeline import OutputFormat

FORMAT_ORDER: dict[OutputFormat, int] = {"avif": 0, "webp": 1, "jpeg": 2, "png": 3}
MIME_TYPES: dict[OutputFormat, str] = {
    "avif": "image/avif",
    "webp": "image/webp",
    "jpeg": "image/jpeg",
    "png": "image/png",
}
TRANSPARENT_FALLBACK_ORDER: tuple[OutputFormat, ...] = ("png", "webp", "avif", "jpeg")
OPAQUE_FALLBACK_ORDER: tuple[OutputFormat, ...] = ("jpeg", "png", "webp", "avif")

TransparencyValue = Literal["none", "alpha", "meaningful", "flattened", "not_applicable"]


class ManifestAsset(TypedDict):
    asset_id: str
    filename: str
    format: OutputFormat
    mime_type: str
    width: int
    height: int
    size_bytes: int
    quality: int | str | None
    transparency: TransparencyValue
    upscaled: bool
    storage_ref: str


@dataclass(frozen=True)
class ManifestSource:
    display_filename: str
    source_format: str
    size_bytes: int
    width: int
    height: int
    transparency: Literal["none", "alpha", "meaningful"]
    classification: str


@dataclass(frozen=True)
class ManifestConfiguration:
    formats: list[OutputFormat]
    widths: list[int]
    quality: dict[str, int | str]
    image_role: str
    sizes: str
    fallback_format: OutputFormat
    asset_path: str = "/images/"
    alt_text: str = ""
    decorative: bool = False
    preload: bool = False
    code_targets: list[str] | None = None


def build_manifest(
    *,
    job_id: str,
    rule_version: str,
    template_version: str,
    configuration_hash: str,
    source: ManifestSource,
    configuration: ManifestConfiguration,
    assets: list[ManifestAsset],
    warnings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    ordered_assets = order_assets(assets)
    default_asset = default_asset_for(ordered_assets, configuration.fallback_format)
    return {
        "manifest_version": 1,
        "job_id": job_id,
        "rule_version": rule_version,
        "template_version": template_version,
        "configuration_hash": configuration_hash,
        "source": {
            "display_filename": source.display_filename,
            "format": source.source_format,
            "size_bytes": source.size_bytes,
            "width": source.width,
            "height": source.height,
            "transparency": source.transparency,
            "classification": source.classification,
        },
        "configuration": {
            "formats": configuration.formats,
            "widths": configuration.widths,
            "quality": configuration.quality,
            "image_role": configuration.image_role,
            "sizes": configuration.sizes,
            "fallback_format": configuration.fallback_format,
            "asset_path": configuration.asset_path,
            "alt_text": configuration.alt_text,
            "decorative": configuration.decorative,
            "preload": configuration.preload,
            "code_targets": configuration.code_targets or [],
        },
        "assets": ordered_assets,
        "default_asset_id": default_asset["asset_id"],
        "warnings": warnings or [],
        "package": None,
        "completed_at": None,
        "expires_at": None,
    }


def select_fallback_format(
    formats: list[OutputFormat],
    *,
    meaningful_transparency: bool,
) -> OutputFormat:
    order = TRANSPARENT_FALLBACK_ORDER if meaningful_transparency else OPAQUE_FALLBACK_ORDER
    for candidate in order:
        if candidate in formats:
            return candidate
    raise ValueError("No generated format can be used as a fallback")


def default_asset_for(
    assets: list[ManifestAsset],
    fallback_format: OutputFormat,
) -> ManifestAsset:
    fallback_assets = [asset for asset in assets if asset["format"] == fallback_format]
    if not fallback_assets:
        raise ValueError(f"No assets generated for fallback format {fallback_format}")
    return max(fallback_assets, key=lambda asset: asset["width"])


def order_assets(assets: list[ManifestAsset]) -> list[ManifestAsset]:
    return sorted(assets, key=lambda asset: (FORMAT_ORDER[asset["format"]], asset["width"]))


def calculate_progress(completed_units: int, total_units: int) -> dict[str, int]:
    if total_units < 1:
        raise ValueError("total_units must be positive")
    if completed_units < 0 or completed_units > total_units:
        raise ValueError("completed_units must be between 0 and total_units")
    return {
        "completed_units": completed_units,
        "total_units": total_units,
        "percent": round(completed_units * 100 / total_units),
    }
