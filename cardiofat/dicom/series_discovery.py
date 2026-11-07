"""Read-only DICOM discovery and grouping by Study/Series Instance UID."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from pydicom.errors import InvalidDicomError

from cardiofat.utils.dicom_io import read_dicom

from .metadata import FieldStatus, extract_metadata, is_valid_uid


@dataclass(frozen=True)
class DiscoveryIssue:
    code: str
    severity: str
    message: str


@dataclass
class DicomSeries:
    study_instance_uid: str
    series_instance_uid: str
    files: list[Path] = field(default_factory=list, repr=False)
    duplicate_sop_instance_uids: list[str] = field(default_factory=list)


@dataclass
class DiscoveryResult:
    series: list[DicomSeries]
    issues: list[DiscoveryIssue]
    non_dicom_files: int = 0


def discover_series(directory: str | Path, *, recursive: bool = True) -> DiscoveryResult:
    """Discover readable DICOM instances; messages never include file/tag PHI."""
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError("DICOM input directory does not exist or is not a directory")
    files = sorted(p for p in root.rglob("*") if p.is_file()) if recursive else sorted(
        p for p in root.iterdir() if p.is_file()
    )
    groups: dict[tuple[str, str], DicomSeries] = {}
    sop_owner: dict[str, tuple[str, str]] = {}
    issues: list[DiscoveryIssue] = []
    skipped = 0

    for path in files:
        try:
            ds = read_dicom(path, stop_before_pixels=True, force=False)
        except (InvalidDicomError, OSError, EOFError, ValueError):
            skipped += 1
            continue
        metadata = extract_metadata(ds)
        uid_fields = (metadata.study_instance_uid, metadata.series_instance_uid, metadata.sop_instance_uid)
        if any(item.status is FieldStatus.MISSING for item in uid_fields):
            issues.append(DiscoveryIssue(
                "MISSING_INSTANCE_UID", "ERROR",
                "Readable DICOM instance is missing a required Study, Series, or SOP Instance UID; instance excluded.",
            ))
            continue
        if any(item.status is FieldStatus.INVALID for item in uid_fields) or not all(
            is_valid_uid(item.value) for item in uid_fields
        ):
            issues.append(DiscoveryIssue(
                "INVALID_INSTANCE_UID", "ERROR",
                "A DICOM instance contains an invalid Study, Series, or SOP Instance UID; instance excluded.",
            ))
            continue
        study, series, sop = (item.value for item in uid_fields)
        key = (study, series)
        if sop in sop_owner:
            original = sop_owner[sop]
            issues.append(DiscoveryIssue(
                "DUPLICATE_SOP_INSTANCE_UID", "ERROR",
                "Duplicate SOP Instance UID detected; duplicate instance excluded.",
            ))
            if original == key:
                groups[key].duplicate_sop_instance_uids.append(sop)
            continue
        sop_owner[sop] = key
        groups.setdefault(key, DicomSeries(study, series)).files.append(path)

    if skipped:
        issues.append(DiscoveryIssue(
            "NON_DICOM_FILES_SKIPPED", "INFO",
            f"Skipped {skipped} unreadable or non-DICOM file(s).",
        ))
    return DiscoveryResult(
        series=sorted(groups.values(), key=lambda item: (item.study_instance_uid, item.series_instance_uid)),
        issues=issues,
        non_dicom_files=skipped,
    )
