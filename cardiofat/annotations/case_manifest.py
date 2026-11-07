"""Non-identifying pilot case manifest with immutable versioned snapshots."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from .models import AnnotationStatus, validate_token


class PermissionStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    PENDING = "PENDING"
    REJECTED = "REJECTED"


class GateStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    PENDING = "PENDING"


class QAStatus(StrEnum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    NOT_RUN = "NOT_RUN"


class ReviewStatus(StrEnum):
    APPROVED = "APPROVED"
    PENDING = "PENDING"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class PilotCase:
    opaque_case_id: str
    opaque_study_id: str
    opaque_series_id: str
    data_source: str
    data_permission_status: PermissionStatus = PermissionStatus.PENDING
    annotation_protocol_version: str = "UNVERIFIED"
    annotation_status: AnnotationStatus = AnnotationStatus.DRAFT
    qa_status: QAStatus = QAStatus.NOT_RUN
    review_status: ReviewStatus = ReviewStatus.PENDING
    exclusion_reason: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        for name in ("opaque_case_id", "opaque_study_id", "opaque_series_id", "data_source"):
            validate_token(getattr(self, name), name)
        if self.exclusion_reason is not None:
            validate_token(self.exclusion_reason, "exclusion_reason")
        if not self.annotation_protocol_version.strip():
            raise ValueError("Protocol version is required; use UNVERIFIED when unknown")
        enum_fields = (
            ("data_permission_status", self.data_permission_status, PermissionStatus),
            ("annotation_status", self.annotation_status, AnnotationStatus),
            ("qa_status", self.qa_status, QAStatus),
            ("review_status", self.review_status, ReviewStatus),
        )
        for name, value, expected_type in enum_fields:
            if not isinstance(value, expected_type):
                raise TypeError(f"{name} must use a defined status value")


@dataclass(frozen=True)
class PilotCaseManifest:
    version: str
    cases: tuple[PilotCase, ...] = ()
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        validate_token(self.version, "manifest version")
        ids = [case.opaque_case_id for case in self.cases]
        if len(ids) != len(set(ids)):
            raise ValueError("Case IDs must be unique within a manifest")

    def add_case(self, case: PilotCase) -> PilotCaseManifest:
        if any(item.opaque_case_id == case.opaque_case_id for item in self.cases):
            raise ValueError("Case already exists in manifest")
        return PilotCaseManifest(self.version, (*self.cases, case), self.created_at, datetime.now(UTC))

    def update_case(self, opaque_case_id: str, **changes: object) -> PilotCaseManifest:
        """Return a new manifest snapshot; identity references cannot be rewritten."""
        allowed = {
            "data_permission_status", "annotation_protocol_version", "annotation_status",
            "qa_status", "review_status", "exclusion_reason",
        }
        if not changes or set(changes) - allowed:
            raise ValueError("Only case governance status fields may be updated")
        found = False
        updated: list[PilotCase] = []
        for case in self.cases:
            if case.opaque_case_id == opaque_case_id:
                found = True
                updated.append(replace(case, **changes, updated_at=datetime.now(UTC)))
            else:
                updated.append(case)
        if not found:
            raise KeyError("Case is not present in this manifest")
        return PilotCaseManifest(self.version, tuple(updated), self.created_at, datetime.now(UTC))


def write_manifest(manifest: PilotCaseManifest, path: str | Path) -> Path:
    """Write a new manifest snapshot and refuse to overwrite an existing file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "format": "cardiofat-pilot-manifest-v1",
        "version": manifest.version,
        "created_at": manifest.created_at.isoformat(),
        "updated_at": manifest.updated_at.isoformat(),
        "cases": [
            {**asdict(case),
             "data_permission_status": case.data_permission_status.value,
             "annotation_status": case.annotation_status.value,
             "qa_status": case.qa_status.value,
             "review_status": case.review_status.value,
             "created_at": case.created_at.isoformat(),
             "updated_at": case.updated_at.isoformat()}
            for case in manifest.cases
        ],
    }
    with target.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)
    return target


def read_manifest(path: str | Path) -> PilotCaseManifest:
    """Read a versioned manifest; schema limits persisted fields to opaque metadata."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    forbidden_keys = {"patientname", "patientid", "patientbirthdate", "birthdate"}

    def reject_identifier_fields(value: object) -> None:
        if isinstance(value, dict):
            if any(str(key).replace("_", "").lower() in forbidden_keys for key in value):
                raise ValueError("Manifest contains a prohibited direct-identifier field")
            for child in value.values():
                reject_identifier_fields(child)
        elif isinstance(value, list):
            for child in value:
                reject_identifier_fields(child)

    reject_identifier_fields(data)
    if data.get("format") != "cardiofat-pilot-manifest-v1":
        raise ValueError("Unsupported case manifest format")
    cases = tuple(
        PilotCase(
            opaque_case_id=item["opaque_case_id"], opaque_study_id=item["opaque_study_id"],
            opaque_series_id=item["opaque_series_id"], data_source=item["data_source"],
            data_permission_status=PermissionStatus(item["data_permission_status"]),
            annotation_protocol_version=item["annotation_protocol_version"],
            annotation_status=AnnotationStatus(item["annotation_status"]),
            qa_status=QAStatus(item["qa_status"]), review_status=ReviewStatus(item["review_status"]),
            exclusion_reason=item.get("exclusion_reason"),
            created_at=datetime.fromisoformat(item["created_at"]),
            updated_at=datetime.fromisoformat(item["updated_at"]),
        ) for item in data["cases"]
    )
    return PilotCaseManifest(
        data["version"], cases, datetime.fromisoformat(data["created_at"]),
        datetime.fromisoformat(data["updated_at"]),
    )
