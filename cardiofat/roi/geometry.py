"""Geometry helpers for coordinate-safe ROI crops."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import SimpleITK as sitk

from .models import ROI
from .validation import require_valid_roi


@dataclass(frozen=True)
class ROICrop:
    image: sitk.Image
    start_xyz: tuple[int, int, int]
    stop_xyz_exclusive: tuple[int, int, int]
    source_origin_mm: tuple[float, float, float]


def roi_bounding_box(roi: ROI, image: sitk.Image) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """Return half-open xyz index bounds for nonzero ROI voxels."""
    require_valid_roi(roi, image)
    array = sitk.GetArrayViewFromImage(roi.mask)
    zyx = np.where(array != 0)
    starts_zyx = tuple(int(axis.min()) for axis in zyx)
    stops_zyx = tuple(int(axis.max()) + 1 for axis in zyx)
    return starts_zyx[::-1], stops_zyx[::-1]


def crop_to_roi(image: sitk.Image, roi: ROI) -> ROICrop:
    """Crop to the nonzero ROI extent, preserving the exact physical mapping."""
    start, stop = roi_bounding_box(roi, image)
    start_zyx, stop_zyx = start[::-1], stop[::-1]
    array = sitk.GetArrayFromImage(image)
    cropped = sitk.GetImageFromArray(array[
        start_zyx[0]:stop_zyx[0], start_zyx[1]:stop_zyx[1], start_zyx[2]:stop_zyx[2]
    ])
    cropped.SetSpacing(image.GetSpacing())
    cropped.SetDirection(image.GetDirection())
    cropped.SetOrigin(image.TransformIndexToPhysicalPoint(start))
    return ROICrop(cropped, start, stop, tuple(float(v) for v in image.GetOrigin()))
