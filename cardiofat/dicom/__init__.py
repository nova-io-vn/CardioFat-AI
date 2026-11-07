"""DICOM discovery, metadata, validation, geometry, and loading."""

from .geometry import ImageGeometry, get_image_geometry, voxel_volume_mm3
from .hu_conversion import HUConversionError, apply_rescale
from .loader import DicomLoadError, DicomVolume, load_series
from .metadata import DicomMetadata, FieldStatus, MetadataField, extract_metadata
from .series_discovery import (
    DicomSeries,
    DiscoveryIssue,
    DiscoveryResult,
    discover_series,
)
from .validation import IssueLevel, ValidationIssue, ValidationResult, validate_series

__all__ = [
    "DicomLoadError", "DicomMetadata", "DicomSeries", "DicomVolume",
    "DiscoveryIssue", "DiscoveryResult", "FieldStatus", "HUConversionError",
    "ImageGeometry", "IssueLevel", "MetadataField", "ValidationIssue",
    "ValidationResult", "apply_rescale", "discover_series", "extract_metadata",
    "get_image_geometry", "load_series", "validate_series", "voxel_volume_mm3",
]
