"""ROI records that keep voxel and physical image coordinates distinct."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

import SimpleITK as sitk


class CoordinateSystem(StrEnum):
    """Physical reference convention for image geometry."""

    LPS = "LPS"


class ROISource(StrEnum):
    """Origin category for an ROI, not a claim about its validity."""

    SYNTHETIC = "SYNTHETIC"
    MANUAL = "MANUAL"
    IMPORTED = "IMPORTED"
    ALGORITHM = "ALGORITHM"


class ROIReviewStatus(StrEnum):
    """Human review state; creation does not imply approval."""

    PENDING_REVIEW = "PENDING_REVIEW"
    REVIEWED = "REVIEWED"
    CONFIRMED = "CONFIRMED"


@dataclass(frozen=True)
class ROI:
    """A binary ROI mask registered to one exact 3D image grid.

    ``mask`` indexes voxel coordinates (i,j,k) through SimpleITK. Its physical
    coordinates are defined by spacing, origin and direction; the coordinate
    convention is recorded separately. ``image_reference`` is an opaque local
    reference and must not contain patient identifiers.
    """

    roi_id: str
    mask: sitk.Image = field(repr=False, compare=False)
    source: ROISource
    creation_method: str
    protocol_id: str | None = None
    review_status: ROIReviewStatus = ROIReviewStatus.PENDING_REVIEW
    coordinate_system: CoordinateSystem = CoordinateSystem.LPS
    image_reference: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def dimensions_xyz(self) -> tuple[int, int, int]:
        return tuple(int(value) for value in self.mask.GetSize())

    @property
    def spacing_xyz_mm(self) -> tuple[float, float, float]:
        return tuple(float(value) for value in self.mask.GetSpacing())

    @property
    def origin_mm(self) -> tuple[float, float, float]:
        return tuple(float(value) for value in self.mask.GetOrigin())

    @property
    def direction(self) -> tuple[float, ...]:
        return tuple(float(value) for value in self.mask.GetDirection())
