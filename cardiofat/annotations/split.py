"""Patient-group split governance; no automatic ratios or case assignment."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from .case_manifest import PermissionStatus, PilotCase, QAStatus, ReviewStatus
from .models import AnnotationStatus, validate_token


class DataPartition(StrEnum):
    TRAINING = "TRAINING"
    VALIDATION = "VALIDATION"
    INDEPENDENT_TEST = "INDEPENDENT_TEST"


@dataclass(frozen=True)
class SplitAssignment:
    opaque_case_id: str
    patient_group_token: str
    partition: DataPartition

    def __post_init__(self) -> None:
        validate_token(self.opaque_case_id, "opaque_case_id")
        validate_token(self.patient_group_token, "patient_group_token")


@dataclass(frozen=True)
class SplitValidationReport:
    passed: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    assigned_case_count: int
    partition_counts: dict[str, int]


@dataclass(frozen=True)
class SplitPlan:
    version: str
    dataset_version: str
    assignments: tuple[SplitAssignment, ...]
    validation: SplitValidationReport
    official: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


def validate_patient_split(
    cases: tuple[PilotCase, ...] | list[PilotCase],
    assignments: tuple[SplitAssignment, ...] | list[SplitAssignment],
    *,
    official: bool = False,
    expert_protocol_confirmed: bool = False,
    annotation_provenance_verified: bool = False,
) -> SplitValidationReport:
    """Check case coverage, authorization, and single-partition patient grouping."""
    errors: list[str] = []
    warnings: list[str] = []
    case_ids = [case.opaque_case_id for case in cases]
    assigned_ids = [assignment.opaque_case_id for assignment in assignments]
    if len(case_ids) != len(set(case_ids)):
        errors.append("Case manifest contains duplicate case IDs")
    if len(assigned_ids) != len(set(assigned_ids)):
        errors.append("Split contains duplicate case assignments")
    known = set(case_ids)
    if set(assigned_ids) - known:
        errors.append("Split contains cases absent from the supplied manifest")
    if known - set(assigned_ids):
        errors.append("Split does not account for every supplied case")
    case_by_id = {case.opaque_case_id: case for case in cases}
    patient_partitions: dict[str, set[DataPartition]] = {}
    for assignment in assignments:
        patient_partitions.setdefault(assignment.patient_group_token, set()).add(assignment.partition)
        case = case_by_id.get(assignment.opaque_case_id)
        if case and case.data_permission_status is not PermissionStatus.CONFIRMED:
            errors.append(f"Case {assignment.opaque_case_id} does not have confirmed data permission")
        if official and case:
            if case.annotation_protocol_version == "UNVERIFIED":
                errors.append(f"Case {assignment.opaque_case_id} has no verified annotation protocol version")
            if case.annotation_status is not AnnotationStatus.EXPERT_REVIEWED:
                errors.append(f"Case {assignment.opaque_case_id} lacks expert-reviewed annotation")
            if case.qa_status is not QAStatus.PASSED:
                errors.append(f"Case {assignment.opaque_case_id} has not passed annotation QA")
            if case.review_status is not ReviewStatus.APPROVED:
                errors.append(f"Case {assignment.opaque_case_id} lacks approved expert review")
    if any(len(partitions) > 1 for partitions in patient_partitions.values()):
        errors.append("Patient-level leakage: a patient group appears in multiple partitions")
    counts = {partition.value: sum(item.partition is partition for item in assignments)
              for partition in DataPartition}
    if official and not assignments:
        errors.append("An official split cannot be empty")
    if official and {item.partition for item in assignments} != set(DataPartition):
        errors.append("Official split must contain training, validation, and independent test partitions")
    if official and not expert_protocol_confirmed:
        errors.append("Expert-approved protocol confirmation is required for an official split")
    if official and not annotation_provenance_verified:
        errors.append("Verified annotation provenance is required for an official split")
    if not official:
        warnings.append("Non-official planning assignment; not approved for model development or evaluation")
    return SplitValidationReport(not errors, tuple(errors), tuple(warnings), len(assigned_ids), counts)


def create_split_plan(
    cases: tuple[PilotCase, ...] | list[PilotCase],
    assignments: tuple[SplitAssignment, ...] | list[SplitAssignment],
    *,
    version: str,
    dataset_version: str,
    official: bool = False,
    expert_protocol_confirmed: bool = False,
    annotation_provenance_verified: bool = False,
) -> SplitPlan:
    """Validate caller-provided assignments; never chooses a split or ratio."""
    validate_token(version, "split version")
    validate_token(dataset_version, "dataset version")
    report = validate_patient_split(
        cases, assignments, official=official,
        expert_protocol_confirmed=expert_protocol_confirmed,
        annotation_provenance_verified=annotation_provenance_verified,
    )
    if official and not report.passed:
        raise ValueError("Official split validation failed: " + "; ".join(report.errors))
    return SplitPlan(version, dataset_version, tuple(assignments), report, official, datetime.now(UTC))


def write_split_plan(plan: SplitPlan, path: str | Path) -> Path:
    """Write a new versioned split snapshot and refuse to overwrite it."""
    if plan.official and not plan.validation.passed:
        raise ValueError("Cannot persist an invalid official split")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "format": "cardiofat-patient-split-v1", "version": plan.version,
        "dataset_version": plan.dataset_version, "official": plan.official,
        "created_at": plan.created_at.isoformat(),
        "assignments": [
            {**asdict(item), "partition": item.partition.value}
            for item in plan.assignments
        ],
        "validation": asdict(plan.validation),
    }
    with target.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)
    return target
