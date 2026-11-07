from pydicom.uid import generate_uid

from cardiofat.dicom.series_discovery import discover_series
from tests.fixtures.dicom_factory import write_slice


def test_single_series_and_non_dicom_filtering(tmp_path):
    study, series = generate_uid(), generate_uid()
    write_slice(tmp_path / "z2.dcm", study_uid=study, series_uid=series, z=2)
    write_slice(tmp_path / "z1.dcm", study_uid=study, series_uid=series, z=1)
    (tmp_path / "notes.txt").write_text("not DICOM")
    result = discover_series(tmp_path)
    assert len(result.series) == 1
    assert len(result.series[0].files) == 2
    assert result.non_dicom_files == 1


def test_multiple_series_are_grouped_separately(tmp_path):
    study = generate_uid()
    write_slice(tmp_path / "one.dcm", study_uid=study, series_uid=generate_uid())
    write_slice(tmp_path / "two.dcm", study_uid=study, series_uid=generate_uid())
    assert len(discover_series(tmp_path).series) == 2


def test_duplicate_sop_instance_uid_is_reported_and_excluded(tmp_path):
    study, series, sop = generate_uid(), generate_uid(), generate_uid()
    write_slice(tmp_path / "one.dcm", study_uid=study, series_uid=series, sop_uid=sop)
    write_slice(tmp_path / "duplicate.dcm", study_uid=study, series_uid=series, sop_uid=sop)
    result = discover_series(tmp_path)
    assert len(result.series[0].files) == 1
    assert any(issue.code == "DUPLICATE_SOP_INSTANCE_UID" for issue in result.issues)
