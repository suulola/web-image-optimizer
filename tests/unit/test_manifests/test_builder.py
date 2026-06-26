import pytest

from web_image_optimizer.manifests.builder import (
    ManifestAsset,
    calculate_progress,
    order_assets,
    select_fallback_format,
)


def _asset(asset_id: str, output_format: str, width: int) -> ManifestAsset:
    return {
        "asset_id": asset_id,
        "filename": f"image-{width}.{output_format}",
        "format": output_format,  # type: ignore[typeddict-item]
        "mime_type": f"image/{output_format}",
        "width": width,
        "height": width // 2,
        "size_bytes": 100,
        "quality": 80,
        "transparency": "not_applicable",
        "upscaled": False,
        "storage_ref": f"jobs/job/outputs/{asset_id}/image-{width}.{output_format}",
    }


def test_fallback_selection_prefers_jpeg_for_opaque_sources() -> None:
    assert select_fallback_format(["avif", "webp", "jpeg"], meaningful_transparency=False) == "jpeg"
    assert select_fallback_format(["avif", "webp"], meaningful_transparency=False) == "webp"


def test_fallback_selection_prefers_png_for_transparent_sources() -> None:
    assert select_fallback_format(["avif", "webp", "png"], meaningful_transparency=True) == "png"
    assert select_fallback_format(["avif", "webp"], meaningful_transparency=True) == "webp"
    assert select_fallback_format(["jpeg"], meaningful_transparency=True) == "jpeg"


def test_asset_ordering_uses_format_order_then_width() -> None:
    assets = [
        _asset("webp-800", "webp", 800),
        _asset("avif-800", "avif", 800),
        _asset("jpeg-400", "jpeg", 400),
        _asset("avif-400", "avif", 400),
        _asset("webp-400", "webp", 400),
    ]

    ordered = order_assets(assets)

    assert [asset["asset_id"] for asset in ordered] == [
        "avif-400",
        "avif-800",
        "webp-400",
        "webp-800",
        "jpeg-400",
    ]


def test_progress_reporting_calculates_completed_total_and_percent() -> None:
    assert calculate_progress(3, 6) == {
        "completed_units": 3,
        "total_units": 6,
        "percent": 50,
    }

    with pytest.raises(ValueError):
        calculate_progress(7, 6)
