from __future__ import annotations


def suggested_sizes(image_role: str, largest_width: int) -> str:
    if largest_width < 1:
        raise ValueError("largest_width must be positive")
    if image_role == "logo_icon":
        return f"{largest_width}px"
    return f"(max-width: {largest_width}px) 100vw, {largest_width}px"
