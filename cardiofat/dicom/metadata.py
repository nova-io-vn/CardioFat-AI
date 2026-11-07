"""Privacy-conscious extraction of technical DICOM metadata."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Any

from pydicom.dataset import Dataset

from cardiofat.utils.dicom_io import suppress_dicom_warnings

_UID_PATTERN = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*))*\Z")


def is_valid_uid(value: Any) -> bool:
    """Return whether a DICOM UID has valid numeric-dot syntax and length."""
    candidate = str(value)
    return len(candidate) <= 64 and bool(_UID_PATTERN.fullmatch(candidate))


def _uid(value: Any) -> str:
    candidate = str(value)
    if not is_valid_uid(candidate):
        raise ValueError
    return candidate


class FieldStatus(str, Enum):
    VALID = "VALID"
    MISSING = "MISSING"
    INVALID = "INVALID"
    UNSUPPORTED = "UNSUPPORTED"


@dataclass(frozen=True)
class MetadataField:
    """A metadata value with explicit availability/validity state."""

    value: Any | None
    status: FieldStatus
    detail: str | None = None


@dataclass(frozen=True)
class DicomMetadata:
    """Technical DICOM fields only; patient-identifying tags are excluded."""

    modality: MetadataField
    study_instance_uid: MetadataField
    series_instance_uid: MetadataField
    sop_instance_uid: MetadataField
    rows: MetadataField
    columns: MetadataField
    pixel_spacing: MetadataField
    image_position_patient: MetadataField
    image_orientation_patient: MetadataField
    slice_thickness: MetadataField
    spacing_between_slices: MetadataField
    rescale_slope: MetadataField
    rescale_intercept: MetadataField
    bits_allocated: MetadataField
    bits_stored: MetadataField
    pixel_representation: MetadataField
    photometric_interpretation: MetadataField
    number_of_frames: MetadataField
    transfer_syntax_uid: MetadataField


def _field(ds: Dataset, keyword: str, parser=lambda value: value) -> MetadataField:
    if keyword not in ds:
        return MetadataField(None, FieldStatus.MISSING)
    try:
        value = parser(getattr(ds, keyword))
    except (TypeError, ValueError, OverflowError):
        return MetadataField(None, FieldStatus.INVALID, "Unable to parse value")
    if value is None:
        return MetadataField(None, FieldStatus.MISSING)
    return MetadataField(value, FieldStatus.VALID)


def _positive_int(value: Any) -> int:
    result = int(value)
    if result <= 0:
        raise ValueError
    return result


def _float_tuple(length: int):
    def parse(value: Any) -> tuple[float, ...]:
        result = tuple(float(item) for item in value)
        if len(result) != length:
            raise ValueError
        return result
    return parse


def _positive_float(value: Any) -> float:
    result = float(value)
    if result <= 0:
        raise ValueError
    return result


def _finite_float(value: Any) -> float:
    result = float(value)
    if not (-float("inf") < result < float("inf")):
        raise ValueError
    return result


def _frames(ds: Dataset) -> MetadataField:
    field = _field(ds, "NumberOfFrames", _positive_int)
    if field.status is FieldStatus.VALID and field.value > 1:
        return MetadataField(field.value, FieldStatus.UNSUPPORTED,
                             "Multi-frame pixel data is not supported by this loader")
    return field


def extract_metadata(ds: Dataset) -> DicomMetadata:
    """Extract technical metadata without including patient identifiers."""
    with suppress_dicom_warnings():
        return _extract_metadata(ds)


def _extract_metadata(ds: Dataset) -> DicomMetadata:
    transfer_syntax = getattr(getattr(ds, "file_meta", None), "TransferSyntaxUID", None)
    ts_field = (MetadataField(str(transfer_syntax), FieldStatus.VALID)
                if transfer_syntax else MetadataField(None, FieldStatus.MISSING))
    return DicomMetadata(
        modality=_field(ds, "Modality", str),
        study_instance_uid=_field(ds, "StudyInstanceUID", _uid),
        series_instance_uid=_field(ds, "SeriesInstanceUID", _uid),
        sop_instance_uid=_field(ds, "SOPInstanceUID", _uid),
        rows=_field(ds, "Rows", _positive_int),
        columns=_field(ds, "Columns", _positive_int),
        pixel_spacing=_field(ds, "PixelSpacing", _float_tuple(2)),
        image_position_patient=_field(ds, "ImagePositionPatient", _float_tuple(3)),
        image_orientation_patient=_field(ds, "ImageOrientationPatient", _float_tuple(6)),
        slice_thickness=_field(ds, "SliceThickness", _positive_float),
        spacing_between_slices=_field(ds, "SpacingBetweenSlices", _finite_float),
        rescale_slope=_field(ds, "RescaleSlope", _finite_float),
        rescale_intercept=_field(ds, "RescaleIntercept", _finite_float),
        bits_allocated=_field(ds, "BitsAllocated", _positive_int),
        bits_stored=_field(ds, "BitsStored", _positive_int),
        pixel_representation=_field(ds, "PixelRepresentation", int),
        photometric_interpretation=_field(ds, "PhotometricInterpretation", str),
        number_of_frames=_frames(ds),
        transfer_syntax_uid=ts_field,
    )
