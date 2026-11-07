"""Aggregated DICOM inspection using the Phase 1 discovery/validation API."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from pydicom.errors import InvalidDicomError

from cardiofat.dicom.geometry import sort_positions
from cardiofat.dicom.metadata import FieldStatus, extract_metadata
from cardiofat.dicom.series_discovery import discover_series
from cardiofat.dicom.validation import validate_series
from cardiofat.utils.dicom_io import read_dicom


@dataclass(frozen=True)
class DicomInspection:
    candidate_files: int
    readable_headers: int
    pixel_decodable_files: int
    unreadable_files: int
    studies: int
    series: int
    grouped_instances: int
    excluded_from_series_grouping: int
    duplicate_sop_instances: int
    modality_counts: tuple[tuple[str, int], ...]
    dimensions: tuple[tuple[str, int], ...]
    pixel_spacing_values: tuple[tuple[str, int], ...]
    slice_spacing_values: tuple[tuple[str, int], ...]
    orientation_count: int
    slope_values: tuple[tuple[str, int], ...]
    intercept_values: tuple[tuple[str, int], ...]
    hu_available_files: int
    geometry_valid_series: int
    geometry_invalid_series: int
    issue_counts: tuple[tuple[str, int], ...]
    patient_name_tag_present: int
    patient_id_tag_present: int
    birth_date_tag_present: int


def inspect_dicom_directory(directory: str | Path) -> DicomInspection:
    """Inspect DICOM headers/pixels while retaining only anonymized aggregates."""
    root = Path(directory)
    if not root.is_dir():
        return DicomInspection(0, 0, 0, 0, 0, 0, 0, 0, 0, (), (), (), (), 0, (), (), 0, 0, 0, (), 0, 0, 0)
    candidates = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in {".dcm", ".dicom", ".ima"})
    headers: list[tuple[Path, object]] = []
    unreadable = pixel_bad = 0
    modalities: Counter[str] = Counter()
    dims: Counter[str] = Counter()
    spacings: Counter[str] = Counter()
    z_spacings: Counter[str] = Counter()
    orientations: set[tuple[float, ...]] = set()
    slopes: Counter[str] = Counter()
    intercepts: Counter[str] = Counter()
    hu_available = name_tags = id_tags = birth_tags = 0
    valid_study_uids: set[str] = set()
    sop_seen: set[str] = set()
    duplicate_sops = 0
    issue_counts: Counter[str] = Counter()

    for path in candidates:
        try:
            ds = read_dicom(path, stop_before_pixels=True, force=False)
        except (InvalidDicomError, OSError, EOFError, ValueError):
            unreadable += 1
            issue_counts["UNREADABLE_DICOM"] += 1
            continue
        headers.append((path, ds))
        meta = extract_metadata(ds)
        issue_counts["INVALID_UID_FIELDS"] += sum(field.status is FieldStatus.INVALID for field in (
            meta.study_instance_uid, meta.series_instance_uid, meta.sop_instance_uid
        ))
        if meta.study_instance_uid.status is FieldStatus.VALID:
            valid_study_uids.add(meta.study_instance_uid.value)
        if meta.modality.status is FieldStatus.VALID:
            modalities[meta.modality.value] += 1
        if meta.rows.value and meta.columns.value:
            dims[f"{meta.rows.value}x{meta.columns.value}"] += 1
        if meta.pixel_spacing.status is FieldStatus.VALID:
            spacings["x".join(f"{v:g}" for v in meta.pixel_spacing.value)] += 1
        if meta.image_orientation_patient.status is FieldStatus.VALID:
            orientations.add(tuple(round(v, 5) for v in meta.image_orientation_patient.value))
        if meta.rescale_slope.status is FieldStatus.VALID:
            slopes[f"{meta.rescale_slope.value:g}"] += 1
        if meta.rescale_intercept.status is FieldStatus.VALID:
            intercepts[f"{meta.rescale_intercept.value:g}"] += 1
        if meta.rescale_slope.status is FieldStatus.VALID and meta.rescale_intercept.status is FieldStatus.VALID:
            hu_available += 1
        name_tags += bool(getattr(ds, "PatientName", None))
        id_tags += bool(getattr(ds, "PatientID", None))
        birth_tags += bool(getattr(ds, "PatientBirthDate", None))
        sop = str(meta.sop_instance_uid.value or "")
        if sop and sop in sop_seen:
            duplicate_sops += 1
        elif sop:
            sop_seen.add(sop)

    discovery = discover_series(root)
    issue_counts.update(issue.code for issue in discovery.issues)
    grouped_instances = sum(len(item.files) for item in discovery.series)
    valid_series = invalid_series = 0
    for series in discovery.series:
        result = validate_series(series)
        issue_counts.update(issue.code for issue in result.issues)
        if result.is_valid:
            valid_series += 1
        else:
            invalid_series += 1
        try:
            series_headers = [read_dicom(path, stop_before_pixels=True, force=False)
                              for path in series.files]
            if len(series_headers) > 1:
                orientation = tuple(float(v) for v in series_headers[0].ImageOrientationPatient)
                positions = [tuple(float(v) for v in ds.ImagePositionPatient) for ds in series_headers]
                _, projection = sort_positions(positions, orientation)
                for spacing in np.diff(projection):
                    z_spacings[f"{float(spacing):g}"] += 1
        except (InvalidDicomError, OSError, EOFError, ValueError, AttributeError):
            issue_counts["SLICE_SPACING_UNAVAILABLE"] += 1
    # Decode pixel payloads one instance at a time; no arrays are retained.
    for path, _ in headers:
        try:
            pixel_ds = read_dicom(path, force=False)
            _ = pixel_ds.pixel_array
        except (InvalidDicomError, OSError, EOFError, ValueError, AttributeError, NotImplementedError):
            pixel_bad += 1
    if pixel_bad:
        issue_counts["PIXEL_DATA_UNREADABLE"] += pixel_bad

    return DicomInspection(
        candidate_files=len(candidates), readable_headers=len(headers),
        pixel_decodable_files=len(headers) - pixel_bad, unreadable_files=unreadable,
        studies=len(valid_study_uids),
        series=len(discovery.series), grouped_instances=grouped_instances,
        excluded_from_series_grouping=max(0, len(headers) - grouped_instances),
        duplicate_sop_instances=duplicate_sops,
        modality_counts=tuple(sorted(modalities.items())),
        dimensions=tuple(dims.most_common(20)), pixel_spacing_values=tuple(spacings.most_common(20)),
        slice_spacing_values=tuple(z_spacings.most_common(20)),
        orientation_count=len(orientations), slope_values=tuple(slopes.most_common(20)),
        intercept_values=tuple(intercepts.most_common(20)), hu_available_files=hu_available,
        geometry_valid_series=valid_series, geometry_invalid_series=invalid_series,
        issue_counts=tuple(sorted(issue_counts.items())), patient_name_tag_present=name_tags,
        patient_id_tag_present=id_tags, birth_date_tag_present=birth_tags,
    )
