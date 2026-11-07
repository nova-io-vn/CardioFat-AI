import warnings

from pydicom.dataset import Dataset

from cardiofat.dicom.metadata import FieldStatus, extract_metadata
from cardiofat.utils.dicom_io import read_dicom
from tests.fixtures.dicom_factory import write_slice


def test_metadata_distinguishes_missing_and_invalid_and_excludes_phi():
    ds = Dataset()
    ds.PatientName = "Synthetic^Person"
    ds.Rows = 0
    result = extract_metadata(ds)
    assert result.rows.status is FieldStatus.INVALID
    assert result.columns.status is FieldStatus.MISSING
    assert result.number_of_frames.status is FieldStatus.MISSING
    assert not hasattr(result, "patient_name")


def test_invalid_uid_is_classified_without_printing_raw_parser_warning(tmp_path):
    path = write_slice(tmp_path / "synthetic.dcm", series_uid="1.2.3.4")
    content = path.read_bytes()
    assert b"1.2.3.4" in content
    path.write_bytes(content.replace(b"1.2.3.4", b"1.2,3.4", 1))
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        loaded = read_dicom(path, stop_before_pixels=True)
    assert not captured
    assert extract_metadata(loaded).series_instance_uid.status is FieldStatus.INVALID
