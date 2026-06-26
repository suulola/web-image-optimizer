from typing import Any, Literal

SupportedSourceFormat = Literal["jpeg", "png", "webp"]


class UnsupportedImageFormatError(ValueError):
    """Raised when decoded image content is outside the supported source formats."""


def _load_pyvips() -> Any:
    import pyvips

    return pyvips


def load_image_from_buffer(buffer: bytes, *, access: str = "sequential") -> Any:
    pyvips = _load_pyvips()
    return pyvips.Image.new_from_buffer(buffer, "", access=access)


def get_format(buffer: bytes) -> SupportedSourceFormat:
    """Detect the decoded source format rather than trusting extension or MIME."""

    try:
        image = load_image_from_buffer(buffer)
    except Exception as exc:
        raise UnsupportedImageFormatError("Image content is corrupt or unsupported.") from exc

    try:
        loader = str(image.get("vips-loader")).lower()
    except Exception as exc:
        raise UnsupportedImageFormatError("Unable to identify decoded image format.") from exc

    if "jpeg" in loader:
        return "jpeg"
    if "png" in loader:
        return "png"
    if "webp" in loader:
        return "webp"

    raise UnsupportedImageFormatError(f"Unsupported decoded image format: {loader}")


def get_dimensions(image: Any) -> tuple[int, int]:
    canonical = image.autorot()
    return int(canonical.width), int(canonical.height)


def has_alpha(image: Any) -> bool:
    try:
        return bool(image.hasalpha())
    except Exception:
        return False


def _fully_opaque_value(image: Any) -> float:
    if image.format == "ushort":
        return 65535.0
    if image.format in {"float", "double"}:
        return 1.0
    return 255.0


def has_meaningful_transparency(image: Any) -> bool:
    if not has_alpha(image):
        return False

    alpha = image.extract_band(image.bands - 1)
    return float(alpha.min()) < _fully_opaque_value(alpha)


def is_animated(buffer: bytes) -> bool:
    if _is_animated_webp(buffer) or _is_apng(buffer):
        return True

    try:
        image = load_image_from_buffer(buffer)
        return int(image.get("n-pages")) > 1
    except Exception:
        return False


def _is_animated_webp(buffer: bytes) -> bool:
    # RIFF WEBP VP8X has an animation flag at byte 20.
    return (
        len(buffer) > 21
        and buffer[0:4] == b"RIFF"
        and buffer[8:12] == b"WEBP"
        and buffer[12:16] == b"VP8X"
        and bool(buffer[20] & 0b0000_0010)
    )


def _is_apng(buffer: bytes) -> bool:
    return buffer.startswith(b"\x89PNG\r\n\x1a\n") and b"acTL" in buffer


def get_orientation(image: Any) -> int:
    for field in ("orientation", "exif-ifd0-Orientation"):
        try:
            value = image.get(field)
        except Exception:
            continue

        try:
            orientation = int(value)
        except (TypeError, ValueError):
            orientation = _parse_orientation_string(str(value))

        if 1 <= orientation <= 8:
            return orientation

    return 1


def _parse_orientation_string(value: str) -> int:
    prefix = value.split(" ", 1)[0]
    try:
        return int(prefix)
    except ValueError:
        return 1


def get_color_profile(image: Any) -> str | None:
    fields = set(image.get_fields())
    if "icc-profile-data" in fields:
        return "embedded"
    if "exif-ifd0-ColorSpace" in fields:
        return str(image.get("exif-ifd0-ColorSpace"))
    return None
