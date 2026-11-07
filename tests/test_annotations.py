"""Annotation tooling tests use only synthetic images and masks."""

import json

import numpy as np
import pytest
import SimpleITK as sitk

from cardiofat.annotations import (
    Annotation,
    AnnotationStatus,
    GeometryStatus,
    create_revision,
    export_annotation,
    import_annotation,
    validate_annotation,
)
from tests.fixtures.roi_factory import synthetic_image


def _mask(image: sitk.Image, voxels: tuple[tuple[int, int, int], ...] = ((1, 1, 1),)):
    mask = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    mask.CopyInformation(image)
    for point in voxels:
        mask[point] = 1
    return mask


def _annotation(image: sitk.Image, mask: sitk.Image | None = None, **kwargs):
    fields = {
        "annotation_id": "ann-001", "case_id": "case-internal-001",
        "study_reference": "study-ref-001", "series_reference": "series-ref-001",
        "version": 1, "mask": mask if mask is not None else _mask(image),
        "protocol_version": "UNVERIFIED",
    }
    fields.update(kwargs)
    return Annotation(**fields)


def test_valid_geometry_report_includes_dimensions_and_alignment():
    image = synthetic_image()
    report = validate_annotation(_annotation(image), image)
    assert report.valid
    assert report.geometry_status is GeometryStatus.VALID
    assert report.dimensions_match and report.spacing_match and report.origin_match
    assert report.direction_match and report.physical_alignment
    assert report.voxel_count == 1


@pytest.mark.parametrize("field,value", [
    ("spacing", (0.71, 0.8, 1.5)),
    ("origin", (9.0, 8.0, 7.0)),
    ("direction", (-1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, -1.0)),
])
def test_physical_geometry_mismatch_is_reported(field, value):
    image = synthetic_image()
    mask = _mask(image)
    getattr(mask, f"Set{field.title()}")(value)
    report = validate_annotation(_annotation(image, mask), image)
    assert not report.valid
    assert not report.physical_alignment
    assert report.geometry_status is GeometryStatus.INVALID


def test_dimension_mismatch_and_empty_mask_are_reported():
    image = synthetic_image()
    wrong = sitk.Image((2, 3, 4), sitk.sitkUInt8)
    report = validate_annotation(_annotation(image, wrong), image)
    assert not report.dimensions_match
    assert any("dimensions" in item for item in report.errors)
    empty = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    empty.CopyInformation(image)
    empty_report = validate_annotation(_annotation(image, empty), image)
    assert any("empty" in item for item in empty_report.errors)


def test_roundtrip_preserves_mask_geometry_and_revision_is_immutable(tmp_path):
    image = synthetic_image()
    original = _annotation(image)
    mask_path, metadata_path = export_annotation(original, tmp_path, source_ct=image)
    restored = import_annotation(mask_path, metadata_path, source_ct=image)
    assert restored.version == 1
    assert restored.mask.GetSpacing() == image.GetSpacing()
    assert restored.mask.GetOrigin() == image.GetOrigin()
    assert restored.mask.GetDirection() == image.GetDirection()
    np.testing.assert_array_equal(
        sitk.GetArrayViewFromImage(restored.mask), sitk.GetArrayViewFromImage(original.mask)
    )
    edited_mask = _mask(image, ((1, 1, 1), (2, 1, 1)))
    revision = create_revision(original, edited_mask, source_ct=image)
    assert original.version == 1
    assert revision.version == 2 and revision.parent_version == 1
    with pytest.raises(FileExistsError):
        export_annotation(original, tmp_path, source_ct=image)


def test_metadata_stays_nonidentifying_and_review_does_not_validate_clinically(tmp_path):
    image = synthetic_image()
    annotation = _annotation(image)
    _, metadata_path = export_annotation(annotation, tmp_path, source_ct=image)
    data = json.loads(metadata_path.read_text(encoding="utf-8"))
    assert data["clinical_validation_status"] == "NOT_VALIDATED"
    assert "PatientName" not in json.dumps(data)
    with pytest.raises(ValueError, match="non-identifying"):
        _annotation(image, case_id="patient id/123")


def test_expert_review_requires_reviewer_attribution():
    image = synthetic_image()
    with pytest.raises(ValueError, match="reviewer role"):
        _annotation(image, status=AnnotationStatus.EXPERT_REVIEWED)
    reviewed = _annotation(
        image, status=AnnotationStatus.EXPERT_REVIEWED,
        reviewer_role="radiologist", reviewer_pseudonym="reviewer-a",
    )
    assert reviewed.clinical_validation_status == "NOT_VALIDATED"
