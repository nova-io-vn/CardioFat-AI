"""Configurable experimental HU threshold baseline."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np
import SimpleITK as sitk

from cardiofat.roi.models import ROI
from cardiofat.roi.validation import require_valid_roi

from .base import SegmentationResult, SegmentationStatus
from .postprocessing import PostprocessingOperation, postprocess_mask
from .volume import measure_mask_volume


@dataclass(frozen=True)
class ThresholdConfig:
    lower_hu: float
    upper_hu: float
    postprocessing: PostprocessingOperation = "none"
    iterations: int = 1

    def __post_init__(self) -> None:
        if not math.isfinite(self.lower_hu) or not math.isfinite(self.upper_hu):
            raise ValueError("HU thresholds must be finite")
        if self.lower_hu > self.upper_hu:
            raise ValueError("lower_hu must not exceed upper_hu")
        if (self.postprocessing != "none" and
                (isinstance(self.iterations, bool) or not isinstance(self.iterations, int)
                 or self.iterations < 1)):
            raise ValueError("postprocessing iterations must be positive")


def segment_by_hu(
    image_hu: sitk.Image,
    roi: ROI,
    *,
    config: ThresholdConfig | None = None,
    input_is_hu: bool,
    segmentation_id: str,
    input_volume_reference: str,
) -> SegmentationResult:
    """Create a candidate threshold mask; no clinical EAT range is assumed."""
    if config is None:
        raise ValueError("Explicit threshold configuration is required")
    if input_is_hu is not True:
        raise ValueError("Explicit confirmation that input values are HU is required")
    if image_hu.GetDimension() != 3:
        raise ValueError("A 3D HU image is required")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", segmentation_id):
        raise ValueError("Segmentation ID must be a non-identifying token")
    require_valid_roi(roi, image_hu)
    values = sitk.GetArrayViewFromImage(image_hu)
    roi_values = sitk.GetArrayViewFromImage(roi.mask) != 0
    candidate = roi_values & (values >= config.lower_hu) & (values <= config.upper_hu)
    mask = sitk.GetImageFromArray(candidate.astype(np.uint8))
    mask.CopyInformation(image_hu)
    mask = postprocess_mask(mask, operation=config.postprocessing, iterations=config.iterations)
    measurement = measure_mask_volume(mask, image_hu)
    return SegmentationResult(
        segmentation_id=segmentation_id,
        input_volume_reference=input_volume_reference,
        roi_reference=roi.roi_id,
        protocol_reference=roi.protocol_id,
        algorithm_name="HU threshold within ROI",
        algorithm_version="0.1.0",
        configuration={
            "lower_hu": config.lower_hu,
            "upper_hu": config.upper_hu,
            "postprocessing": config.postprocessing,
            "iterations": config.iterations,
            "input_is_hu": True,
            "rescale_applied_by_segmentation": False,
        },
        mask=mask,
        voxel_count=measurement.voxel_count,
        volume_mm3=measurement.volume_mm3,
        volume_ml=measurement.volume_ml,
        geometry_valid=measurement.status == "VALID",
        review_status=SegmentationStatus.EXPERIMENTAL,
        warnings=("Experimental technical candidate; EAT protocol and ROI are unverified.",),
    )
