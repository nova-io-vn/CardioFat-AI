"""Strict ROI and image-grid validation without implicit resampling."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import SimpleITK as sitk

from .models import ROI


class ROIValidationError(ValueError):
    """Raised when ROI geometry cannot safely be applied to an image."""


@dataclass(frozen=True)
class ROIValidationResult:
    valid: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    voxel_count: int


def geometries_match(left: sitk.Image, right: sitk.Image, *, tolerance: float = 1e-5) -> bool:
    """Return whether two 3D grids have identical dimensions and physical mapping."""
    if left.GetDimension() != 3 or right.GetDimension() != 3:
        return False
    return (
        left.GetSize() == right.GetSize()
        and np.allclose(left.GetSpacing(), right.GetSpacing(), atol=tolerance, rtol=0)
        and np.allclose(left.GetOrigin(), right.GetOrigin(), atol=tolerance, rtol=0)
        and np.allclose(left.GetDirection(), right.GetDirection(), atol=tolerance, rtol=0)
    )


def has_valid_geometry(image: sitk.Image) -> bool:
    """Check that a 3D image has finite, positive spacing and orthonormal direction."""
    if image.GetDimension() != 3 or any(int(size) <= 0 for size in image.GetSize()):
        return False
    spacing = np.asarray(image.GetSpacing(), dtype=float)
    origin = np.asarray(image.GetOrigin(), dtype=float)
    direction = np.asarray(image.GetDirection(), dtype=float)
    if (not np.all(np.isfinite(spacing)) or np.any(spacing <= 0)
            or not np.all(np.isfinite(origin)) or not np.all(np.isfinite(direction))):
        return False
    matrix = direction.reshape(3, 3)
    return bool(np.allclose(matrix.T @ matrix, np.eye(3), atol=1e-4))


def validate_roi(roi: ROI, image: sitk.Image, *, tolerance: float = 1e-5) -> ROIValidationResult:
    """Validate ROI dimensions, binary values, non-emptiness and exact geometry."""
    errors: list[str] = []
    warnings: list[str] = []
    if image.GetDimension() != 3 or roi.mask.GetDimension() != 3:
        errors.append("ROI and image must both be 3D")
        return ROIValidationResult(False, tuple(errors), (), 0)

    if not has_valid_geometry(image):
        errors.append("Reference image has invalid physical geometry")
    if not has_valid_geometry(roi.mask):
        errors.append("ROI mask has invalid physical geometry")

    spacing = np.asarray(roi.mask.GetSpacing(), dtype=float)
    if spacing.shape != (3,) or not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
        errors.append("ROI spacing must be finite and positive")
    direction = np.asarray(roi.mask.GetDirection(), dtype=float).reshape(3, 3)
    if not np.all(np.isfinite(direction)) or not np.allclose(direction.T @ direction, np.eye(3), atol=1e-4):
        errors.append("ROI direction must be a finite orthonormal matrix")

    array = sitk.GetArrayViewFromImage(roi.mask)
    voxel_count = int(np.count_nonzero(array))
    if not np.isin(array, (0, 1)).all():
        errors.append("ROI mask must be binary with values 0 and 1")
    if voxel_count == 0:
        errors.append("ROI mask is empty")
    if roi.mask.GetSize() != image.GetSize():
        errors.append("ROI mask dimensions do not match image dimensions")
    elif not geometries_match(roi.mask, image, tolerance=tolerance):
        errors.append("ROI and image physical geometry mismatch")

    return ROIValidationResult(not errors, tuple(errors), tuple(warnings), voxel_count)


def require_valid_roi(roi: ROI, image: sitk.Image, *, tolerance: float = 1e-5) -> int:
    """Raise on invalid ROI and return its nonzero voxel count otherwise."""
    result = validate_roi(roi, image, tolerance=tolerance)
    if not result.valid:
        raise ROIValidationError("; ".join(result.errors))
    return result.voxel_count
