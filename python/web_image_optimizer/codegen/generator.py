from __future__ import annotations

from typing import Any, Literal, TypedDict

from web_image_optimizer.codegen.escaping import html_attr, jsx_attr
from web_image_optimizer.codegen.sizes import suggested_sizes
from web_image_optimizer.conversion.pipeline import OutputFormat
from web_image_optimizer.manifests.builder import FORMAT_ORDER, MIME_TYPES

CodeTarget = Literal[
    "picture_html",
    "responsive_img_html",
    "preload_html",
    "react",
    "next_image",
    "tailwind_html",
    "tailwind_react",
]

DEFAULT_TARGETS: tuple[CodeTarget, ...] = (
    "picture_html",
    "responsive_img_html",
    "preload_html",
    "react",
    "next_image",
    "tailwind_html",
    "tailwind_react",
)


class CodegenOptions(TypedDict, total=False):
    asset_path_prefix: str
    alt_text: str
    decorative: bool
    sizes: str
    targets: list[CodeTarget]


def generate_code(
    manifest: dict[str, Any],
    options: CodegenOptions | None = None,
) -> dict[str, str]:
    """Generate implementation code snippets from a completed manifest.

    Pure function — reads no files or network. Returns a dict mapping
    filenames (e.g. ``picture.html``, ``next-image.tsx``) to code strings.
    Used by the worker (ZIP packaging), the API (code preview), and tests.
    """
    opts = options or {}
    assets = _assets(manifest)
    fallback_format = manifest["configuration"]["fallback_format"]
    fallback_assets = _assets_for_format(assets, fallback_format)
    default_asset = max(fallback_assets, key=lambda asset: int(asset["width"]))
    largest_width = max(int(asset["width"]) for asset in assets)
    image_role = str(manifest["configuration"].get("image_role", "general_content"))
    sizes = (
        opts.get("sizes")
        or manifest["configuration"].get("sizes")
        or suggested_sizes(image_role, largest_width)
    )
    prefix = opts.get("asset_path_prefix", "/images/")
    alt_text = "" if opts.get("decorative", False) else opts.get("alt_text", "")
    targets = opts.get("targets", list(DEFAULT_TARGETS))

    snippets: dict[str, str] = {}
    if "picture_html" in targets and _has_multiple_formats(assets):
        snippets["picture.html"] = html_picture(
            manifest,
            prefix=prefix,
            sizes=sizes,
            alt_text=alt_text,
            tailwind=False,
        )
    if "responsive_img_html" in targets:
        snippets["responsive-img.html"] = html_img(
            fallback_assets,
            default_asset=default_asset,
            prefix=prefix,
            sizes=sizes,
            alt_text=alt_text,
            image_role=image_role,
            class_name=None,
        )
    if "preload_html" in targets and image_role == "hero_lcp":
        snippets["preload.html"] = preload_html(default_asset, prefix=prefix)
    if "react" in targets:
        snippets["responsive-picture.tsx"] = react_component(
            manifest,
            prefix=prefix,
            sizes=sizes,
            alt_text=alt_text,
            tailwind=False,
        )
    if "next_image" in targets:
        snippets["next-image.tsx"] = next_image_component(
            default_asset,
            prefix=prefix,
            sizes=sizes,
            alt_text=alt_text,
            image_role=image_role,
            preload=bool(manifest["configuration"].get("preload", False)),
        )
    if "tailwind_html" in targets:
        snippets["tailwind-picture.html"] = (
            html_picture(manifest, prefix=prefix, sizes=sizes, alt_text=alt_text, tailwind=True)
            if _has_multiple_formats(assets)
            else html_img(
                fallback_assets,
                default_asset=default_asset,
                prefix=prefix,
                sizes=sizes,
                alt_text=alt_text,
                image_role=image_role,
                class_name="h-auto max-w-full",
            )
        )
    if "tailwind_react" in targets:
        snippets["tailwind-picture.tsx"] = react_component(
            manifest,
            prefix=prefix,
            sizes=sizes,
            alt_text=alt_text,
            tailwind=True,
        )
    return snippets


