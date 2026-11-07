"""Structured validation for DICOM series before 3D reconstruction."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import numpy as np
from pydicom.errors import InvalidDicomError

from cardiofat.utils.dicom_io import read_dicom

from .geometry import slice_normal, sort_positions
from .metadata import FieldStatus, extract_metadata
from .series_discovery import DicomSeries


class IssueLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    level: IssueLevel
    message: str


@dataclass(frozen=True)
class ValidationResult:
    issues: tuple[ValidationIssue, ...]

    @property
    def is_valid(self) -> bool:
        return not any(issue.level is IssueLevel.ERROR for issue in self.issues)


def _read_header(path: Path):
    return read_dicom(path, stop_before_pixels=True, force=False)


def validate_series(series: DicomSeries, *, spacing_tolerance_mm: float = 0.05) -> ValidationResult:
    """Validate consistency and geometry without emitting paths or patient tags."""
    if not np.isfinite(spacing_tolerance_mm) or spacing_tolerance_mm <= 0:
        raise ValueError("spacing_tolerance_mm must be finite and positive")
    issues: list[ValidationIssue] = []
    headers = []
    for path in series.files:
        try:
            headers.append(_read_header(path))
        except (InvalidDicomError, OSError, EOFError, ValueError):
            issues.append(ValidationIssue("UNREADABLE_INSTANCE", IssueLevel.ERROR,
                                          "A DICOM instance could not be read."))
    if not headers:
        return ValidationResult(tuple(issues + [ValidationIssue(
            "EMPTY_SERIES", IssueLevel.ERROR, "The selected series has no readable instances.")]))

    expected = (series.study_instance_uid, series.series_instance_uid)
    dimensions, orientations, positions, spacings = set(), [], [], []
    photometrics, pixel_formats = set(), set()
    seen_sops: set[str] = set()
    for ds in headers:
        meta = extract_metadata(ds)
        if (meta.study_instance_uid.value, meta.series_instance_uid.value) != expected:
            issues.append(ValidationIssue("SERIES_UID_MISMATCH", IssueLevel.ERROR,
                                          "An instance does not belong to the selected study/series."))
        for uid_field in (meta.study_instance_uid, meta.series_instance_uid, meta.sop_instance_uid):
            if uid_field.status is FieldStatus.MISSING:
                issues.append(ValidationIssue("MISSING_INSTANCE_UID", IssueLevel.ERROR,
                                              "A required DICOM instance UID is missing."))
            if uid_field.status is FieldStatus.INVALID:
                issues.append(ValidationIssue("INVALID_INSTANCE_UID", IssueLevel.ERROR,
                                              "A required DICOM instance UID is invalid."))
        if meta.sop_instance_uid.status is FieldStatus.VALID:
            sop = meta.sop_instance_uid.value
            if sop in seen_sops:
                issues.append(ValidationIssue("DUPLICATE_SOP_INSTANCE_UID", IssueLevel.ERROR,
                                              "Duplicate SOP Instance UID in the selected series."))
            seen_sops.add(sop)
        if meta.modality.status is not FieldStatus.VALID or meta.modality.value != "CT":
            issues.append(ValidationIssue("UNSUPPORTED_MODALITY", IssueLevel.ERROR,
                                          "The selected series contains a missing or non-CT modality."))
        if meta.number_of_frames.status is FieldStatus.UNSUPPORTED or (
            meta.number_of_frames.value is not None and meta.number_of_frames.value > 1
        ):
            issues.append(ValidationIssue("UNSUPPORTED_MULTIFRAME", IssueLevel.ERROR,
                                          "Multi-frame DICOM is not supported by this loader."))
        for name in ("Rows", "Columns", "PixelSpacing", "ImagePositionPatient", "ImageOrientationPatient",
                     "RescaleSlope", "RescaleIntercept", "BitsAllocated", "BitsStored", "PixelRepresentation",
                     "PhotometricInterpretation"):
            if name not in ds:
                level = IssueLevel.WARNING if name in ("RescaleSlope", "RescaleIntercept") else IssueLevel.ERROR
                issues.append(ValidationIssue(f"MISSING_{name.upper()}", level,
                                              f"Required metadata field {name} is missing."))
        required_fields = {
            "Rows": meta.rows, "Columns": meta.columns, "PixelSpacing": meta.pixel_spacing,
            "ImagePositionPatient": meta.image_position_patient,
            "ImageOrientationPatient": meta.image_orientation_patient,
            "BitsAllocated": meta.bits_allocated, "BitsStored": meta.bits_stored,
            "PixelRepresentation": meta.pixel_representation,
            "PhotometricInterpretation": meta.photometric_interpretation,
        }
        for name, field in required_fields.items():
            if field.status is FieldStatus.INVALID:
                issues.append(ValidationIssue(f"INVALID_{name.upper()}", IssueLevel.ERROR,
                                              f"Required metadata field {name} has an invalid value."))
        for name, field in (("RescaleSlope", meta.rescale_slope),
                            ("RescaleIntercept", meta.rescale_intercept)):
            if field.status is FieldStatus.INVALID:
                issues.append(ValidationIssue(f"INVALID_{name.upper()}", IssueLevel.ERROR,
                                              f"{name} must be a finite numeric value."))
        if meta.rows.status is FieldStatus.VALID and meta.columns.status is FieldStatus.VALID:
            dimensions.add((meta.rows.value, meta.columns.value))
        if meta.pixel_spacing.status is FieldStatus.VALID:
            sp = meta.pixel_spacing.value
            if any(not np.isfinite(v) or v <= 0 for v in sp):
                issues.append(ValidationIssue("INVALID_PIXEL_SPACING", IssueLevel.ERROR,
                                              "PixelSpacing must contain positive finite values."))
            else:
                spacings.append(sp)
        if meta.image_orientation_patient.status is FieldStatus.VALID:
            orientations.append(meta.image_orientation_patient.value)
        if meta.image_position_patient.status is FieldStatus.VALID:
            positions.append(meta.image_position_patient.value)
        photometrics.add(meta.photometric_interpretation.value)
        pixel_formats.add((meta.bits_allocated.value, meta.bits_stored.value, meta.pixel_representation.value))

    if len(dimensions) > 1:
        issues.append(ValidationIssue("INCONSISTENT_DIMENSIONS", IssueLevel.ERROR,
                                      "Rows or Columns differ within the series."))
    if len(spacings) != len(headers) or (spacings and any(not np.allclose(s, spacings[0], atol=1e-6) for s in spacings)):
        issues.append(ValidationIssue("INCONSISTENT_PIXEL_SPACING", IssueLevel.ERROR,
                                      "PixelSpacing is missing or inconsistent within the series."))
    if photometrics - {"MONOCHROME1", "MONOCHROME2"} or len(photometrics) > 1:
        issues.append(ValidationIssue("UNSUPPORTED_PHOTOMETRIC", IssueLevel.ERROR,
                                      "Only a consistent MONOCHROME1 or MONOCHROME2 series is supported."))
    if len(pixel_formats) > 1 or any(fmt[0] not in (8, 16, 32) or fmt[2] not in (0, 1)
                                     or fmt[1] is None or fmt[1] < 1 or fmt[1] > fmt[0]
                                     for fmt in pixel_formats):
        issues.append(ValidationIssue("UNSUPPORTED_PIXEL_FORMAT", IssueLevel.ERROR,
                                      "Pixel representation is inconsistent or unsupported."))
    if orientations:
        first = np.asarray(orientations[0], dtype=float)
        if any(not np.allclose(first, current, atol=1e-4) for current in orientations[1:]):
            issues.append(ValidationIssue("INCONSISTENT_ORIENTATION", IssueLevel.ERROR,
                                          "Image orientation differs within the series."))
    if len(positions) != len(headers):
        issues.append(ValidationIssue("MISSING_SLICE_POSITION", IssueLevel.ERROR,
                                      "Every instance requires ImagePositionPatient."))
    elif orientations:
        try:
            _, sorted_positions = sort_positions(positions, orientations[0])
            points = np.asarray(positions, dtype=float)
            normal = slice_normal(orientations[0])
            offsets = points - points[0]
            lateral = offsets - np.outer(offsets @ normal, normal)
            if np.any(np.linalg.norm(lateral, axis=1) > spacing_tolerance_mm):
                issues.append(ValidationIssue("UNSUPPORTED_IN_PLANE_SHIFT", IssueLevel.ERROR,
                                              "Slice origins shift within the image plane; orthogonal reconstruction refused."))
            diffs = np.diff(sorted_positions)
            if np.any(diffs <= spacing_tolerance_mm):
                issues.append(ValidationIssue("DUPLICATE_SLICE_POSITION", IssueLevel.ERROR,
                                              "Duplicate or near-duplicate physical slice positions detected."))
            elif len(diffs) > 1:
                median = float(np.median(diffs))
                if not np.allclose(diffs, median, atol=spacing_tolerance_mm, rtol=0.01):
                    issues.append(ValidationIssue("IRREGULAR_SLICE_SPACING", IssueLevel.ERROR,
                                                  "Non-uniform slice spacing cannot be represented as a regular volume."))
                if np.any(diffs > 1.5 * float(np.min(diffs))):
                    issues.append(ValidationIssue("POSSIBLE_MISSING_SLICE", IssueLevel.WARNING,
                                                  "A gap larger than expected suggests a missing slice."))
        except ValueError:
            issues.append(ValidationIssue("INVALID_GEOMETRY", IssueLevel.ERROR,
                                          "Image orientation or position values are invalid."))
    return ValidationResult(tuple(issues))
