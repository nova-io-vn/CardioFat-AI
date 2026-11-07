"""Geometry-aware ROI data structures and operations."""

from .models import ROI, CoordinateSystem, ROIReviewStatus, ROISource
from .protocols import ProtocolStatus, ROIProtocol
from .validation import ROIValidationError, ROIValidationResult, validate_roi

__all__ = [
    "ROI",
    "CoordinateSystem",
    "ProtocolStatus",
    "ROIProtocol",
    "ROIReviewStatus",
    "ROISource",
    "ROIValidationError",
    "ROIValidationResult",
    "validate_roi",
]
