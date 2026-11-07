import numpy as np
from pydicom.uid import generate_uid

from cardiofat.dicom.loader import DicomLoadError, load_series
from cardiofat.dicom.series_discovery import DicomSeries
from cardiofat.dicom.validation import IssueLevel, validate_series
from tests.fixtures.dicom_factory import write_slice


def _series(tmp_path, specs):
    study, series = generate_uid(), generate_uid()
    paths = []
    for index, spec in enumerate(specs):
        paths.append(write_slice(tmp_path / f"{index}.dcm", study_uid=study,
                                 series_uid=series, **spec))
    return DicomSeries(study, series, paths)


def test_loader_sorts_physically_and_preserves_geometry_and_hu(tmp_path):
    series = _series(tmp_path, [
        {"z": 2, "pixels": np.full((2, 2), 4, dtype=np.int16), "slope": 2, "intercept": -5},
        {"z": 0, "pixels": np.full((2, 2), 3, dtype=np.int16), "slope": 3, "intercept": -7},
        {"z": 1, "pixels": np.full((2, 2), 2, dtype=np.int16), "slope": 1, "intercept": -2},
    ])
    result = load_series(series)
    np.testing.assert_array_equal(result.hu_array_zyx[:, 0, 0], [2, 0, 3])
    assert result.image.GetSpacing() == (0.7, 0.8, 1.0)
    assert result.image.GetOrigin() == (0.0, 0.0, 0.0)
    assert result.image.GetDirection() == (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
    assert result.rescale_applied


def test_inconsistent_orientation_is_error(tmp_path):
    series = _series(tmp_path, [{"z": 0}, {"z": 1, "orientation": (0, 1, 0, -1, 0, 0)}])
    result = validate_series(series)
    assert any(issue.code == "INCONSISTENT_ORIENTATION" and issue.level is IssueLevel.ERROR
               for issue in result.issues)


def test_duplicate_physical_positions_are_error(tmp_path):
    series = _series(tmp_path, [{"z": 0}, {"z": 0}])
    result = validate_series(series)
    assert any(issue.code == "DUPLICATE_SLICE_POSITION" for issue in result.issues)
    try:
        load_series(series)
    except DicomLoadError:
        pass
    else:
        raise AssertionError("Duplicate physical positions must not load")


def test_invalid_pixel_spacing_is_error(tmp_path):
    series = _series(tmp_path, [{"z": 0, "spacing": (0, 1)}, {"z": 1, "spacing": (0, 1)}])
    result = validate_series(series)
    assert not result.is_valid
    assert any(issue.code == "INVALID_PIXEL_SPACING" for issue in result.issues)


def test_irregular_spacing_and_possible_missing_slice_are_reported(tmp_path):
    series = _series(tmp_path, [{"z": 0}, {"z": 1}, {"z": 4}])
    codes = {issue.code for issue in validate_series(series).issues}
    assert "IRREGULAR_SLICE_SPACING" in codes
    assert "POSSIBLE_MISSING_SLICE" in codes


def test_missing_rescale_metadata_is_warning_and_load_fails(tmp_path):
    series = _series(tmp_path, [
        {"z": 0, "slope": None, "intercept": None},
        {"z": 1, "slope": None, "intercept": None},
    ])
    result = validate_series(series)
    assert any(issue.code in {"MISSING_RESCALESLOPE", "MISSING_RESCALEINTERCEPT"}
               and issue.level is IssueLevel.WARNING for issue in result.issues)
    try:
        load_series(series)
    except DicomLoadError as exc:
        assert "RescaleSlope" in str(exc)
    else:
        raise AssertionError("HU conversion without rescale metadata must fail")


def test_unsupported_multiframe_input_is_reported(tmp_path):
    series = _series(tmp_path, [{"z": 0, "number_of_frames": 2}])
    result = validate_series(series)
    assert any(issue.code == "UNSUPPORTED_MULTIFRAME" for issue in result.issues)
    try:
        load_series(series)
    except DicomLoadError:
        pass
    else:
        raise AssertionError("Multi-frame series must be rejected")


def test_unsupported_pixel_representation_is_reported(tmp_path):
    series = _series(tmp_path, [{"z": 0}, {"z": 1}])
    import pydicom

    for path in series.files:
        ds = pydicom.dcmread(path)
        ds.PixelRepresentation = 2
        ds.save_as(path, enforce_file_format=True)
    codes = {issue.code for issue in validate_series(series).issues}
    assert "UNSUPPORTED_PIXEL_FORMAT" in codes
