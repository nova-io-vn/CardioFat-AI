import numpy as np
from PIL import Image

from cardiofat.dataset.correspondence import assess_filename_correspondence
from cardiofat.dataset.dicom_inspector import inspect_dicom_directory
from tests.fixtures.dicom_factory import write_slice


def test_unique_filename_and_pixel_equality_are_only_file_level_evidence(tmp_path):
    droot, broot = tmp_path / "dicom", tmp_path / "bmp"
    droot.mkdir()
    broot.mkdir()
    pixels = np.array([[0, 1], [2, 3]], dtype=np.int16)
    write_slice(droot / "synthetic_001.dcm", z=0, pixels=pixels)
    Image.fromarray(pixels.astype(np.uint8), mode="L").save(broot / "synthetic_001.bmp")
    result = assess_filename_correspondence(droot, broot)
    assert result.unique_stem_matches == 1
    assert result.dimension_matches == 1
    assert result.exact_pixel_matches == 1
    assert result.confidence == "UNKNOWN"


def test_dimension_only_match_is_not_assumed_when_stems_differ(tmp_path):
    droot, broot = tmp_path / "dicom", tmp_path / "bmp"
    droot.mkdir()
    broot.mkdir()
    write_slice(droot / "one.dcm", z=0)
    Image.new("L", (2, 2)).save(broot / "different.bmp")
    result = assess_filename_correspondence(droot, broot)
    assert result.unique_stem_matches == 0
    assert result.confidence == "UNKNOWN"


def test_ambiguous_filename_matches_are_not_counted_as_unique(tmp_path):
    droot, broot = tmp_path / "dicom", tmp_path / "bmp"
    (droot / "case-a").mkdir(parents=True)
    (droot / "case-b").mkdir(parents=True)
    broot.mkdir()
    write_slice(droot / "case-a" / "slice.dcm", z=0)
    write_slice(droot / "case-b" / "slice.dcm", z=1)
    Image.new("L", (2, 2)).save(broot / "slice.bmp")
    result = assess_filename_correspondence(droot, broot)
    assert result.unique_stem_matches == 0
    assert result.ambiguous_stem_matches >= 1


def test_dicom_inspection_does_not_return_patient_identifiers(tmp_path):
    path = write_slice(tmp_path / "SyntheticPatientName.dcm", z=0)
    # Use pydicom to add synthetic direct identifiers to the test instance.
    import pydicom

    source = pydicom.dcmread(path)
    source.PatientName = "Synthetic^Identifier"
    source.PatientID = "TEST-ONLY-001"
    source.PatientBirthDate = "19000101"
    source.save_as(path, enforce_file_format=True)
    report = inspect_dicom_directory(tmp_path)
    text = repr(report)
    assert "Synthetic^Identifier" not in text
    assert "TEST-ONLY-001" not in text
    assert "19000101" not in text
    assert report.patient_name_tag_present == 1
    assert report.patient_id_tag_present == 1


def test_dicom_inspection_counts_invalid_uid_fields_without_exposing_them(tmp_path):
    path = write_slice(tmp_path / "synthetic.dcm", series_uid="1.2.3.4")
    content = path.read_bytes()
    path.write_bytes(content.replace(b"1.2.3.4", b"1.2,3.4", 1))
    result = inspect_dicom_directory(tmp_path)
    counts = dict(result.issue_counts)
    assert result.readable_headers == 1
    assert result.excluded_from_series_grouping == 1
    assert counts["INVALID_UID_FIELDS"] == 1
    assert counts["INVALID_INSTANCE_UID"] == 1