def html_picture(
    manifest: dict[str, Any],
    *,
    prefix: str,
    sizes: str,
    alt_text: str,
    tailwind: bool,
) -> str:
    assets = _assets(manifest)
    fallback_format = manifest["configuration"]["fallback_format"]
    fallback_assets = _assets_for_format(assets, fallback_format)
    default_asset = max(fallback_assets, key=lambda asset: int(asset["width"]))
    image_role = str(manifest["configuration"].get("image_role", "general_content"))
    lines = ["<picture>"]
    for output_format in _source_formats(assets, fallback_format):
        format_assets = _assets_for_format(assets, output_format)
        source_type = html_attr(MIME_TYPES[output_format])
        source_srcset = html_attr(_srcset(format_assets, prefix))
        source_sizes = html_attr(sizes)
        lines.append(
            f'  <source type="{source_type}" srcset="{source_srcset}" sizes="{source_sizes}" />'
        )
    img = html_img(
        fallback_assets,
        default_asset=default_asset,
        prefix=prefix,
        sizes=sizes,
        alt_text=alt_text,
        image_role=image_role,
        class_name="h-auto max-w-full" if tailwind else None,
    )
    lines.append("  " + img)
    lines.append("</picture>")
    return "\n".join(lines)


def html_img(
    assets: list[dict[str, Any]],
    *,
    default_asset: dict[str, Any],
    prefix: str,
    sizes: str,
    alt_text: str,
    image_role: str,
    class_name: str | None,
) -> str:
    attrs = [
        f'src="{html_attr(_asset_url(prefix, str(default_asset["filename"])))}"',
    ]
    if len(assets) > 1:
        attrs.append(f'srcset="{html_attr(_srcset(assets, prefix))}"')
        attrs.append(f'sizes="{html_attr(sizes)}"')
    attrs.extend(
        [
            f'width="{int(default_asset["width"])}"',
            f'height="{int(default_asset["height"])}"',
            f'alt="{html_attr(alt_text)}"',
        ]
    )
    if class_name:
        attrs.append(f'class="{html_attr(class_name)}"')
    attrs.extend(_html_role_attrs(image_role))
    return "<img " + " ".join(attrs) + " />"


def preload_html(asset: dict[str, Any], *, prefix: str) -> str:
    return (
        '<link rel="preload" as="image" href="{href}" type="{type}" fetchpriority="high" />'
    ).format(
        href=html_attr(_asset_url(prefix, str(asset["filename"]))),
        type=html_attr(str(asset["mime_type"])),
    )


def react_component(
    manifest: dict[str, Any],
    *,
    prefix: str,
    sizes: str,
    alt_text: str,
    tailwind: bool,
) -> str:
    assets = _assets(manifest)
    fallback_format = manifest["configuration"]["fallback_format"]
    fallback_assets = _assets_for_format(assets, fallback_format)
    default_asset = max(fallback_assets, key=lambda asset: int(asset["width"]))
    image_role = str(manifest["configuration"].get("image_role", "general_content"))
    if not _has_multiple_formats(assets):
        return "\n".join(
            [
                "export function ResponsiveImage() {",
                "  return (",
                "    "
                + jsx_img(
                    fallback_assets,
                    default_asset=default_asset,
                    prefix=prefix,
                    sizes=sizes,
                    alt_text=alt_text,
                    image_role=image_role,
                    class_name="h-auto max-w-full" if tailwind else None,
                ),
                "  );",
                "}",
            ]
        )

    lines = ["export function ResponsiveImage() {", "  return (", "    <picture>"]
    for output_format in _source_formats(assets, fallback_format):
        format_assets = _assets_for_format(assets, output_format)
        source_type = jsx_attr(MIME_TYPES[output_format])
        source_srcset = jsx_attr(_srcset(format_assets, prefix))
        source_sizes = jsx_attr(sizes)
        lines.append(
            f'      <source type="{source_type}" srcSet="{source_srcset}" sizes="{source_sizes}" />'
        )
    lines.append(
        "      "
        + jsx_img(
            fallback_assets,
            default_asset=default_asset,
            prefix=prefix,
            sizes=sizes,
            alt_text=alt_text,
            image_role=image_role,
            class_name="h-auto max-w-full" if tailwind else None,
        )
    )
    lines.extend(["    </picture>", "  );", "}"])
    return "\n".join(lines)


