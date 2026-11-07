"""Physical geometry helpers for regular, single-frame DICOM series."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import SimpleITK as sitk


@dataclass(frozen=True)
class ImageGeometry:
    size_xyz: tuple[int, int, int]
    spacing_xyz_mm: tuple[float, float, float] | None
    origin_lps_mm: tuple[float, float, float]
    direction_lps: tuple[float, ...]


def slice_normal(orientation: Sequence[float]) -> np.ndarray:
    """Return the unit normal from DICOM row/column direction cosines."""
    values = np.asarray(orientation, dtype=float)
    if values.shape != (6,) or not np.all(np.isfinite(values)):
        raise ValueError("ImageOrientationPatient must contain six finite values")
    row, column = values[:3], values[3:]
    if not np.isclose(np.linalg.norm(row), 1.0, atol=1e-4) or not np.isclose(
        np.linalg.norm(column), 1.0, atol=1e-4
    ) or not np.isclose(np.dot(row, column), 0.0, atol=1e-4):
        raise ValueError("ImageOrientationPatient direction cosines are not orthonormal")
    normal = np.cross(row, column)
    norm = np.linalg.norm(normal)
    if norm < 1e-8:
        raise ValueError("ImageOrientationPatient defines a degenerate plane")
    return normal / norm


def sort_positions(positions: Sequence[Sequence[float]], orientation: Sequence[float]) -> tuple[list[int], np.ndarray]:
    """Sort indexes by physical projection along the orientation normal."""
    normal = slice_normal(orientation)
    points = np.asarray(positions, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or not np.all(np.isfinite(points)):
        raise ValueError("Image positions must be finite 3D coordinates")
    projections = points @ normal
    order = np.argsort(projections, kind="stable")
    return order.tolist(), projections[order]


def get_image_geometry(image: sitk.Image) -> ImageGeometry:
    """Extract size, spacing, origin, and direction from a SimpleITK image."""
    if image.GetDimension() != 3:
        raise ValueError("A 3D image is required")
    return ImageGeometry(
        tuple(int(v) for v in image.GetSize()),
        tuple(float(v) for v in image.GetSpacing()),
        tuple(float(v) for v in image.GetOrigin()),
        tuple(float(v) for v in image.GetDirection()),
    )


def voxel_volume_mm3(spacing_xyz_mm: Sequence[float] | None) -> float:
    """Calculate voxel volume only from complete, finite, positive spacing."""
    if spacing_xyz_mm is None or len(spacing_xyz_mm) != 3:
        raise ValueError("Complete 3D spacing is required for physical volume")
    spacing = np.asarray(spacing_xyz_mm, dtype=float)
    if not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
        raise ValueError("Spacing values must be finite and positive")
    return float(np.prod(spacing))
