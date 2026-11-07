"""Case-aware annotation technical QA; no anatomy thresholds are imposed."""

from __future__ import annotations

from collections.abc import Callable, Collection
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
import SimpleITK as sitk
from scipy import ndimage

from cardiofat.segmentation.volume import measure_mask_volume

from .case_manifest import PilotCase
from .models import Annotation, AnnotationStatus
from .validation import AnnotationValidationReport, validate_annotation


class AnnotationQAStatus(StrEnum):
    PASSED = "PASSED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class AnnotationQAReport:
    status: AnnotationQAStatus
    geometry: AnnotationValidationReport
    annotation_version_valid: bool
    revision_chain_valid: bool
    protocol_version_match: bool
    review_status_valid: bool
    connected_component_count: int
    annotated_slice_count: int
    empty_mask: bool
    volume_ml: float | None
    flags: tuple[str, ...]
    errors: tuple[str, ...]


def run_annotation_qa(
    case: PilotCase,
    annotation: Annotation,
    source_ct: sitk.Image,
    *,
    expected_version: int | None = None,
    expected_annotated_slice_indices: Collection[int] | None = None,
    expert_volume_review: Callable[[float], bool] | None = None,
) -> AnnotationQAReport:
    """Validate record and grid; unusual mask topology is flagged for review."""
    geometry = validate_annotation(annotation, source_ct)
    errors = [item for item in geometry.errors if item != "Annotation mask is empty"]
    flags: list[str] = []
    version_valid = annotation.version > 0 and (
        expected_version is None or annotation.version == expected_version
    )
    if not version_valid:
        errors.append("Annotation version does not match the expected revision")
    revision_chain_valid = (
        annotation.parent_version is None if annotation.version == 1
        else annotation.parent_version == annotation.version - 1
    )
    if not revision_chain_valid:
        errors.append("Annotation revision parent is missing or inconsistent")
    protocol_match = annotation.protocol_version == case.annotation_protocol_version
    if not protocol_match:
        errors.append("Annotation protocol version does not match case manifest")
    review_valid = annotation.status in {
        AnnotationStatus.PENDING_REVIEW, AnnotationStatus.EXPERT_REVIEWED
    }
    if not review_valid:
        errors.append("Annotation status is not eligible for QA review")
    if annotation.status is not case.annotation_status:
        errors.append("Annotation status does not match case manifest")
    if annotation.status is AnnotationStatus.EXPERT_REVIEWED and case.review_status.value != "APPROVED":
        errors.append("Expert-reviewed annotation is not approved in case manifest")
    array = sitk.GetArrayViewFromImage(annotation.mask) if annotation.mask.GetDimension() == 3 else np.zeros(0)
    empty = geometry.voxel_count == 0
    components = 0
    slice_count = 0
    if not empty and np.isin(array, (0, 1)).all():
        structure = ndimage.generate_binary_structure(3, 3)
        components = int(ndimage.label(array.astype(bool, copy=False), structure=structure)[1])
        occupied_slices = np.flatnonzero(np.any(array != 0, axis=(1, 2)))
        slice_count = int(occupied_slices.size)
        if occupied_slices.size > 1 and np.any(np.diff(occupied_slices) > 1):
            flags.append("INTERNAL_ANNOTATION_SLICE_GAP_REQUIRES_REVIEW")
        if expected_annotated_slice_indices is not None:
            expected = {int(index) for index in expected_annotated_slice_indices}
            actual = {int(index) for index in occupied_slices}
            if expected - actual:
                flags.append("PROTOCOL_EXPECTED_SLICES_EMPTY_OR_MISSING")
        if components > 1:
            flags.append("DISCONNECTED_COMPONENTS_REQUIRE_EXPERT_REVIEW")
    if empty:
        flags.append("EMPTY_MASK_REQUIRES_EXPERT_DISPOSITION")
    measurement = measure_mask_volume(annotation.mask, source_ct)
    volume_ml = measurement.volume_ml if measurement.status == "VALID" else None
    if volume_ml is not None and not np.isfinite(volume_ml):
        flags.append("NONFINITE_VOLUME_REQUIRES_REVIEW")
        volume_ml = None
    elif volume_ml is not None and expert_volume_review is not None and not expert_volume_review(volume_ml):
        flags.append("VOLUME_OUTSIDE_EXPERT_DEFINED_REVIEW_CRITERIA")
    if errors:
        status = AnnotationQAStatus.FAILED
    elif flags:
        status = AnnotationQAStatus.REVIEW_REQUIRED
    else:
        status = AnnotationQAStatus.PASSED
    return AnnotationQAReport(
        status, geometry, version_valid, revision_chain_valid, protocol_match, review_valid, components,
        slice_count, empty, volume_ml, tuple(flags), tuple(errors),
    )
