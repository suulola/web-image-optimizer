from collections.abc import Callable
from typing import Any


class EncoderVerificationError(RuntimeError):
    """Raised when a required libvips codec is unavailable."""


def _load_pyvips() -> Any:
    try:
        import pyvips
    except Exception as exc:  # pragma: no cover - environment-specific failure path
        raise EncoderVerificationError(f"Unable to import pyvips/libvips: {exc}") from exc

    return pyvips


def _base_rgb_image(pyvips: Any) -> Any:
    return pyvips.Image.black(16, 10).new_from_image([255, 0, 0]).copy(interpretation="srgb")


def _loader_name(image: Any) -> str:
    try:
        return str(image.get("vips-loader")).lower()
    except Exception:
        return ""


def _decode_smoke(pyvips: Any, encoded: bytes, expected_loader_fragment: str) -> None:
    decoded = pyvips.Image.new_from_buffer(encoded, "", access="sequential")
    loader = _loader_name(decoded)
    if expected_loader_fragment not in loader:
        raise EncoderVerificationError(
            f"Expected decoded loader containing {expected_loader_fragment!r}, got {loader!r}."
        )
    if decoded.width != 16 or decoded.height != 10:
        raise EncoderVerificationError(
            f"Expected smoke image dimensions 16x10, got {decoded.width}x{decoded.height}."
        )


def verify_encoders() -> None:
    """Verify required libvips decode/encode support.

    This performs a real in-memory smoke conversion for each required output.
    It is intentionally explicit and side-effect free at import time so generic
    tooling can still import the package before native codecs are available.
    """

    pyvips = _load_pyvips()
    image = _base_rgb_image(pyvips)
    failures: list[str] = []

    checks: list[tuple[str, Callable[[], None]]] = [
        (
            "JPEG decode/encode",
            lambda: _decode_smoke(
                pyvips,
                image.jpegsave_buffer(Q=80, strip=True),
                "jpeg",
            ),
        ),
        (
            "PNG decode/encode",
            lambda: _decode_smoke(
                pyvips,
                image.pngsave_buffer(compression=9, strip=True),
                "png",
            ),
        ),
        (
            "WebP decode/encode",
            lambda: _decode_smoke(
                pyvips,
                image.webpsave_buffer(Q=75, strip=True),
                "webp",
            ),
        ),
        (
            "AVIF encode",
            lambda: _decode_smoke(
                pyvips,
                image.heifsave_buffer(
                    Q=50,
                    compression=pyvips.enums.ForeignHeifCompression.AV1,
                    strip=True,
                ),
                "heif",
            ),
        ),
    ]

    for label, check in checks:
        try:
            check()
        except Exception as exc:
            failures.append(f"{label}: {exc}")

    if failures:
        raise EncoderVerificationError(
            "Required image codec support is unavailable: " + "; ".join(failures)
        )


if __name__ == "__main__":
    verify_encoders()
    print("required image encoders verified")
