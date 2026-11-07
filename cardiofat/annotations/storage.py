"""Non-overwriting MetaImage and JSON import/export for annotation revisions."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import SimpleITK as sitk

from .models import Annotation, AnnotationStatus, GeometryStatus
from .validation import validate_annotation


def _metadata(annotation: Annotation, mask_name: str) -> dict[str, object]:
    return {
        "format": "cardiofat-annotation-v1",
        "annotation_id": annotation.annotation_id,
        "case_id": annotation.case_id,
        "study_reference": annotation.study_reference,
        "series_reference": annotation.series_reference,
        "version": annotation.version,
        "parent_version": annotation.parent_version,
        "status": annotation.status.value,
        "reviewer_role": annotation.reviewer_role,
        "reviewer_pseudonym": annotation.reviewer_pseudonym,
        "protocol_version": annotation.protocol_version,
        "geometry_status": annotation.geometry_status.value,
        "clinical_validation_status": "NOT_VALIDATED",
        "created_at": annotation.created_at.isoformat(),
        "modified_at": annotation.modified_at.isoformat(),
        "dimensions_xyz": list(annotation.mask.GetSize()),
        "spacing_xyz_mm": list(annotation.mask.GetSpacing()),
        "origin_mm": list(annotation.mask.GetOrigin()),
        "direction": list(annotation.mask.GetDirection()),
        "coordinate_system": "LPS",
        "mask_file": mask_name,
    }


def export_annotation(
    annotation: Annotation, directory: str | Path, *, source_ct: sitk.Image
) -> tuple[Path, Path]:
    """Export one validated revision as `.mha` plus JSON; refuse overwrite."""
    report = validate_annotation(annotation, source_ct)
    if not report.valid:
        raise ValueError("Annotation validation failed: " + "; ".join(report.errors))
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    stem = f"{annotation.annotation_id}_v{annotation.version:04d}"
    mask_path, metadata_path = target / f"{stem}.mha", target / f"{stem}.json"
    if mask_path.exists() or metadata_path.exists():
        raise FileExistsError("Annotation revision already exists; refusing to overwrite")
    sitk.WriteImage(annotation.mask, str(mask_path), useCompression=True)
    metadata_path.write_text(json.dumps(_metadata(annotation, mask_path.name), indent=2), encoding="utf-8")
    return mask_path, metadata_path


def import_annotation(
    mask_path: str | Path, metadata_path: str | Path, *, source_ct: sitk.Image
) -> Annotation:
    """Load the documented format and reject unsafe paths or grid mismatch."""
    metadata_file = Path(metadata_path)
    data = json.loads(metadata_file.read_text(encoding="utf-8"))
    if data.get("format") != "cardiofat-annotation-v1":
        raise ValueError("Unsupported annotation metadata format")
    mask_name = data.get("mask_file")
    if not isinstance(mask_name, str) or Path(mask_name).name != mask_name:
        raise ValueError("Annotation metadata contains an invalid mask filename")
    supplied_mask = Path(mask_path)
    if supplied_mask.name != mask_name or supplied_mask.resolve().parent != metadata_file.resolve().parent:
        raise ValueError("Mask and metadata must be a colocated annotation export")
    mask = sitk.ReadImage(str(supplied_mask))
    if tuple(data.get("dimensions_xyz", ())) != tuple(mask.GetSize()):
        raise ValueError("Stored dimensions do not match mask file")
    for key, actual in (
        ("spacing_xyz_mm", mask.GetSpacing()), ("origin_mm", mask.GetOrigin()),
        ("direction", mask.GetDirection()),
    ):
        recorded = data.get(key)
        if not isinstance(recorded, list) or len(recorded) != len(actual):
            raise ValueError(f"Stored {key} metadata is invalid")
        if any(abs(float(left) - float(right)) > 1e-7 for left, right in zip(recorded, actual, strict=True)):
            raise ValueError(f"Stored {key} does not match mask file")
    if data.get("clinical_validation_status") != "NOT_VALIDATED":
        raise ValueError("Import cannot certify clinical validation")
    annotation = Annotation(
        annotation_id=data["annotation_id"], case_id=data["case_id"],
        study_reference=data["study_reference"], series_reference=data["series_reference"],
        version=int(data["version"]), parent_version=data.get("parent_version"), mask=mask,
        status=AnnotationStatus(data["status"]), reviewer_role=data.get("reviewer_role"),
        reviewer_pseudonym=data.get("reviewer_pseudonym"),
        protocol_version=data["protocol_version"],
        geometry_status=GeometryStatus(data["geometry_status"]),
        created_at=datetime.fromisoformat(data["created_at"]),
        modified_at=datetime.fromisoformat(data["modified_at"]),
    )
    report = validate_annotation(annotation, source_ct)
    if not report.valid:
        raise ValueError("Imported annotation validation failed: " + "; ".join(report.errors))
    return replace(annotation, geometry_status=report.geometry_status)


def create_revision(
    previous: Annotation, new_mask: sitk.Image, *, source_ct: sitk.Image,
    status: AnnotationStatus = AnnotationStatus.DRAFT,
) -> Annotation:
    """Create a new immutable revision record from a prior revision."""
    candidate = replace(
        previous, version=previous.version + 1, parent_version=previous.version,
        mask=new_mask, status=status, geometry_status=GeometryStatus.NOT_CHECKED,
        created_at=previous.created_at,
        modified_at=datetime.now(UTC),
    )
    report = validate_annotation(candidate, source_ct)
    if not report.valid:
        raise ValueError("New annotation revision is invalid: " + "; ".join(report.errors))
    return replace(candidate, geometry_status=report.geometry_status)
