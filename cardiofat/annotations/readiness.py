"""Explicit dataset/case readiness gates; pending evidence stays pending."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .case_manifest import (
    AnnotationStatus,
    GateStatus,
    PermissionStatus,
    PilotCase,
    QAStatus,
    ReviewStatus,
)


class ProvenanceStatus(StrEnum):
    VERIFIED = "VERIFIED"
    PENDING = "PENDING"


class GeometryGateStatus(StrEnum):
    PASSED = "PASSED"
    FAILED = "FAILED"


class ReadinessStatus(StrEnum):
    READY = "READY"
    BLOCKED = "BLOCKED"


class SplitGateStatus(StrEnum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    NOT_RUN = "NOT_RUN"


@dataclass(frozen=True)
class ReadinessEvidence:
    data_permission_status: PermissionStatus
    expert_protocol_status: GateStatus
    annotation_provenance_status: ProvenanceStatus
    geometry_status: GeometryGateStatus
    expert_review_status: ReviewStatus
    patient_split_status: SplitGateStatus


@dataclass(frozen=True)
class ReadinessReport:
    status: ReadinessStatus
    clinical_validation_status: str
    blockers: tuple[str, ...]


def evaluate_case_readiness(case: PilotCase, evidence: ReadinessEvidence) -> ReadinessReport:
    """Require every explicit gate; never infer approval from saved/reviewed state."""
    blockers: list[str] = []
    if (evidence.data_permission_status is not PermissionStatus.CONFIRMED
            or case.data_permission_status is not PermissionStatus.CONFIRMED):
        blockers.append("DATA_PERMISSION_NOT_CONFIRMED")
    if (evidence.expert_protocol_status is not GateStatus.CONFIRMED
            or case.annotation_protocol_version == "UNVERIFIED"):
        blockers.append("EXPERT_PROTOCOL_NOT_CONFIRMED")
    if evidence.annotation_provenance_status is not ProvenanceStatus.VERIFIED:
        blockers.append("ANNOTATION_PROVENANCE_NOT_VERIFIED")
    if evidence.geometry_status is not GeometryGateStatus.PASSED or case.qa_status is not QAStatus.PASSED:
        blockers.append("GEOMETRY_OR_CASE_QA_NOT_PASSED")
    if evidence.expert_review_status is not ReviewStatus.APPROVED:
        blockers.append("EXPERT_REVIEW_NOT_APPROVED")
    if case.review_status is not ReviewStatus.APPROVED or case.annotation_status is not AnnotationStatus.EXPERT_REVIEWED:
        blockers.append("CASE_ANNOTATION_REVIEW_STATE_NOT_APPROVED")
    if evidence.patient_split_status is not SplitGateStatus.PASSED:
        blockers.append("PATIENT_SPLIT_NOT_PASSED")
    return ReadinessReport(
        ReadinessStatus.READY if not blockers else ReadinessStatus.BLOCKED,
        "NOT_VALIDATED", tuple(blockers),
    )


def evaluate_dataset_readiness(reports: tuple[ReadinessReport, ...] | list[ReadinessReport],
                               *, split_status: SplitGateStatus) -> ReadinessReport:
    """Dataset is READY only if every case and the split gate pass."""
    blockers = [f"CASE_{index}_NOT_READY" for index, item in enumerate(reports, 1)
                if item.status is not ReadinessStatus.READY]
    if split_status is not SplitGateStatus.PASSED:
        blockers.append("DATASET_PATIENT_SPLIT_NOT_PASSED")
    if not reports:
        blockers.append("NO_CASES_IN_DATASET")
    return ReadinessReport(
        ReadinessStatus.READY if not blockers else ReadinessStatus.BLOCKED,
        "NOT_VALIDATED", tuple(blockers),
    )
