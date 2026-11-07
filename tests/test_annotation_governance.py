"""Governance, QA and agreement tests use synthetic volumes only."""

from dataclasses import replace

import pytest
import SimpleITK as sitk

from cardiofat.annotations import (
    Annotation,
    AnnotationStatus,
    DataPartition,
    GateStatus,
    GeometryGateStatus,
    PermissionStatus,
    PilotCase,
    PilotCaseManifest,
    ProvenanceStatus,
    QAStatus,
    ReadinessEvidence,
    ReadinessStatus,
    ReviewStatus,
    SplitAssignment,
    SplitGateStatus,
    compare_annotations,
    create_split_plan,
    evaluate_case_readiness,
    evaluate_dataset_readiness,
    read_manifest,
    run_annotation_qa,
    validate_patient_split,
    write_agreement_report,
    write_manifest,
    write_split_plan,
)
from tests.fixtures.roi_factory import synthetic_image


def _case(**changes) -> PilotCase:
    defaults = {
        "opaque_case_id": "case-01", "opaque_study_id": "study-01", "opaque_series_id": "series-01",
        "data_source": "synthetic-fixture", "data_permission_status": PermissionStatus.CONFIRMED,
        "annotation_protocol_version": "protocol-1", "annotation_status": AnnotationStatus.PENDING_REVIEW,
        "qa_status": QAStatus.PASSED, "review_status": ReviewStatus.PENDING,
    }
    defaults.update(changes)
    return PilotCase(**defaults)


def _annotation(image, voxels=((1, 1, 1),), *, annotator="reviewer-a", annotation_id="ann-a",
                status=AnnotationStatus.PENDING_REVIEW, protocol="protocol-1"):
    mask = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    mask.CopyInformation(image)
    for voxel in voxels:
        mask[voxel] = 1
    return Annotation(
        annotation_id=annotation_id, case_id="case-01", study_reference="study-01",
        series_reference="series-01", version=1, mask=mask, status=status,
        reviewer_role="expert", reviewer_pseudonym=annotator, protocol_version=protocol,
    )


def test_annotation_qa_rejects_geometry_mismatch_and_invalid_labels():
    image = synthetic_image()
    annotation = _annotation(image)
    shifted = sitk.Image(annotation.mask)
    shifted.SetOrigin((13.0, -8.0, 31.0))
    report = run_annotation_qa(_case(), replace(annotation, mask=shifted), image)
    assert report.status.value == "FAILED"
    assert "origin" in " ".join(report.errors).lower()

    bad_labels = sitk.Image(annotation.mask)
    bad_labels[2, 1, 1] = 2
    report = run_annotation_qa(_case(), replace(annotation, mask=bad_labels), image)
    assert report.status.value == "FAILED"
    assert "binary" in " ".join(report.errors)


def test_empty_and_disconnected_masks_are_flagged_without_numeric_rejection_rules():
    image = synthetic_image()
    empty = _annotation(image, voxels=())
    report = run_annotation_qa(_case(), empty, image)
    assert report.status.value == "REVIEW_REQUIRED"
    assert report.empty_mask
    separated = _annotation(image, voxels=((0, 0, 0), (5, 4, 3)))
    report = run_annotation_qa(_case(), separated, image)
    assert report.connected_component_count == 2
    assert "DISCONNECTED_COMPONENTS_REQUIRE_EXPERT_REVIEW" in report.flags


def test_qa_checks_revision_protocol_and_review_state():
    image = synthetic_image()
    annotation = _annotation(image, protocol="different-protocol")
    report = run_annotation_qa(_case(), annotation, image, expected_version=2)
    assert report.status.value == "FAILED"
    assert not report.annotation_version_valid
    assert not report.protocol_version_match


def test_qa_flags_revision_chain_slice_gaps_and_expert_volume_rule():
    image = synthetic_image()
    gap = _annotation(image, voxels=((0, 1, 0), (0, 1, 3)))
    report = run_annotation_qa(
        _case(), replace(gap, version=3, parent_version=1), image,
        expected_annotated_slice_indices=(0, 1, 2, 3), expert_volume_review=lambda _v: False,
    )
    assert report.status.value == "FAILED"  # inconsistent revision chain
    assert not report.revision_chain_valid
    assert "INTERNAL_ANNOTATION_SLICE_GAP_REQUIRES_REVIEW" in report.flags
    assert "PROTOCOL_EXPECTED_SLICES_EMPTY_OR_MISSING" in report.flags
    assert "VOLUME_OUTSIDE_EXPERT_DEFINED_REVIEW_CRITERIA" in report.flags