def jsx_img(
    assets: list[dict[str, Any]],
    *,
    default_asset: dict[str, Any],
    prefix: str,
    sizes: str,
    alt_text: str,
    image_role: str,
    class_name: str | None,
) -> str:
    attrs = [
        f'src="{jsx_attr(_asset_url(prefix, str(default_asset["filename"])))}"',
    ]
    if len(assets) > 1:
        attrs.append(f'srcSet="{jsx_attr(_srcset(assets, prefix))}"')
        attrs.append(f'sizes="{jsx_attr(sizes)}"')
    attrs.extend(
        [
            f"width={{{int(default_asset['width'])}}}",
            f"height={{{int(default_asset['height'])}}}",
            f'alt="{jsx_attr(alt_text)}"',
        ]
    )
    if class_name:
        attrs.append(f'className="{jsx_attr(class_name)}"')
    attrs.extend(_jsx_role_attrs(image_role))
    return "<img " + " ".join(attrs) + " />"


def next_image_component(
    asset: dict[str, Any],
    *,
    prefix: str,
    sizes: str,
    alt_text: str,
    image_role: str,
    preload: bool,
) -> str:
    attrs = [
        f'src="{jsx_attr(_asset_url(prefix, str(asset["filename"])))}"',
        f'alt="{jsx_attr(alt_text)}"',
        f"width={{{int(asset['width'])}}}",
        f"height={{{int(asset['height'])}}}",
        f'sizes="{jsx_attr(sizes)}"',
    ]
    if preload:
        attrs.append("preload")
    elif image_role == "hero_lcp":
        attrs.append('fetchPriority="high"')
    elif image_role == "below_fold":
        attrs.append('loading="lazy"')
    return "\n".join(
        [
            'import Image from "next/image";',
            "",
            "export function OptimizedImage() {",
            "  return (",
            "    <Image",
            *[f"      {attr}" for attr in attrs],
            "    />",
            "  );",
            "}",
        ]
    )


def _assets(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return list(manifest["assets"])


def _assets_for_format(
    assets: list[dict[str, Any]],
    output_format: OutputFormat,
) -> list[dict[str, Any]]:
    return sorted(
        [asset for asset in assets if asset["format"] == output_format],
        key=lambda asset: int(asset["width"]),
    )


def _source_formats(
    assets: list[dict[str, Any]],
    fallback_format: OutputFormat,
) -> list[OutputFormat]:
    formats = sorted(
        {asset["format"] for asset in assets if asset["format"] != fallback_format},
        key=lambda output_format: FORMAT_ORDER[output_format],
    )
    return list(formats)


def _has_multiple_formats(assets: list[dict[str, Any]]) -> bool:
    return len({asset["format"] for asset in assets}) > 1


def _srcset(assets: list[dict[str, Any]], prefix: str) -> str:
    return ", ".join(
        f"{_asset_url(prefix, str(asset['filename']))} {int(asset['width'])}w" for asset in assets
    )


def _asset_url(prefix: str, filename: str) -> str:
    clean_prefix = prefix.replace("\\", "/").rstrip("/")
    clean_filename = filename.replace("\\", "/").split("/")[-1]
    if not clean_prefix:
        return clean_filename
    return f"{clean_prefix}/{clean_filename}"


def _html_role_attrs(image_role: str) -> list[str]:
    if image_role == "hero_lcp":
        return ['fetchpriority="high"']
    if image_role == "below_fold":
        return ['loading="lazy"', 'decoding="async"']
    if image_role == "logo_icon":
        return ['decoding="async"']
    return []


def _jsx_role_attrs(image_role: str) -> list[str]:
    if image_role == "hero_lcp":
        return ['fetchPriority="high"']
    if image_role == "below_fold":
        return ['loading="lazy"', 'decoding="async"']
    if image_role == "logo_icon":
        return ['decoding="async"']
    return []
