import posixpath
import re
import unicodedata
from typing import Literal

OutputFormat = Literal["avif", "webp", "jpeg", "png"]

MAX_SAFE_BASE_LENGTH = 80


def safe_base_name(original_filename: str, *, max_length: int = MAX_SAFE_BASE_LENGTH) -> str:
    filename = original_filename.replace("\\", "/")
    filename = posixpath.basename(filename)
    filename = filename.rsplit(".", 1)[0] if "." in filename else filename
    filename = unicodedata.normalize("NFKD", filename).encode("ascii", "ignore").decode("ascii")
    filename = filename.lower()
    filename = re.sub(r"[^a-z0-9]+", "-", filename)
    filename = re.sub(r"-{2,}", "-", filename).strip("-")
    filename = filename[:max_length].strip("-")
    return filename or "image"


def extension_for_format(output_format: OutputFormat) -> str:
    return "jpg" if output_format == "jpeg" else output_format


def output_filename(original_filename: str, width: int, output_format: OutputFormat) -> str:
    if width < 1:
        raise ValueError("width must be a positive integer")

    return f"{safe_base_name(original_filename)}-{width}.{extension_for_format(output_format)}"
