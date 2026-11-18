"""Full-data preparation checks using synthetic, non-patient inputs only."""

import hashlib

import numpy as np
import pydicom
import SimpleITK as sitk
from PIL import Image

from cardiofat.dataset.technical_dicom import normalize_technical_copies
from cardiofat.dataset.visual_lab_alignment import (
    find_exact_translation_fast,
    translate_plane,
)
from cardiofat.utils.dicom_io import suppress_dicom_warnings
from scripts.export_technical_hu_volumes import export_volumes
from scripts.normalize_visual_lab_all import recover
from tests.fixtures.dicom_factory import write_slice


def test_full_recovery_preserves_source_and_ignores_missing_slices_and_borders(tmp_path):
    source = tmp_path / "source"
    original = source / "Dicom-Originals" / "synthetic-case"
    fatdir = source / "FatImages" / "synthetic-case"
    gtdir = source / "GroundTruth-CombinedRange" / "synthetic-case"
    for directory in (original, fatdir, gtdir):
        directory.mkdir(parents=True)
    hashes = {}
    for z in range(3):
        hu = np.full((40, 40), -1000, dtype=np.int16)
        hu[12:20, 14:22] = -190 + np.arange(64).reshape(8, 8) + z * 3
        path = write_slice(original / f"synthetic-{z}", pixels=hu, z=z * 2, intercept=0)
        ds = pydicom.dcmread(path)
        with suppress_dicom_warnings():
            ds.PatientID = "SYNTHETIC-ONLY"
            ds.PatientName = "SYNTHETIC^DO-NOT-EXPORT"
            ds.StudyInstanceUID = "malformed-study"
            ds.SeriesInstanceUID = "malformed-series"
            ds.SOPInstanceUID = f"malformed-{z}"
            ds.save_as(path, enforce_file_format=True)
        hashes[path] = hashlib.sha256(path.read_bytes()).hexdigest()
        if z == 1:
            continue
        intensity = np.where((hu >= -200) & (hu <= -30), np.floor((hu + 200) * 1.5), 0).astype(np.uint8)
        fat = translate_plane(intensity, -3, 2)
        assert find_exact_translation_fast(hu, fat) is not None
        Image.fromarray(fat).save(fatdir / f"unrelated-fat-{z}.bmp")
        rgb = np.zeros((40, 40, 3), dtype=np.uint8)
        rgb[..., 0] = fat
        Image.fromarray(rgb).save(gtdir / f"unrelated-label-{z}.bmp")
    technical = tmp_path / "technical"
    result = normalize_technical_copies(source / "Dicom-Originals", technical)
    assert result["files"] == 3 and result["source_groups"] == 1
    hu_export = tmp_path / "all-hu"
    manifest = export_volumes(technical / "dicom", hu_export)
    assert manifest["cases"][0]["status"] == "VERIFIED"
    restored_hu = sitk.ReadImage(str(hu_export / "vl-full-001_hu.mha"))
    assert sitk.GetArrayFromImage(restored_hu)[0, 12, 14] == -190
    assert restored_hu.GetMetaDataKeys() == () or "PatientName" not in restored_hu.GetMetaDataKeys()
    for path in (technical / "dicom").rglob("*"):
        if path.is_file():
            ds = pydicom.dcmread(path)
            assert ds.StudyInstanceUID.is_valid and ds.SeriesInstanceUID.is_valid
            assert "PatientName" not in ds
            assert ds.PatientID != "SYNTHETIC-ONLY"
    output = tmp_path / "derived"
    qa = recover(source, technical / "dicom", output)
    case = qa["cases"][0]
    assert case["status"] == "RESEARCH_PARTIAL_LABELS_READY"
    assert case["matched_slices"] == 2 and case["ignored_entire_slices"] == 1
    image = sitk.ReadImage(str(output / case["case_id"] / "hu.mha"))
    mask = sitk.ReadImage(str(output / case["case_id"] / "labels_with_ignore.mha"))
    labels = sitk.GetArrayFromImage(mask)
    assert np.all(labels[1] == 2)
    assert np.all(labels[0, :3] == 2) and np.all(labels[0, :, -2:] == 2)
    assert mask.GetSpacing() == image.GetSpacing() == (0.7, 0.8, 2.0)
    assert mask.GetOrigin() == image.GetOrigin() and mask.GetDirection() == image.GetDirection()
    assert np.any(labels == 1)
    assert all(hashlib.sha256(p.read_bytes()).hexdigest() == h for p, h in hashes.items())


def test_fast_search_refuses_wrong_intensities():
    hu = np.full((32, 32), -1000, dtype=float)
    hu[10:18, 10:18] = -150
    bitmap = np.zeros((32, 32), dtype=np.uint8)
    bitmap[10:18, 10:18] = 76  # Correct rendering is 75.
    assert find_exact_translation_fast(hu, bitmap) is None
