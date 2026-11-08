"""End-to-end derived pilot and split on synthetic DICOM/BMP only."""

import json

import numpy as np
import pydicom
from PIL import Image
from pydicom.uid import generate_uid

from cardiofat.dataset.visual_lab_alignment import translate_plane
from scripts.build_visual_lab_pilot import build
from scripts.finalize_visual_lab_research import finalize
from tests.fixtures.dicom_factory import write_slice


def test_synthetic_pilot_to_patient_split_preserves_source_and_ignore_policy(tmp_path):
    dataset = tmp_path / "source"
    for case in range(4):
        directories = {name: dataset / name / "download" / f"synthetic-{case}"
                       for name in ("Dicom-Originals", "FatImages", "GroundTruth-CombinedRange")}
        for directory in directories.values():
            directory.mkdir(parents=True)
        study, series = generate_uid(), generate_uid()
        for z in range(2):
            hu = np.full((32, 32), -1000, dtype=np.int16)
            hu[10:15, 12:18] = -180 + np.arange(30).reshape(5, 6)
            path = write_slice(directories["Dicom-Originals"] / f"slice-{z}_an.dcm",
                               study_uid=study, series_uid=series, z=z, pixels=hu, intercept=0)
            ds = pydicom.dcmread(path)
            ds.PatientID = f"SYNTHETIC-ONLY-{case}"
            ds.save_as(path, enforce_file_format=True)
            intensity = np.where(hu >= -200, np.floor((hu.astype(float) + 200) * 1.5), 0).astype(np.uint8)
            fat = translate_plane(intensity, -2, 3)
            rgb = np.zeros((32, 32, 3), dtype=np.uint8)
            rgb[..., 0] = fat
            rgb[9, 15, 2] = int(fat[9, 15]) // 2
            Image.fromarray(fat).save(directories["FatImages"] / f"slice-{z}.bmp")
            Image.fromarray(rgb).save(directories["GroundTruth-CombinedRange"] / f"slice-{z}.bmp")
    qa_root = tmp_path / "derived"
    report = build(dataset, qa_root)
    assert len(report["cases"]) == 4
    assert all(c["all_slices_matched"] and c["source_files_unchanged"] for c in report["cases"])
    assert (qa_root / "vl-case-001/LOCAL_REVIEW.html").is_file()
    output = tmp_path / "Dataset501_CardioFatPilot"
    plan = finalize(qa_root, output)
    assert [a["partition"] for a in plan["assignments"]].count("training") == 2
    assert len({a["patient_group"] for a in plan["assignments"]}) == 4
    assert not plan["full_volume_benchmark_eligible"]
    assert json.loads((output / "dataset.json").read_text())["labels"]["ignore"] == 2
