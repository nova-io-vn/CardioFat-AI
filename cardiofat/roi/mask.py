"""Binary ROI mask creation, application and measurements."""

from __future__ import annotations

import numpy as np
import SimpleITK as sitk

from .models import ROI, CoordinateSystem, ROISource
from .validation import require_valid_roi


def create_empty_mask(image: sitk.Image) -> sitk.Image:
    """Create a zero-valued uint8 mask on the image's exact grid."""
    if image.GetDimension() != 3:
        raise ValueError("A 3D reference image is required")
    mask = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    mask.CopyInformation(image)
    return mask


def create_roi(
    image: sitk.Image,
    mask: sitk.Image,
    *,
    roi_id: str,
    source: ROISource,
    creation_method: str,
    protocol_id: str | None = None,
    coordinate_system: CoordinateSystem = CoordinateSystem.LPS,
    image_reference: str | None = None,
) -> ROI:
    """Create and validate a record; never coerce or resample the supplied mask."""
    if not roi_id.strip() or not creation_method.strip():
        raise ValueError("ROI ID and creation method are required")
    roi = ROI(roi_id, mask, source, creation_method, protocol_id,
              coordinate_system=coordinate_system, image_reference=image_reference)
    require_valid_roi(roi, image)
    return roi


def apply_roi_mask(image: sitk.Image, roi: ROI, *, outside_value: float = 0) -> sitk.Image:
    """Return a copy with values outside ROI set to a caller-supplied fill value."""
    require_valid_roi(roi, image)
    if not np.isfinite(outside_value):
        raise ValueError("outside_value must be finite")
    values = sitk.GetArrayFromImage(image)
    mask = sitk.GetArrayViewFromImage(roi.mask).astype(bool, copy=False)
    output = np.where(mask, values, outside_value)
    result = sitk.GetImageFromArray(output)
    result.CopyInformation(image)
    return result


def roi_voxel_count(roi: ROI, image: sitk.Image) -> int:
    """Count nonzero ROI voxels after exact grid validation."""
    return require_valid_roi(roi, image)
