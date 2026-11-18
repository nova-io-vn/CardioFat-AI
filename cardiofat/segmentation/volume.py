"""Physical volume calculation for masks on validated regular grids."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import SimpleITK as sitk

from cardiofat.dicom.geometry import voxel_volume_mm3
from cardiofat.roi.validation import geometries_match, has_valid_geometry


@dataclass(frozen=True)
class VolumeMeasurement:
    status: str
    voxel_count: int
    voxel_volume_mm3: float | None
    volume_mm3: float | None
    volume_ml: float | None
    reason: str | None = None


def measure_mask_volume(mask: sitk.Image, reference_image: sitk.Image) -> VolumeMeasurement:
    """Measure mask volume only when its full physical geometry matches reference."""
    count = int(np.count_nonzero(sitk.GetArrayViewFromImage(mask))) if mask.GetDimension() == 3 else 0
    if mask.GetDimension() != 3 or reference_image.GetDimension() != 3:
        return VolumeMeasurement("INVALID_GEOMETRY", count, None, None, None, "Both images must be 3D")
    if not has_valid_geometry(mask) or not has_valid_geometry(reference_image):
        return VolumeMeasurement("INVALID_GEOMETRY", count, None, None, None,
                                 "Image geometry is incomplete or invalid")
    if not geometries_match(mask, reference_image):
        return VolumeMeasurement("INVALID_GEOMETRY", count, None, None, None,
                                 "Mask geometry does not match reference image")
    values = sitk.GetArrayViewFromImage(mask)
    if mask.GetNumberOfComponentsPerPixel() != 1 or not np.isin(values, (0, 1)).all():
        return VolumeMeasurement("INVALID_MASK", count, None, None, None,
                                 "Physical quantification requires a scalar binary mask")
    spacing = tuple(float(value) for value in reference_image.GetSpacing())
    try:
        voxel_volume = voxel_volume_mm3(spacing)
    except ValueError as exc:
        return VolumeMeasurement("INVALID_GEOMETRY", count, None, None, None, str(exc))
    volume_mm3 = count * voxel_volume
    return VolumeMeasurement("VALID", count, voxel_volume, volume_mm3, volume_mm3 / 1000.0)
