from dataclasses import dataclass
from typing import Any, Literal

from web_image_optimizer.conversion.analysis import has_alpha

OutputFormat = Literal["avif", "webp", "jpeg", "png"]
BackgroundColor = str | tuple[int, int, int] | list[int]


@dataclass(frozen=True)
class EncodedImage:
    data: bytes
    format: OutputFormat
    width: int
    height: int
    transparency_flattened: bool = False


class ProcessingPipeline:
    """Core pyvips processing pipeline — load, orient, resize, encode, strip metadata."""

    def __init__(self) -> None:
        self._pyvips = _load_pyvips()

    def load_from_buffer(self, buffer: bytes) -> Any:
        return self._pyvips.Image.new_from_buffer(buffer, "", access="sequential").autorot()

    def load_from_file(self, path: str, *, access: str = "sequential") -> Any:
        return self._pyvips.Image.new_from_file(path, access=access).autorot()

    def resize_to_width(self, image: Any, target_width: int) -> Any:
        if target_width < 1:
            raise ValueError("target_width must be a positive integer")

        target_height = max(1, round(image.height * target_width / image.width))
        horizontal_scale = target_width / image.width
        vertical_scale = target_height / image.height
        return image.resize(
            horizontal_scale,
            vscale=vertical_scale,
            kernel=self._pyvips.enums.Kernel.LANCZOS3,
        )

    def encode(
        self,
        image: Any,
        output_format: OutputFormat,
        *,
        quality: int | None = None,
        jpeg_background: BackgroundColor = "#ffffff",
    ) -> EncodedImage:
        normalized = _to_srgb(image)
        transparency_flattened = False

        if output_format == "jpeg":
            if has_alpha(normalized):
                normalized = normalized.flatten(background=parse_background_color(jpeg_background))
                transparency_flattened = True
            data = normalized.jpegsave_buffer(Q=_quality(quality, default=80), strip=True)
        elif output_format == "png":
            data = normalized.pngsave_buffer(compression=9, strip=True)
        elif output_format == "webp":
            data = normalized.webpsave_buffer(Q=_quality(quality, default=75), strip=True)
        elif output_format == "avif":
            data = normalized.heifsave_buffer(
                Q=_quality(quality, default=50),
                compression=self._pyvips.enums.ForeignHeifCompression.AV1,
                strip=True,
            )
        else:
            raise ValueError(f"Unsupported output format: {output_format}")

        return EncodedImage(
            data=bytes(data),
            format=output_format,
            width=int(normalized.width),
            height=int(normalized.height),
            transparency_flattened=transparency_flattened,
        )

    def process_buffer(
        self,
        buffer: bytes,
        *,
        target_width: int,
        output_format: OutputFormat,
        quality: int | None = None,
        jpeg_background: BackgroundColor = "#ffffff",
    ) -> EncodedImage:
        source = self.load_from_buffer(buffer)
        resized = self.resize_to_width(source, target_width)
        return self.encode(
            resized,
            output_format,
            quality=quality,
            jpeg_background=jpeg_background,
        )


def _load_pyvips() -> Any:
    import pyvips

    return pyvips


def _to_srgb(image: Any) -> Any:
    try:
        return image.colourspace("srgb")
    except Exception:
        return image


def _quality(value: int | None, *, default: int) -> int:
    if value is None:
        return default
    if not 1 <= value <= 100:
        raise ValueError("quality must be between 1 and 100")
    return value


def parse_background_color(color: BackgroundColor) -> list[int]:
    if isinstance(color, str):
        if not re_full_hex_color(color):
            raise ValueError("JPEG background color must be a #rrggbb hex color")
        return [int(color[index : index + 2], 16) for index in (1, 3, 5)]

    values = list(color)
    if len(values) != 3 or any(value < 0 or value > 255 for value in values):
        raise ValueError("JPEG background color must contain three RGB values from 0 to 255")

    return values


def re_full_hex_color(color: str) -> bool:
    if len(color) != 7 or not color.startswith("#"):
        return False
    return all(character in "0123456789abcdefABCDEF" for character in color[1:])
