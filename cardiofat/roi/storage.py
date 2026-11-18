"""Local ROI persistence without patient identifiers."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import SimpleITK as sitk

from .models import ROI, CoordinateSystem, ROIReviewStatus, ROISource
from .validation import require_valid_roi


def _safe_id(value: str) -> str:
    if not value or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for ch in value):
        raise ValueError("ROI ID must contain only letters, digits, hyphen and underscore")
    return value


def save_roi(roi: ROI, directory: str | Path, *, reference_image: sitk.Image) -> tuple[Path, Path]:
    """Write a compressed mask and non-identifying JSON metadata to a local directory."""
    require_valid_roi(roi, reference_image)
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    stem = _safe_id(roi.roi_id)
    mask_path, metadata_path = target / f"{stem}.mha", target / f"{stem}.json"
    if mask_path.exists() or metadata_path.exists():
        raise FileExistsError("ROI output already exists; refusing to overwrite")
    sitk.WriteImage(roi.mask, str(mask_path), useCompression=True)
    metadata = {
        "roi_id": roi.roi_id,
        "dimensions_xyz": roi.dimensions_xyz,
        "spacing_xyz_mm": roi.spacing_xyz_mm,
        "origin_mm": roi.origin_mm,
        "direction": roi.direction,
        "coordinate_system": roi.coordinate_system.value,
        "source": roi.source.value,
        "creation_method": roi.creation_method,
        "protocol_id": roi.protocol_id,
        "review_status": roi.review_status.value,
        "created_at": roi.created_at.isoformat(),
        "mask_file": mask_path.name,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return mask_path, metadata_path


def load_roi(metadata_path: str | Path, *, reference_image: sitk.Image) -> ROI:
    """Load a stored ROI and reject any mask/reference grid mismatch."""
    path = Path(metadata_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if Path(data["mask_file"]).name != data["mask_file"]:
        raise ValueError("ROI metadata contains an invalid mask filename")
    mask = sitk.ReadImage(str(path.parent / data["mask_file"]))
    roi = ROI(
        roi_id=_safe_id(data["roi_id"]), mask=mask, source=ROISource(data["source"]),
        creation_method=data["creation_method"], protocol_id=data.get("protocol_id"),
        review_status=ROIReviewStatus(data["review_status"]),
        coordinate_system=CoordinateSystem(data["coordinate_system"]),
        created_at=datetime.fromisoformat(data["created_at"]),
    )
    if tuple(data["dimensions_xyz"]) != roi.dimensions_xyz:
        raise ValueError("Stored ROI dimensions do not match mask file")
    import numpy as np

    for name, actual in (("spacing_xyz_mm", roi.spacing_xyz_mm),
                         ("origin_mm", roi.origin_mm), ("direction", roi.direction)):
        recorded = np.asarray(data.get(name), dtype=float)
        if recorded.shape != np.asarray(actual).shape or not np.allclose(recorded, actual, rtol=0, atol=1e-7):
            raise ValueError("Stored ROI physical geometry does not match mask file")
    require_valid_roi(roi, reference_image)
    return roi
