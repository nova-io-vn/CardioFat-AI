"""DICOM series loader preserving regular physical geometry and HU values."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dataclass_field
from pathlib import Path

import numpy as np
import SimpleITK as sitk

from cardiofat.utils.dicom_io import read_dicom

from .geometry import slice_normal, sort_positions
from .hu_conversion import HUConversionError, apply_rescale
from .metadata import FieldStatus, extract_metadata
from .series_discovery import DicomSeries
from .validation import IssueLevel, ValidationResult, validate_series


class DicomLoadError(ValueError):
    """Raised when a series cannot be represented safely as a 3D volume."""


@dataclass(frozen=True)
class DicomVolume:
    image: sitk.Image
    hu_array_zyx: np.ndarray
    source_files: tuple[Path, ...] = dataclass_field(repr=False)
    study_instance_uid: str
    series_instance_uid: str
    rescale_applied: bool = True


def load_series(
    series: DicomSeries,
    *,
    spacing_tolerance_mm: float = 0.05,
    validation_result: ValidationResult | None = None,
) -> DicomVolume:
    """Load a validated single-frame series, sorting by physical position."""
    if not np.isfinite(spacing_tolerance_mm) or spacing_tolerance_mm <= 0:
        raise ValueError("spacing_tolerance_mm must be finite and positive")
    # A caller-provided report cannot certify files that may have changed since inspection.
    validation = validate_series(series, spacing_tolerance_mm=spacing_tolerance_mm)
    errors = [issue for issue in validation.issues if issue.level is IssueLevel.ERROR]
    if errors:
        codes = ", ".join(sorted({issue.code for issue in errors}))
        raise DicomLoadError(f"Series validation failed: {codes}")
    slices = []
    for path in series.files:
        try:
            ds = read_dicom(path, force=False)
            stored = ds.pixel_array
        except Exception as exc:
            raise DicomLoadError("A series instance could not be decoded") from exc
        meta = extract_metadata(ds)
        if meta.number_of_frames.value is not None and meta.number_of_frames.value > 1:
            raise DicomLoadError("Multi-frame DICOM is unsupported")
        if stored.ndim != 2:
            raise DicomLoadError("Only single-frame 2D pixel planes are supported")
        if meta.rescale_slope.status is not FieldStatus.VALID or meta.rescale_intercept.status is not FieldStatus.VALID:
            raise DicomLoadError("RescaleSlope and RescaleIntercept are required for HU conversion")
        try:
            hu = apply_rescale(stored, meta.rescale_slope.value, meta.rescale_intercept.value)
        except HUConversionError as exc:
            raise DicomLoadError("HU conversion metadata is invalid") from exc
        slices.append((path, ds, hu))

    positions = [tuple(float(v) for v in ds.ImagePositionPatient) for _, ds, _ in slices]
    orientation = tuple(float(v) for v in slices[0][1].ImageOrientationPatient)
    order, projected = sort_positions(positions, orientation)
    sorted_slices = [slices[i] for i in order]
    if len(projected) < 2:
        first = sorted_slices[0][1]
        z_spacing = getattr(first, "SpacingBetweenSlices", None)
        if z_spacing is None:
            raise DicomLoadError("Single-slice series has no verified inter-slice spacing")
        z_spacing = abs(float(z_spacing))
    else:
        differences = np.diff(projected)
        if np.any(differences <= spacing_tolerance_mm):
            raise DicomLoadError("Duplicate physical slice positions detected")
        z_spacing = float(np.median(differences))
        if not np.allclose(differences, z_spacing, atol=spacing_tolerance_mm, rtol=0.01):
            raise DicomLoadError("Irregular slice spacing; uniform 3D reconstruction refused")

    hu_array = np.stack([item[2] for item in sorted_slices]).astype(np.float64, copy=False)
    first_ds = sorted_slices[0][1]
    row_spacing, column_spacing = (float(v) for v in first_ds.PixelSpacing)
    # DICOM's first direction cosine is increasing column/x (the row axis);
    # the second is increasing row/y (the column axis).
    row_direction = np.asarray(orientation[:3], dtype=float)
    column_direction = np.asarray(orientation[3:], dtype=float)
    normal = slice_normal(orientation)
    # DICOM PixelSpacing is row, column; SimpleITK axes are x=column, y=row.
    direction = (row_direction[0], column_direction[0], normal[0],
                 row_direction[1], column_direction[1], normal[1],
                 row_direction[2], column_direction[2], normal[2])
    image = sitk.GetImageFromArray(hu_array)
    image.SetSpacing((column_spacing, row_spacing, z_spacing))
    image.SetOrigin(tuple(float(v) for v in first_ds.ImagePositionPatient))
    image.SetDirection(direction)
    return DicomVolume(
        image=image,
        hu_array_zyx=hu_array,
        source_files=tuple(item[0] for item in sorted_slices),
        study_instance_uid=series.study_instance_uid,
        series_instance_uid=series.series_instance_uid,
    )
