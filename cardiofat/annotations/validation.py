"""Detailed exact-grid validation for expert annotation masks."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import SimpleITK as sitk

from cardiofat.roi.validation import has_valid_geometry

from .models import Annotation, GeometryStatus


@dataclass(frozen=True)
class AnnotationValidationReport:
    valid: bool
    geometry_status: GeometryStatus
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    voxel_count: int
    dimensions_match: bool
    spacing_match: bool
    origin_match: bool
    direction_match: bool
    physical_alignment: bool


def validate_annotation(
    annotation: Annotation, source_ct: sitk.Image, *, tolerance: float = 1e-5
) -> AnnotationValidationReport:
    """Compare dimensions and physical mapping without resampling or repair."""
    errors: list[str] = []
    mask = annotation.mask
    if source_ct.GetDimension() != 3 or mask.GetDimension() != 3:
        return AnnotationValidationReport(
            False, GeometryStatus.INVALID, ("Source CT and annotation must be 3D",), (),
            0, False, False, False, False, False,
        )
    dimensions_match = mask.GetSize() == source_ct.GetSize()
    spacing_match = bool(np.allclose(mask.GetSpacing(), source_ct.GetSpacing(), atol=tolerance, rtol=0))
    origin_match = bool(np.allclose(mask.GetOrigin(), source_ct.GetOrigin(), atol=tolerance, rtol=0))
    direction_match = bool(np.allclose(mask.GetDirection(), source_ct.GetDirection(), atol=tolerance, rtol=0))
    source_valid = has_valid_geometry(source_ct)
    mask_valid = has_valid_geometry(mask)
    if not source_valid:
        errors.append("Source CT geometry is invalid or incomplete")
    if not mask_valid:
        errors.append("Annotation mask geometry is invalid or incomplete")
    if not dimensions_match:
        errors.append("Annotation dimensions do not match source CT")
    if not spacing_match:
        errors.append("Annotation spacing does not match source CT")
    if not origin_match:
        errors.append("Annotation origin does not match source CT")
    if not direction_match:
        errors.append("Annotation direction does not match source CT")
    values = sitk.GetArrayViewFromImage(mask)
    if not np.isin(values, (0, 1)).all():
        errors.append("Annotation mask must be binary with values 0 and 1")
    voxel_count = int(np.count_nonzero(values))
    if voxel_count == 0:
        errors.append("Annotation mask is empty")
    aligned = source_valid and mask_valid and dimensions_match and spacing_match and origin_match and direction_match
    return AnnotationValidationReport(
        not errors,
        GeometryStatus.VALID if aligned and not errors else GeometryStatus.INVALID,
        tuple(errors), (), voxel_count, dimensions_match, spacing_match, origin_match,
        direction_match, aligned,
    )
