"""Common segmentation result records."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

import SimpleITK as sitk


class SegmentationStatus(StrEnum):
    EXPERIMENTAL = "EXPERIMENTAL"
    PENDING_REVIEW = "PENDING_REVIEW"
    REVIEWED = "REVIEWED"
    CONFIRMED = "CONFIRMED"


@dataclass(frozen=True)
class SegmentationResult:
    segmentation_id: str
    input_volume_reference: str
    roi_reference: str
    protocol_reference: str | None
    algorithm_name: str
    algorithm_version: str
    configuration: dict[str, object]
    mask: sitk.Image = field(repr=False, compare=False)
    voxel_count: int
    volume_mm3: float | None
    volume_ml: float | None
    geometry_valid: bool
    review_status: SegmentationStatus = SegmentationStatus.PENDING_REVIEW
    warnings: tuple[str, ...] = ()
