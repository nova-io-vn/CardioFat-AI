import numpy as np
from PIL import Image

from cardiofat.dataset.ground_truth_inspector import (
    GROUND_TRUTH_CATEGORIES,
    inspect_ground_truth,
)


def test_binary_like_and_multiclass_like_appearance_do_not_establish_semantics(tmp_path):
    for name in GROUND_TRUTH_CATEGORIES:
        folder = tmp_path / name
        folder.mkdir()
        values = np.array([[0, 1], [0, 1]], dtype="uint8") if name.endswith("FatRange") else np.array(
            [[0, 1], [2, 3]], dtype="uint8"
        )
        Image.fromarray(values, mode="L").save(folder / "synthetic.bmp")
    findings = inspect_ground_truth(tmp_path)
    assert len(findings) == 3
    assert all(item.verification_status == "UNKNOWN" for item in findings)
    assert all("UNKNOWN" in item.semantic_interpretation for item in findings)
    assert any("binary_like=1" in item.observed_representation for item in findings)
    assert all("NOT APPROVED" in item.training_eligibility for item in findings)


def test_missing_ground_truth_folder_stays_unknown(tmp_path):
    findings = inspect_ground_truth(tmp_path)
    assert all(item.verification_status == "UNKNOWN" for item in findings)
    assert all(item.image_inspection.readable_count == 0 for item in findings)
