import pytest

try:
    import pyvips
except Exception as exc:  # pragma: no cover - host may not have native libvips
    pytest.skip(f"pyvips/libvips unavailable: {exc}", allow_module_level=True)

from web_image_optimizer.conversion.analysis import has_alpha
from web_image_optimizer.conversion.pipeline import ProcessingPipeline


def _rgb(width: int, height: int) -> pyvips.Image:
    return (
        pyvips.Image.black(width, height).new_from_image([64, 128, 192]).copy(interpretation="srgb")
    )


def _rgba(width: int, height: int, alpha: int) -> pyvips.Image:
    return (
        pyvips.Image.black(width, height)
        .new_from_image([255, 0, 0, alpha])
        .copy(interpretation="srgb")
    )


def _decode(buffer: bytes) -> pyvips.Image:
    return pyvips.Image.new_from_buffer(buffer, "", access="sequential")


def _assert_signature(output_format: str, data: bytes) -> None:
    if output_format == "jpeg":
        assert data.startswith(b"\xff\xd8")
    elif output_format == "png":
        assert data.startswith(b"\x89PNG\r\n\x1a\n")
    elif output_format == "webp":
        assert data.startswith(b"RIFF") and data[8:12] == b"WEBP"
    elif output_format == "avif":
        assert b"ftyp" in data[:16] and b"avif" in data[:32]
    else:  # pragma: no cover - test bug guard
        raise AssertionError(f"unknown format {output_format}")


def test_resize_preserves_aspect_ratio() -> None:
    pipeline = ProcessingPipeline()
    source = _rgb(2400, 1600)

    resized = pipeline.resize_to_width(source, 400)

    assert resized.width == 400
    assert resized.height == 267


@pytest.mark.parametrize("output_format", ["avif", "webp", "jpeg", "png"])
def test_encoding_all_formats_produces_valid_decodable_output(output_format: str) -> None:
    pipeline = ProcessingPipeline()
    source = _rgb(2400, 1600).jpegsave_buffer(Q=90)

    encoded = pipeline.process_buffer(
        source,
        target_width=400,
        output_format=output_format,  # type: ignore[arg-type]
        quality=75,
    )

    assert len(encoded.data) > 0
    _assert_signature(output_format, encoded.data)

    decoded = _decode(encoded.data)
    assert decoded.width == 400
    assert decoded.height == 267


def test_orientation_6_jpeg_outputs_swapped_dimensions_and_no_orientation_metadata() -> None:
    pipeline = ProcessingPipeline()
    image = _rgb(40, 20)
    image.set_type(pyvips.GValue.gint_type, "orientation", 6)

    encoded = pipeline.process_buffer(
        image.jpegsave_buffer(Q=90),
        target_width=20,
        output_format="png",
    )

    decoded = _decode(encoded.data)

    assert decoded.width == 20
    assert decoded.height == 40
    assert "orientation" not in decoded.get_fields()
    assert "exif-ifd0-Orientation" not in decoded.get_fields()


def test_transparent_png_preserves_alpha_when_encoded_as_png() -> None:
    pipeline = ProcessingPipeline()
    transparent_png = _rgba(20, 10, 128).pngsave_buffer()

    encoded = pipeline.process_buffer(
        transparent_png,
        target_width=10,
        output_format="png",
    )
    decoded = _decode(encoded.data)

    assert has_alpha(decoded)
    assert decoded.extract_band(decoded.bands - 1).min() < 255


def test_transparent_png_flattens_to_jpeg_background() -> None:
    pipeline = ProcessingPipeline()
    transparent_png = _rgba(10, 10, 0).pngsave_buffer()
    source = pipeline.load_from_buffer(transparent_png)

    encoded = pipeline.encode(source, "jpeg", jpeg_background="#ffffff")
    decoded = _decode(encoded.data)

    assert encoded.transparency_flattened
    assert not has_alpha(decoded)
    assert all(channel >= 245 for channel in decoded.getpoint(0, 0))


def test_metadata_stripping_removes_exif_gps_sentinel() -> None:
    pipeline = ProcessingPipeline()
    sentinel = "GPS_SENTINEL_51_501"
    image = _rgb(24, 16)
    image.set_type(pyvips.GValue.gstr_type, "exif-ifd0-ImageDescription", sentinel)
    image.set_type(pyvips.GValue.gstr_type, "exif-ifd3-GPSLatitudeRef", sentinel)
    image.set_type(pyvips.GValue.gint_type, "orientation", 1)
    source = image.jpegsave_buffer(Q=90)

    assert sentinel.encode() in source

    encoded = pipeline.process_buffer(source, target_width=12, output_format="jpeg", quality=80)
    decoded = _decode(encoded.data)

    assert sentinel.encode() not in encoded.data
    assert not any(field.startswith("exif-") for field in decoded.get_fields())
    assert "orientation" not in decoded.get_fields()
