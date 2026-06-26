from __future__ import annotations

import posixpath
from dataclasses import dataclass
from tempfile import SpooledTemporaryFile
from typing import Any, BinaryIO, cast
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from web_image_optimizer.codegen.generator import CodegenOptions, CodeTarget, generate_code
from web_image_optimizer.config import Settings, get_settings
from web_image_optimizer.conversion.naming import safe_base_name
from web_image_optimizer.storage.s3 import S3StorageClient, package_key


class PackagingError(RuntimeError):
    """Raised when ZIP packaging cannot safely complete."""


@dataclass(frozen=True)
class PackageResult:
    filename: str
    storage_ref: str
    size_bytes: int
    entries: list[str]


def package_manifest(
    manifest: dict[str, Any],
    *,
    storage: S3StorageClient,
    settings: Settings | None = None,
) -> PackageResult:
    """Download assets from S3, generate code examples and README, create a ZIP, upload to S3."""
    active_settings = settings or get_settings()
    code = generate_code(manifest, _code_options_from_manifest(manifest))
    safe_source_base = safe_base_name(str(manifest["source"]["display_filename"]))
    package_filename = f"{safe_source_base}-image-pack.zip"
    package_object_key = package_key(str(manifest["job_id"]), package_filename.removesuffix(".zip"))

    entries: list[str] = []
    with SpooledTemporaryFile(max_size=16 * 1024 * 1024, mode="w+b") as spool:
        with ZipFile(spool, mode="w", compression=ZIP_DEFLATED) as archive:
            for asset in manifest["assets"]:
                entry = _safe_entry("image-package/images", str(asset["filename"]))
                _write_unique_entry(
                    archive,
                    entries,
                    entry,
                    storage.download_object(str(asset["storage_ref"])),
                    compress_type=ZIP_STORED,
                )
            for filename, body in code.items():
                entry = _safe_entry("image-package/examples", filename)
                _write_unique_entry(archive, entries, entry, body.encode())
            _write_unique_entry(
                archive,
                entries,
                "image-package/README.txt",
                readme_text(manifest).encode(),
            )
        size_bytes = int(spool.tell())
        if size_bytes > active_settings.max_job_artifact_bytes:
            raise PackagingError("output_limit")
        spool.seek(0)
        storage.upload_fileobj(package_object_key, cast(BinaryIO, spool), "application/zip")

    head = storage.head_object(package_object_key)
    if head["size"] != size_bytes:
        raise PackagingError("Package object size did not verify")
    return PackageResult(
        filename=package_filename,
        storage_ref=package_object_key,
        size_bytes=size_bytes,
        entries=entries,
    )


def readme_text(manifest: dict[str, Any]) -> str:
    source = manifest["source"]
    configuration = manifest["configuration"]
    quality = ", ".join(
        f"{key}: {value}" for key, value in sorted(configuration.get("quality", {}).items())
    )
    return "\n".join(
        [
            "Web Image Optimizer package",
            "",
            f"Source: {source['display_filename']}",
            f"Source format: {source['format']}",
            f"Source dimensions: {source['width']}x{source['height']}",
            f"Selected formats: {', '.join(configuration['formats'])}",
            f"Selected widths: {', '.join(str(width) for width in configuration['widths'])}",
            f"Quality settings: {quality or 'lossless/default'}",
            f"Image role: {configuration['image_role']}",
            f"Suggested sizes: {configuration['sizes']}",
            "",
            (
                "Expiration: download links and temporary artifacts expire after the configured "
                "retention window, 24 hours by default."
            ),
            (
                "Before publishing: customize asset paths, the sizes expression, and alt text "
                "for your project."
            ),
            "The original uploaded source image is intentionally not included in this package.",
            "",
        ]
    )


def _code_options_from_manifest(manifest: dict[str, Any]) -> CodegenOptions:
    configuration = manifest.get("configuration", {})
    options: CodegenOptions = {
        "asset_path_prefix": str(configuration.get("asset_path", "/images/")),
        "alt_text": str(configuration.get("alt_text", "")),
        "decorative": bool(configuration.get("decorative", False)),
        "sizes": str(configuration.get("sizes", "")),
    }
    targets = _code_targets(configuration.get("code_targets", []))
    if targets:
        options["targets"] = targets
    return options


def _code_targets(public_targets: Any) -> list[CodeTarget]:
    if not isinstance(public_targets, list):
        return []
    mapped: list[CodeTarget] = []
    for target in public_targets:
        if target == "html":
            mapped.extend(["picture_html", "responsive_img_html", "preload_html"])
        elif target == "react":
            mapped.append("react")
        elif target == "nextjs":
            mapped.append("next_image")
        elif target == "tailwind":
            mapped.extend(["tailwind_html", "tailwind_react"])
    return list(dict.fromkeys(mapped))


def _write_unique_entry(
    archive: ZipFile,
    entries: list[str],
    entry: str,
    data: bytes,
    *,
    compress_type: int = ZIP_DEFLATED,
) -> None:
    _validate_entry(entry)
    if entry in entries:
        raise PackagingError(f"Duplicate ZIP entry: {entry}")
    archive.writestr(entry, data, compress_type=compress_type)
    entries.append(entry)


def _safe_entry(prefix: str, filename: str) -> str:
    safe_filename = filename.replace("\\", "/").split("/")[-1]
    return posixpath.join(prefix, safe_filename)


def _validate_entry(entry: str) -> None:
    if entry.startswith("/") or "\\" in entry:
        raise PackagingError(f"Unsafe ZIP entry: {entry}")
    parts = entry.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise PackagingError(f"Unsafe ZIP entry: {entry}")
