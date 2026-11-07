"""Independent audit regressions using synthetic images only."""

import numpy as np
import pydicom
import pytest
import SimpleITK as sitk
from pydicom.uid import generate_uid

from cardiofat.dicom.loader import DicomLoadError, load_series
from cardiofat.dicom.series_discovery import DicomSeries
from cardiofat.dicom.validation import ValidationResult, validate_series
from cardiofat.segmentation.volume import measure_mask_volume
from tests.fixtures.dicom_factory import write_slice


def test_lateral_slice_shift_is_rejected_even_with_supplied_valid_report(tmp_path):
    study, uid = generate_uid(), generate_uid()
    paths = [write_slice(tmp_path / str(i), study_uid=study, series_uid=uid, z=i)
             for i in range(3)]
    ds = pydicom.dcmread(paths[1])
    ds.ImagePositionPatient = [0.5, 0, 1]
    ds.save_as(paths[1], enforce_file_format=True)
    series = DicomSeries(study, uid, paths)
    assert "UNSUPPORTED_IN_PLANE_SHIFT" in {i.code for i in validate_series(series).issues}
    with pytest.raises(DicomLoadError, match="UNSUPPORTED_IN_PLANE_SHIFT"):
        load_series(series, validation_result=ValidationResult(()))


@pytest.mark.parametrize("value", [2, -1, float("nan"), float("inf")])
def test_nonbinary_or_nonfinite_mask_cannot_be_measured(value):
    image = sitk.GetImageFromArray(np.zeros((2, 3, 4), dtype=np.float32))
    image.SetSpacing((0.5, 0.8, 3))
    values = np.zeros((2, 3, 4), dtype=np.float32)
    values[0, 0, 0] = value
    mask = sitk.GetImageFromArray(values)
    mask.CopyInformation(image)
    result = measure_mask_volume(mask, image)
    assert result.status == "INVALID_MASK"
    assert result.volume_ml is None


@pytest.mark.parametrize("missing", [True, False])
def test_direct_loader_rejects_missing_or_duplicate_sop_uid(tmp_path, missing):
    study, uid = generate_uid(), generate_uid()
    paths = [write_slice(tmp_path / str(i), study_uid=study, series_uid=uid, z=i)
             for i in range(2)]
    ds = pydicom.dcmread(paths[1])
    if missing:
        del ds.SOPInstanceUID
    else:
        ds.SOPInstanceUID = pydicom.dcmread(paths[0]).SOPInstanceUID
    ds.save_as(paths[1], enforce_file_format=True)
    with pytest.raises(DicomLoadError, match="MISSING_INSTANCE_UID|DUPLICATE_SOP_INSTANCE_UID"):
        load_series(DicomSeries(study, uid, paths))
