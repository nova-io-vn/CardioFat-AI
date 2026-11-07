"""Experimental, geometry-checked segmentation foundations."""

from .base import SegmentationResult, SegmentationStatus
from .threshold import ThresholdConfig, segment_by_hu
from .volume import VolumeMeasurement, measure_mask_volume

__all__ = [
    "SegmentationResult",
    "SegmentationStatus",
    "ThresholdConfig",
    "VolumeMeasurement",
    "measure_mask_volume",
    "segment_by_hu",
]
