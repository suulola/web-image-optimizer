from __future__ import annotations

import pytest

from web_image_optimizer.codegen.generator import generate_code
from web_image_optimizer.codegen.packaging import PackagingError, package_manifest, readme_text
from web_image_optimizer.config import Settings


def test_html_picture_snapshot_and_source_ordering() -> None:
    code = generate_code(_manifest())["picture.html"]

    assert code == (
        "<picture>\n"
        '  <source type="image/avif" srcset="/images/hero-photo-400.avif 400w, '
        '/images/hero-photo-800.avif 800w" sizes="(max-width: 800px) 100vw, 800px" />\n'
        '  <source type="image/webp" srcset="/images/hero-photo-400.webp 400w, '
        '/images/hero-photo-800.webp 800w" sizes="(max-width: 800px) 100vw, 800px" />\n'
        '  <img src="/images/hero-photo-800.jpg" srcset="/images/hero-photo-400.jpg 400w, '
        '/images/hero-photo-800.jpg 800w" sizes="(max-width: 800px) 100vw, 800px" '
        'width="800" height="533" alt="" fetchpriority="high" />\n'
        "</picture>"
    )
    assert 'type="image/jpeg"' not in code


def test_html_img_snapshot() -> None:
    code = generate_code(_manifest())["responsive-img.html"]

    assert code == (
        '<img src="/images/hero-photo-800.jpg" srcset="/images/hero-photo-400.jpg 400w, '
        '/images/hero-photo-800.jpg 800w" sizes="(max-width: 800px) 100vw, 800px" '
        'width="800" height="533" alt="" fetchpriority="high" />'
    )


def test_react_next_and_tailwind_snapshots() -> None:
    generated = generate_code(_manifest(), {"alt_text": "Hero image"})

    assert "export function ResponsiveImage()" in generated["responsive-picture.tsx"]
    assert 'srcSet="/images/hero-photo-400.avif 400w' in generated["responsive-picture.tsx"]
    assert 'fetchPriority="high"' in generated["responsive-picture.tsx"]
    assert 'import Image from "next/image";' in generated["next-image.tsx"]
    assert 'fetchPriority="high"' in generated["next-image.tsx"]
    assert "priority" not in generated["next-image.tsx"]
    assert 'class="h-auto max-w-full"' in generated["tailwind-picture.html"]
    assert 'className="h-auto max-w-full"' in generated["tailwind-picture.tsx"]


def test_below_fold_role_has_lazy_loading_and_async_decoding() -> None:
    manifest = _manifest(image_role="below_fold")
    generated = generate_code(manifest)

    assert 'loading="lazy"' in generated["responsive-img.html"]
    assert 'decoding="async"' in generated["responsive-img.html"]
    assert 'fetchpriority="high"' not in generated["responsive-img.html"]


def test_single_width_output_omits_srcset() -> None:
    manifest = _manifest(single_width=True)

    code = generate_code(manifest)["responsive-img.html"]

    assert "srcset=" not in code


def test_alt_text_is_escaped_for_html_and_jsx() -> None:
    generated = generate_code(_manifest(), {"alt_text": "<script>alert('xss')</script>"})

    assert "<script>" not in generated["responsive-img.html"]
    assert "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;" in generated["responsive-img.html"]
    assert "<script>" not in generated["responsive-picture.tsx"]


def test_transparent_source_uses_png_fallback() -> None:
    manifest = _manifest(formats=["avif", "webp", "png"], fallback_format="png")

    code = generate_code(manifest)["picture.html"]

    assert '<img src="/images/hero-photo-800.png"' in code
    assert 'type="image/png"' not in code


def test_next_preload_omits_loading_and_fetch_priority() -> None:
    manifest = _manifest(preload=True)

    code = generate_code(manifest)["next-image.tsx"]

    assert "preload" in code
    assert "fetchPriority" not in code
    assert "loading=" not in code
    assert "priority" not in code


def test_readme_contains_source_settings_and_expiration() -> None:
    readme = readme_text(_manifest())

    assert "Source: Hero Photo.JPG" in readme
    assert "Selected formats: avif, webp, jpeg" in readme
    assert "Selected widths: 400, 800" in readme
    assert "24 hours" in readme
    assert "customize asset paths" in readme


def test_package_size_limit_fails_before_upload() -> None:
    storage = _MemoryStorage()

    with pytest.raises(PackagingError, match="output_limit"):
        package_manifest(
            _manifest(),
            storage=storage,  # type: ignore[arg-type]
            settings=Settings(max_job_artifact_bytes=1),
        )

    assert not storage.uploaded


class _MemoryStorage:
    def __init__(self) -> None:
        self.uploaded: dict[str, bytes] = {}

    def download_object(self, key: str) -> bytes:
        return f"asset:{key}".encode()

    def upload_fileobj(self, key: str, fileobj: object, content_type: str) -> None:
        del content_type
        self.uploaded[key] = fileobj.read()

    def head_object(self, key: str) -> dict[str, int]:
        return {"size": len(self.uploaded[key])}


def _manifest(
    *,
    image_role: str = "hero_lcp",
    formats: list[str] | None = None,
    fallback_format: str = "jpeg",
    single_width: bool = False,
    preload: bool = False,
) -> dict[str, object]:
    active_formats = formats or ["avif", "webp", "jpeg"]
    widths = [800] if single_width else [400, 800]
    assets = []
    for output_format in active_formats:
        extension = "jpg" if output_format == "jpeg" else output_format
        for width in widths:
            assets.append(
                {
                    "asset_id": f"{output_format}-{width}",
                    "filename": f"hero-photo-{width}.{extension}",
                    "format": output_format,
                    "mime_type": f"image/{output_format}",
                    "width": width,
                    "height": 267 if width == 400 else 533,
                    "size_bytes": 100,
                    "quality": 80,
                    "transparency": "not_applicable",
                    "upscaled": False,
                    "storage_ref": f"jobs/job/outputs/{output_format}-{width}/file",
                }
            )
    return {
        "manifest_version": 1,
        "job_id": "job",
        "rule_version": "1",
        "template_version": "1",
        "configuration_hash": "sha256:test",
        "source": {
            "display_filename": "Hero Photo.JPG",
            "format": "jpeg",
            "size_bytes": 1000,
            "width": 800,
            "height": 533,
            "transparency": "none",
            "classification": "likely_photograph",
        },
        "configuration": {
            "formats": active_formats,
            "widths": widths,
            "quality": {"avif": 50, "webp": 75, "jpeg": 80},
            "image_role": image_role,
            "sizes": "(max-width: 800px) 100vw, 800px",
            "fallback_format": fallback_format,
            "preload": preload,
        },
        "assets": assets,
        "default_asset_id": f"{fallback_format}-800",
        "warnings": [],
        "package": None,
        "completed_at": None,
        "expires_at": None,
    }
