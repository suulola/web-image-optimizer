from __future__ import annotations

from html import escape


def html_attr(value: str) -> str:
    return escape(value, quote=True)


def jsx_attr(value: str) -> str:
    return (
        escape(value, quote=True)
        .replace("{", "&#123;")
        .replace("}", "&#125;")
        .replace("`", "&#96;")
    )
