"""Gated nnU-Net raw-data export with explicit patient partitions."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import SimpleITK as sitk

from cardiofat.annotations.models import validate_token
from cardiofat.roi.validation import geometries_match, has_valid_geometry


@dataclass(frozen=True)
class TrainingCase:
    case_id: str
    patient_group: str
    partition: str
    hu_image: sitk.Image
    mask: sitk.Image
    protocol_version: str
    mapping_evidence: str
    permission_confirmed: bool = False
    expert_review_confirmed: bool = False
    complete_annotation: bool = False
    hu_status: str = "UNKNOWN"
    ignore_label: int | None = None


def validate_training_cases(cases: list[TrainingCase]) -> None:
    """Fail closed before writing anything; never invent splits or approvals."""
    if not cases:
        raise ValueError("No training cases supplied")
    ids: set[str] = set()
    groups: dict[str, str] = {}
    if len({case.ignore_label for case in cases}) != 1:
        raise ValueError("All cases must use the same explicit ignore-label policy")
    for case in cases:
        validate_token(case.case_id, "case_id")
        validate_token(case.patient_group, "patient_group")
        validate_token(case.protocol_version, "protocol_version")
        validate_token(case.mapping_evidence, "mapping_evidence")
        if case.case_id in ids:
            raise ValueError("Duplicate case ID")
        ids.add(case.case_id)
        if case.partition not in {"training", "validation", "test"}:
            raise ValueError("An explicit training/validation/test assignment is required")
        if groups.setdefault(case.patient_group, case.partition) != case.partition:
            raise ValueError("Patient-level split leakage detected")
        if not all(value is True for value in (case.permission_confirmed, case.expert_review_confirmed)):
            raise ValueError("Permission and expert review are required")
        if case.complete_annotation is not True and not (
            case.complete_annotation is False and case.ignore_label == 2
        ):
            raise ValueError("Incomplete annotation requires explicit ignore label 2")
        if not case.mapping_evidence.strip() or case.protocol_version in {"", "UNVERIFIED"}:
            raise ValueError("Mapping evidence and protocol version are required")
        if case.hu_status != "RESCALE_APPLIED_ONCE_BY_PHASE1":
            raise ValueError("Input HU conversion provenance is required")
        if not (has_valid_geometry(case.hu_image) and has_valid_geometry(case.mask)
                and geometries_match(case.hu_image, case.mask)):
            raise ValueError("Image and mask must share a validated physical grid")
        if case.hu_image.GetNumberOfComponentsPerPixel() != 1 or case.mask.GetNumberOfComponentsPerPixel() != 1:
            raise ValueError("Scalar images and masks are required")
        if not np.isfinite(sitk.GetArrayViewFromImage(case.hu_image)).all():
            raise ValueError("HU input contains nonfinite values")
        if case.ignore_label not in {None, 2}:
            raise ValueError("Only explicit ignore label 2 is supported")
        labels = sitk.GetArrayViewFromImage(case.mask)
        if not np.isin(labels, (0, 1) if case.ignore_label is None else (0, 1, 2)).all():
            raise ValueError("Training labels must be binary EAT or use explicit ignore label 2")
        if not np.any(labels != case.ignore_label):
            raise ValueError("An entirely ignored annotation cannot be used")
    if not any(case.partition == "training" for case in cases):
        raise ValueError("At least one training case is required")


def _clean_image(image: sitk.Image) -> sitk.Image:
    result = sitk.GetImageFromArray(sitk.GetArrayFromImage(image))
    result.CopyInformation(image)
    return result


def export_nnunet_dataset(cases: list[TrainingCase], destination: Path) -> Path:
    """Write a new local dataset; separate independent labels from development data.

    No resizing, rescaling, split allocation, upload or model execution occurs.
    Explicit validation partition becomes a fixed nnU-Net development fold.
    """
    validate_training_cases(cases)
    target = Path(destination)
    if target.exists():
        raise FileExistsError("Dataset export already exists; use a new version directory")
    target.mkdir(parents=True)
    for name in ("imagesTr", "labelsTr", "imagesTs", "referenceTs"):
        (target / name).mkdir()
    records = []
    for case in cases:
        test = case.partition == "test"
        image_path = target / ("imagesTs" if test else "imagesTr") / f"{case.case_id}_0000.nii.gz"
        mask_path = target / ("referenceTs" if test else "labelsTr") / f"{case.case_id}.nii.gz"
        for image, path in ((case.hu_image, image_path), (case.mask, mask_path)):
            sitk.WriteImage(_clean_image(image), str(path))
            restored = sitk.ReadImage(str(path))
            if not geometries_match(restored, image, tolerance=1e-4):
                raise ValueError("Export read-back physical geometry mismatch; export is incomplete")
            if not np.array_equal(sitk.GetArrayViewFromImage(restored), sitk.GetArrayViewFromImage(image)):
                raise ValueError("Export read-back voxel mismatch; export is incomplete")
        records.append({"case_id": case.case_id, "patient_group": case.patient_group,
                        "partition": case.partition, "protocol_version": case.protocol_version,
                        "mapping_evidence": case.mapping_evidence,
                        "ignore_label": case.ignore_label,
                        "complete_annotation": case.complete_annotation,
                        "ignored_voxel_count": int(np.count_nonzero(sitk.GetArrayViewFromImage(case.mask) == 2))
                        if case.ignore_label == 2 else 0,
                        "full_volume_reference_eligible": case.ignore_label is None,
                        "image_sha256": hashlib.sha256(image_path.read_bytes()).hexdigest(),
                        "mask_sha256": hashlib.sha256(mask_path.read_bytes()).hexdigest()})
    payload = {"channel_names": {"0": "CT"}, "labels": {"background": 0, "EAT": 1},
               "numTraining": sum(c.partition != "test" for c in cases), "file_ending": ".nii.gz",
               "overwrite_image_reader_writer": "SimpleITKIO"}
    if cases[0].ignore_label == 2:
        payload["labels"]["ignore"] = 2
    (target / "dataset.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (target / "provenance.json").write_text(json.dumps({"format": "cardiofat-training-v1", "cases": records,
        "clinical_status": "NOT_VALIDATED", "rescale_applied_on_export": False}, indent=2), encoding="utf-8")
    if any(c.partition == "validation" for c in cases):
        splits = [{"train": [c.case_id for c in cases if c.partition == "training"],
                   "val": [c.case_id for c in cases if c.partition == "validation"]}]
        (target / "splits_final.json").write_text(json.dumps(splits, indent=2), encoding="utf-8")
    return target
