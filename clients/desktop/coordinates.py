"""Screen-to-voxel coordinate mapping for the Tkinter axial viewer."""

from __future__ import annotations

import math


def displayed_size(width: int, height: int, spacing_x_mm: float, spacing_y_mm: float,
                   zoom: float) -> tuple[int, int]:
    """Compute display dimensions that preserve in-plane physical pixel aspect."""
    if width <= 0 or height <= 0 or not all(map(math.isfinite, (spacing_x_mm, spacing_y_mm, zoom))):
        raise ValueError("Image size, spacing and zoom must be finite and positive")
    if spacing_x_mm <= 0 or spacing_y_mm <= 0 or zoom <= 0:
        raise ValueError("Image size, spacing and zoom must be finite and positive")
    return max(1, round(width * zoom)), max(1, round(height * zoom * spacing_y_mm / spacing_x_mm))


def screen_to_voxel(canvas_x: float, canvas_y: float, *, width: int, height: int,
                    spacing_x_mm: float, spacing_y_mm: float, zoom: float) -> tuple[int, int]:
    """Map scrolled canvas coordinates to clamped image voxel x,y indices."""
    displayed_width, displayed_height = displayed_size(width, height, spacing_x_mm,
                                                        spacing_y_mm, zoom)
    x = math.floor(canvas_x * width / displayed_width)
    y = math.floor(canvas_y * height / displayed_height)
    return max(0, min(width - 1, x)), max(0, min(height - 1, y))
