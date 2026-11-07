from PIL import Image

from cardiofat.dataset.image_inspector import inspect_image_category


def test_grayscale_and_binary_like_image_inspection(tmp_path):
    Image.new("L", (4, 3), 0).save(tmp_path / "empty.bmp")
    Image.fromarray(__import__("numpy").array([[0, 1], [1, 0]], dtype="uint8"), mode="L").save(tmp_path / "binary.bmp")
    result = inspect_image_category(tmp_path, "synthetic")
    assert result.readable_count == 2
    assert result.empty_or_constant_count == 1
    assert dict(result.modes)["L"] == 2
    assert dict(result.appearance_counts)["binary_like"] == 1
    assert dict(result.appearance_counts)["constant_or_empty_candidate"] == 1


def test_rgb_image_is_detected_without_semantic_interpretation(tmp_path):
    import numpy as np

    Image.fromarray(np.array([[[255, 0, 0], [0, 255, 0]]], dtype="uint8"), mode="RGB").save(tmp_path / "colors.bmp")
    result = inspect_image_category(tmp_path, "synthetic")
    assert dict(result.modes)["RGB"] == 1
    assert dict(result.appearance_counts)["color_coded_or_palette_like"] == 1
    assert result.value_min == 0 and result.value_max == 255


def test_corrupted_bmp_is_counted(tmp_path):
    (tmp_path / "bad.bmp").write_bytes(b"not an image")
    result = inspect_image_category(tmp_path, "synthetic")
    assert result.file_count == 1
    assert result.corrupted_count == 1


def test_unexpected_extension_is_reported(tmp_path):
    (tmp_path / "notes.txt").write_text("synthetic")
    result = inspect_image_category(tmp_path, "synthetic")
    assert result.unexpected_file_count == 1
