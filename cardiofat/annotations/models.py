"""Non-identifying, versioned annotation metadata."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

import SimpleITK as sitk


class AnnotationStatus(StrEnum):
    DRAFT = "DRAFT"
    PENDING_REVIEW = "PENDING_REVIEW"
    EXPERT_REVIEWED = "EXPERT_REVIEWED"
    REJECTED = "REJECTED"


class GeometryStatus(StrEnum):
    VALID = "VALID"
    INVALID = "INVALID"
    NOT_CHECKED = "NOT_CHECKED"


_SAFE_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


def validate_token(value: str, field_name: str) -> str:
    """Restrict identifiers to opaque internal tokens; never accept paths."""
    if not isinstance(value, str) or not _SAFE_TOKEN.fullmatch(value) or value in {".", ".."}:
        raise ValueError(f"{field_name} must be a non-identifying internal token")
    return value


@dataclass(frozen=True)
class Annotation:
    """A binary mask revision and non-identifying provenance fields."""

    annotation_id: str
    case_id: str
    study_reference: str
    series_reference: str
    version: int
    mask: sitk.Image = field(repr=False, compare=False)
    status: AnnotationStatus = AnnotationStatus.DRAFT
    reviewer_role: str | None = None
    reviewer_pseudonym: str | None = None
    protocol_version: str = "UNVERIFIED"
    geometry_status: GeometryStatus = GeometryStatus.NOT_CHECKED
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    modified_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    parent_version: int | None = None
    clinical_validation_status: str = "NOT_VALIDATED"

    def __post_init__(self) -> None:
        for name in ("annotation_id", "case_id", "study_reference", "series_reference"):
            validate_token(getattr(self, name), name)
        if self.version < 1:
            raise ValueError("Annotation version must be positive")
        if self.parent_version is not None and self.parent_version >= self.version:
            raise ValueError("Parent version must be lower than this revision")
        if not self.protocol_version.strip():
            raise ValueError("Protocol version is required; use UNVERIFIED when unknown")
        if self.reviewer_pseudonym is not None:
            validate_token(self.reviewer_pseudonym, "reviewer_pseudonym")
        if self.reviewer_role is not None and (
            not self.reviewer_role.strip() or len(self.reviewer_role) > 80
        ):
            raise ValueError("Reviewer role must be a short non-empty role label")
        if self.status is AnnotationStatus.EXPERT_REVIEWED and not (
            self.reviewer_role and self.reviewer_pseudonym
        ):
            raise ValueError("EXPERT_REVIEWED requires reviewer role and pseudonymous reviewer identifier")
        if self.clinical_validation_status != "NOT_VALIDATED":
            raise ValueError("This tooling does not certify clinical validation")

