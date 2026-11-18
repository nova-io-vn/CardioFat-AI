"""Explicit derived UID normalization without changing stored pixels/geometry."""

import hashlib
import hmac
import json
import secrets
from pathlib import Path

import numpy as np
from pydicom.dataset import FileDataset, FileMetaDataset

from cardiofat.utils.dicom_io import read_dicom, suppress_dicom_warnings

FIELDS = (
    "SOPClassUID", "Modality", "Rows", "Columns", "PixelSpacing", "ImagePositionPatient",
    "ImageOrientationPatient", "SliceThickness", "SpacingBetweenSlices", "RescaleSlope",
    "RescaleIntercept", "RescaleType", "BitsAllocated", "BitsStored", "HighBit",
    "PixelRepresentation", "SamplesPerPixel", "PhotometricInterpretation", "NumberOfFrames",
    "PlanarConfiguration", "PixelPaddingValue", "PixelPaddingRangeLimit", "PixelData",
)


def normalize_technical_copies(source: Path, destination: Path) -> dict:
    """Write a new private derivative with source-grouped, valid internal UIDs.

    Grouping requires nonempty source PatientID/StudyUID/SeriesUID/SOPUID.
    These copies are research intermediates, not replacements for clinical DICOM.
    Raw identifiers and filenames never enter the returned public summary.
    """
    if destination.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError("Store medical derivatives outside the repository")
    if destination.resolve().is_relative_to(source.resolve()):
        raise ValueError("Do not write derivatives into original source data")
    if destination.exists():
        raise FileExistsError("Technical DICOM revision already exists")
    destination.mkdir(parents=True)
    salt = secrets.token_bytes(32)
    (destination / "private-key.bin").write_bytes(salt)

    def token(*parts: str) -> str:
        return hmac.new(salt, json.dumps(parts).encode(), "sha256").hexdigest()

    records, groups, sops = [], set(), set()
    paths = sorted(p for p in source.rglob("*") if p.is_file())
    with suppress_dicom_warnings():
        for path in paths:
            src = read_dicom(path)
            identifiers = tuple(str(getattr(src, k, "")).strip() for k in
                                ("PatientID", "StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID"))
            if not all(identifiers):
                raise ValueError("Missing source grouping/instance evidence; normalization refused")
            if identifiers in sops:
                raise ValueError("Duplicate source identity; normalization refused")
            sops.add(identifiers)
            groups.add(identifiers[:3])
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            if "SOPClassUID" not in src or "PixelData" not in src:
                raise ValueError("Unsupported source image")
            meta = FileMetaDataset()
            meta.TransferSyntaxUID = src.file_meta.TransferSyntaxUID
            meta.MediaStorageSOPClassUID = src.SOPClassUID
            def uid(value: str) -> str:
                return "2.25." + str(int(value[:32], 16))
            study_uid = uid(token("study", *identifiers[:2]))
            series_uid = uid(token("series", *identifiers[:3]))
            sop_uid = uid(token("instance", *identifiers))
            meta.MediaStorageSOPInstanceUID = sop_uid
            target = destination / "dicom" / path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            derived = FileDataset(str(target), {}, file_meta=meta, preamble=b"\0" * 128)
            for name in FIELDS:
                if name in src:
                    derived.add(src.data_element(name))
            derived.StudyInstanceUID, derived.SeriesInstanceUID, derived.SOPInstanceUID = study_uid, series_uid, sop_uid
            derived.PatientID = "patient-" + token("patient", identifiers[0])[:24]
            derived.save_as(target, enforce_file_format=True)
            reread = read_dicom(target)
            if bytes(reread.PixelData) != bytes(src.PixelData) or not np.array_equal(reread.pixel_array, src.pixel_array):
                raise ValueError("Derived stored pixels failed exact read-back")
            for field in ("ImagePositionPatient", "ImageOrientationPatient", "PixelSpacing", "RescaleSlope", "RescaleIntercept"):
                if str(getattr(src, field, None)) != str(getattr(reread, field, None)):
                    raise ValueError("Derived geometry/HU metadata changed")
            if hashlib.sha256(path.read_bytes()).hexdigest() != before:
                raise ValueError("Original source hash changed during inspection")
            records.append({"source_path": str(path.resolve()), "derived_path": str(target.resolve()),
                            "source_sha256": before, "derived_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                            "source_group_fingerprint": token("source-group", *identifiers[:3]),
                            "source_sop_fingerprint": token("source-sop", *identifiers),
                            "uid_policy": "DERIVED_INTERNAL_UIDS; SOURCE_GROUPS_PRESERVED",
                            "pixels_geometry_hu_preserved": True})
    manifest = {"format": "cardiofat-technical-dicom-v1", "records": records}
    (destination / "PRIVATE_SOURCE_MAP.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {"files": len(records), "source_groups": len(groups), "originals_modified": False,
            "stored_pixels_geometry_hu_preserved": True, "clinical_dicom_replacement": False}
