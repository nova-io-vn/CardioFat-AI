"""Versioned anatomical ROI protocol records."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class ProtocolStatus(StrEnum):
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
    RETIRED = "RETIRED"


@dataclass(frozen=True)
class ROIProtocol:
    """Protocol metadata; VERIFIED must be backed by an explicit authority."""

    protocol_id: str
    name: str
    version: str
    status: ProtocolStatus = ProtocolStatus.UNVERIFIED
    source_reference: str | None = None
    approver_role: str | None = None
    approval_reference: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.protocol_id.strip() or not self.name.strip() or not self.version.strip():
            raise ValueError("Protocol ID, name and version are required")
        if self.status is ProtocolStatus.VERIFIED and not (
            self.source_reference and self.approver_role and self.approval_reference
        ):
            raise ValueError("A verified protocol requires source and authorized approval references")