def test_pairwise_agreement_metrics_respect_spacing_and_report_volume():
    image = synthetic_image()
    first = _annotation(image, voxels=((1, 1, 1),), annotator="reviewer-a", annotation_id="ann-a")
    second = _annotation(image, voxels=((1, 1, 1), (2, 1, 1)), annotator="reviewer-b", annotation_id="ann-b")
    result = compare_annotations([first, second], image, source_ct_confirmed=True)[0]
    assert result.dice == pytest.approx(2 / 3)
    assert result.iou == pytest.approx(0.5)
    assert result.absolute_volume_difference_ml == pytest.approx(0.00084)
    assert result.relative_volume_difference_percent == pytest.approx(200 / 3)
    assert result.hd95_mm == pytest.approx(0.63)
    assert result.left_annotator == "reviewer-a"


def test_agreement_report_is_detailed_non_overwriting_and_requires_ct_confirmation(tmp_path):
    image = synthetic_image()
    first = _annotation(image, annotator="reviewer-a", annotation_id="ann-a")
    second = _annotation(image, annotator="reviewer-b", annotation_id="ann-b")
    with pytest.raises(ValueError, match="confirm the source CT"):
        compare_annotations([first, second], image)
    result = compare_annotations([first, second], image, source_ct_confirmed=True)
    path = write_agreement_report(result, tmp_path / "agreement.json")
    assert "reviewer-a" in path.read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        write_agreement_report(result, path)


def test_agreement_rejects_different_physical_grid_and_handles_empty_masks():
    image = synthetic_image()
    first = _annotation(image, annotator="reviewer-a")
    second = _annotation(image, annotator="reviewer-b", annotation_id="ann-b")
    shifted = sitk.Image(second.mask)
    shifted.SetSpacing((0.71, 0.8, 1.5))
    with pytest.raises(ValueError, match="geometry"):
        compare_annotations([first, replace(second, mask=shifted)], image, source_ct_confirmed=True)
    empty_a = _annotation(image, voxels=(), annotator="reviewer-a")
    empty_b = _annotation(image, voxels=(), annotator="reviewer-b", annotation_id="ann-b")
    empty_result = compare_annotations([empty_a, empty_b], image, source_ct_confirmed=True)[0]
    assert empty_result.dice is None and empty_result.iou is None
    assert empty_result.hd95_mm is None
    empty_b = _annotation(image, voxels=(), annotator="reviewer-b", annotation_id="ann-b")
    mixed = compare_annotations([empty_a, empty_b], image, source_ct_confirmed=True)[0]
    assert mixed.dice is None
    first_as_b = replace(first, reviewer_pseudonym="reviewer-b", annotation_id="ann-b")
    mixed = compare_annotations([empty_a, first_as_b], image, source_ct_confirmed=True)[0]
    assert mixed.dice == 0.0 and mixed.iou == 0.0
    assert mixed.absolute_volume_difference_ml is not None
    with pytest.raises(ValueError, match="Empty annotation"):
        compare_annotations([empty_a, empty_b], image, empty_policy="raise", source_ct_confirmed=True)


def test_case_manifest_is_non_overwriting_and_roundtrips(tmp_path):
    manifest = PilotCaseManifest("manifest-v1").add_case(_case())
    path = write_manifest(manifest, tmp_path / "manifest.json")
    loaded = read_manifest(path)
    assert loaded.cases[0].opaque_case_id == "case-01"
    with pytest.raises(FileExistsError):
        write_manifest(manifest, path)
    with pytest.raises(ValueError, match="non-identifying"):
        _case(opaque_case_id="Patient Name")
    updated = loaded.update_case("case-01", qa_status=QAStatus.FAILED)
    assert updated.cases[0].qa_status is QAStatus.FAILED
    assert loaded.cases[0].qa_status is QAStatus.PASSED
    payload = path.read_text(encoding="utf-8").replace('"format":', '"PatientID": "synthetic-marker", "format":')
    path.write_text(payload, encoding="utf-8")
    with pytest.raises(ValueError, match="prohibited direct-identifier field"):
        read_manifest(path)


