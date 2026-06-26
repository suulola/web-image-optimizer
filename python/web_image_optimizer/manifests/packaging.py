from __future__ import annotations

from typing import Any


class PackagingNotImplementedError(NotImplementedError):
    """Raised until Prompt 07 implements ZIP packaging."""


def package_from_manifest(_manifest: dict[str, Any]) -> None:
    raise PackagingNotImplementedError("packaging_not_implemented")
