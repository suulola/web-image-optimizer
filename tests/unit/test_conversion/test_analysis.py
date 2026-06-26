import pytest

try:
    import pyvips
except Exception as exc:  # pragma: no cover - host may not have native libvips
    pytest.skip(f"pyvips/libvips unavailable: {exc}", allow_module_level=True)

from web_image_optimizer.conversion.analysis import (
    get_dimensions,
    get_format,
    get_orientation,
    has_alpha,
    has_meaningful_transparency,
)


def _rgb(width: int = 40, height: int = 20) -> pyvips.Image:
    return (
        pyvips.Image.black(width, height).new_from_image([200, 20, 10]).copy(interpretation="srgb")
    )


def _rgba(alpha: int, width: int = 20, height: int = 10) -> pyvips.Image:
    return (
        pyvips.Image.black(width, height)
        .new_from_image([20, 120, 200, alpha])
        .copy(interpretation="srgb")
    )


@pytest.mark.parametrize(
    ("orientation", "expected_dimensions"),
    [
        (1, (40, 20)),
        (3, (40, 20)),
        (6, (20, 40)),
        (8, (20, 40)),
    ],
)
def test_orientation_canonical_dimensions(
    orientation: int, expected_dimensions: tuple[int, int]
) -> None:
    image = _rgb()
    image.set_type(pyvips.GValue.gint_type, "orientation", orientation)
    buffer = image.jpegsave_buffer(Q=90)

    loaded = pyvips.Image.new_from_buffer(buffer, "")

    assert get_orientation(loaded) == orientation
    assert get_dimensions(loaded) == expected_dimensions


def test_get_format_detects_decoded_content() -> None:
    image = _rgb()

    assert get_format(image.jpegsave_buffer(Q=90)) == "jpeg"
    assert get_format(image.pngsave_buffer()) == "png"
    assert get_format(image.webpsave_buffer(Q=80)) == "webp"


def test_transparency_detection_distinguishes_alpha_states() -> None:
    jpeg = _rgb()
    opaque_png_with_alpha = _rgba(255)
    transparent_png = _rgba(128)

    assert not has_alpha(jpeg)
    assert not has_meaningful_transparency(jpeg)

    assert has_alpha(opaque_png_with_alpha)
    assert not has_meaningful_transparency(opaque_png_with_alpha)

    assert has_alpha(transparent_png)
    assert has_meaningful_transparency(transparent_png)
