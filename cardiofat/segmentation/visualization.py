"""Array-based slice overlay for technical inspection, not a clinical viewer."""

from __future__ import annotations

import numpy as np
import SimpleITK as sitk

from cardiofat.roi.models import ROI
from cardiofat.roi.validation import geometries_match, require_valid_roi


def make_slice_overlay(
    image_hu: sitk.Image,
    segmentation_mask: sitk.Image,
    z_index: int,
    *,
    window_center_hu: float,
    window_width_hu: float,
    roi: ROI | None = None,
) -> np.ndarray:
    """Return an RGB uint8 slice, tinting ROI blue and mask red in-memory."""
    if not geometries_match(image_hu, segmentation_mask):
        raise ValueError("Image and segmentation geometry mismatch")
    if roi is not None:
        require_valid_roi(roi, image_hu)
    if not 0 <= z_index < image_hu.GetSize()[2]:
        raise IndexError("z_index is outside the image")
    if not np.isfinite(window_center_hu) or not np.isfinite(window_width_hu) or window_width_hu <= 0:
        raise ValueError("Window center must be finite and width must be finite and positive")
    low, high = window_center_hu - window_width_hu / 2, window_center_hu + window_width_hu / 2
    gray = np.clip((sitk.GetArrayViewFromImage(image_hu)[z_index] - low) / (high - low), 0, 1)
    rgb = np.repeat(np.rint(gray * 255).astype(np.uint8)[..., None], 3, axis=2)
    if roi is not None:
        region = sitk.GetArrayViewFromImage(roi.mask)[z_index] != 0
        rgb[region] = (rgb[region] * 0.55 + np.array([0, 80, 255]) * 0.45).astype(np.uint8)
    selected = sitk.GetArrayViewFromImage(segmentation_mask)[z_index] != 0
    rgb[selected] = (rgb[selected] * 0.35 + np.array([255, 32, 32]) * 0.65).astype(np.uint8)
    return rgb