def test_split_leakage_pending_permission_and_official_requirements():
    approved_case = {
        "annotation_status": AnnotationStatus.EXPERT_REVIEWED, "qa_status": QAStatus.PASSED,
        "review_status": ReviewStatus.APPROVED,
    }
    cases = [_case(**approved_case), _case(
        opaque_case_id="case-02", opaque_series_id="series-02", **approved_case
    )]
    leaked = [
        SplitAssignment("case-01", "person-token", DataPartition.TRAINING),
        SplitAssignment("case-02", "person-token", DataPartition.INDEPENDENT_TEST),
    ]
    result = validate_patient_split(cases, leaked)
    assert not result.passed
    assert any("leakage" in error.lower() for error in result.errors)
    pending = [_case(data_permission_status=PermissionStatus.PENDING)]
    assignments = [SplitAssignment("case-01", "person-token", DataPartition.TRAINING)]
    with pytest.raises(ValueError, match="permission"):
        create_split_plan(pending, assignments, version="split-v1", dataset_version="ds-v1", official=True)
    with pytest.raises(ValueError, match="training, validation"):
        create_split_plan(cases, [
            SplitAssignment("case-01", "person-1", DataPartition.TRAINING),
            SplitAssignment("case-02", "person-2", DataPartition.TRAINING),
        ], version="split-v1", dataset_version="ds-v1", official=True,
            expert_protocol_confirmed=True, annotation_provenance_verified=True)


def test_official_split_requires_all_readiness_evidence():
    cases = [
        _case(opaque_case_id="case-train", opaque_series_id="series-train",
              annotation_status=AnnotationStatus.EXPERT_REVIEWED, qa_status=QAStatus.PASSED,
              review_status=ReviewStatus.APPROVED),
        _case(opaque_case_id="case-val", opaque_series_id="series-val",
              annotation_status=AnnotationStatus.EXPERT_REVIEWED, qa_status=QAStatus.PASSED,
              review_status=ReviewStatus.APPROVED),
        _case(opaque_case_id="case-test", opaque_series_id="series-test",
              annotation_status=AnnotationStatus.EXPERT_REVIEWED, qa_status=QAStatus.PASSED,
              review_status=ReviewStatus.APPROVED),
    ]
    assignments = [
        SplitAssignment("case-train", "person-a", DataPartition.TRAINING),
        SplitAssignment("case-val", "person-b", DataPartition.VALIDATION),
        SplitAssignment("case-test", "person-c", DataPartition.INDEPENDENT_TEST),
    ]
    with pytest.raises(ValueError, match="protocol confirmation"):
        create_split_plan(cases, assignments, version="official-v1", dataset_version="ds-v1",
                          official=True, annotation_provenance_verified=True)
    plan = create_split_plan(
        cases, assignments, version="official-v1", dataset_version="ds-v1", official=True,
        expert_protocol_confirmed=True, annotation_provenance_verified=True,
    )
    assert plan.official and plan.validation.passed


def test_nonofficial_split_is_explicit_and_write_refuses_overwrite(tmp_path):
    cases = [_case()]
    assignments = [SplitAssignment("case-01", "person-1", DataPartition.TRAINING)]
    plan = create_split_plan(cases, assignments, version="draft-v1", dataset_version="ds-v1")
    assert not plan.official and plan.validation.warnings
    path = write_split_plan(plan, tmp_path / "split.json")
    with pytest.raises(FileExistsError):
        write_split_plan(plan, path)


def test_readiness_gate_blocks_unpermissioned_unreviewed_case_and_dataset():
    case = _case(data_permission_status=PermissionStatus.PENDING, review_status=ReviewStatus.PENDING)
    evidence = ReadinessEvidence(
        PermissionStatus.PENDING, GateStatus.PENDING, ProvenanceStatus.PENDING,
        GeometryGateStatus.PASSED, ReviewStatus.PENDING, SplitGateStatus.NOT_RUN,
    )
    report = evaluate_case_readiness(case, evidence)
    assert report.status is ReadinessStatus.BLOCKED
    assert report.clinical_validation_status == "NOT_VALIDATED"
    assert "DATA_PERMISSION_NOT_CONFIRMED" in report.blockers
    assert "EXPERT_REVIEW_NOT_APPROVED" in report.blockers
    assert evaluate_dataset_readiness([report], split_status=SplitGateStatus.NOT_RUN).status is ReadinessStatus.BLOCKED


def test_readiness_requires_every_gate_even_if_ct_geometry_is_valid():
    case = _case(
        annotation_status=AnnotationStatus.EXPERT_REVIEWED,
        review_status=ReviewStatus.APPROVED,
        annotation_protocol_version="protocol-1",
    )
    evidence = ReadinessEvidence(
        PermissionStatus.CONFIRMED, GateStatus.CONFIRMED, ProvenanceStatus.VERIFIED,
        GeometryGateStatus.PASSED, ReviewStatus.APPROVED, SplitGateStatus.PASSED,
    )
    report = evaluate_case_readiness(case, evidence)
    assert report.status is ReadinessStatus.READY
    assert report.clinical_validation_status == "NOT_VALIDATED"
