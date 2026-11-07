import numpy as np
import pytest
import SimpleITK as sitk

from cardiofat.segmentation.base import SegmentationStatus
from cardiofat.segmentation.metrics import binary_metrics
from cardiofat.segmentation.postprocessing import postprocess_mask
from cardiofat.segmentation.threshold import ThresholdConfig, segment_by_hu
from cardiofat.segmentation.visualization import make_slice_overlay
from cardiofat.segmentation.volume import measure_mask_volume
from tests.fixtures.roi_factory import synthetic_image, synthetic_roi


def test_threshold_requires_explicit_configuration_and_hu_confirmation():
    image = synthetic_image()
    roi = synthetic_roi(image)
    with pytest.raises(ValueError, match="configuration"):
        segment_by_hu(image, roi, input_is_hu=True, segmentation_id="seg-1",
                      input_volume_reference="synthetic-volume")
    with pytest.raises(ValueError, match="HU"):
        segment_by_hu(image, roi, config=ThresholdConfig(0, 100), input_is_hu=False,
                      segmentation_id="seg-1", input_volume_reference="synthetic-volume")


def test_threshold_uses_hu_values_once_and_only_inside_roi():
    image = synthetic_image()
    roi = synthetic_roi(image)
    result = segment_by_hu(image, roi, config=ThresholdConfig(40, 46), input_is_hu=True,
                           segmentation_id="seg-1", input_volume_reference="synthetic-volume")
    expected = sitk.GetArrayFromImage(image)
    roi_array = sitk.GetArrayFromImage(roi.mask).astype(bool)
    expected_mask = roi_array & (expected >= 40) & (expected <= 46)
    np.testing.assert_array_equal(sitk.GetArrayFromImage(result.mask), expected_mask.astype(np.uint8))
    assert result.configuration["rescale_applied_by_segmentation"] is False
    assert result.review_status is SegmentationStatus.EXPERIMENTAL
    assert result.voxel_count == int(expected_mask.sum())
    assert result.warnings


def test_threshold_requires_finite_ordered_values():
    with pytest.raises(ValueError):
        ThresholdConfig(float("nan"), 10)
    with pytest.raises(ValueError):
        ThresholdConfig(20, 10)


def test_volume_uses_spacing_and_returns_ml():
    image = synthetic_image()
    roi = synthetic_roi(image)
    volume = measure_mask_volume(roi.mask, image)
    assert volume.status == "VALID"
    assert volume.voxel_count == 2
    assert volume.voxel_volume_mm3 == pytest.approx(0.84)
    assert volume.volume_mm3 == pytest.approx(1.68)
    assert volume.volume_ml == pytest.approx(0.00168)


def test_volume_refuses_geometry_mismatch_and_invalid_spacing():
    image = synthetic_image()
    roi = synthetic_roi(image)
    other = sitk.Image(image.GetSize(), sitk.sitkFloat32)
    other.CopyInformation(image)
    other.SetOrigin((0, 0, 0))
    mismatch = measure_mask_volume(roi.mask, other)
    assert mismatch.status == "INVALID_GEOMETRY"
    assert mismatch.volume_ml is None

    bad = sitk.Image((6, 5), sitk.sitkUInt8)
    invalid = measure_mask_volume(bad, bad)
    assert invalid.status == "INVALID_GEOMETRY"
    assert invalid.volume_mm3 is None


def test_postprocessing_is_explicit_and_preserves_geometry():
    image = synthetic_image()
    mask = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    mask.CopyInformation(image)
    mask[2, 2, 2] = 1
    result = postprocess_mask(mask, operation="none")
    assert result.GetOrigin() == mask.GetOrigin()
    assert np.count_nonzero(sitk.GetArrayViewFromImage(result)) == 1
    opened = postprocess_mask(mask, operation="opening", iterations=1)
    assert np.count_nonzero(sitk.GetArrayViewFromImage(opened)) == 0


def test_metrics_require_geometry_and_empty_mask_policy():
    image = synthetic_image()
    empty = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    empty.CopyInformation(image)
    with pytest.raises(ValueError, match="empty"):
        binary_metrics(empty, empty, empty_mask_policy="raise")
    assert np.isnan(binary_metrics(empty, empty, empty_mask_policy="nan")["dice"])
    with pytest.raises(ValueError, match="geometry"):
        binary_metrics(empty, sitk.Image((2, 2, 2), sitk.sitkUInt8), empty_mask_policy="zero")


def test_slice_overlay_returns_rgb_without_mutating_image():
    image = synthetic_image()
    roi = synthetic_roi(image)
    result = segment_by_hu(image, roi, config=ThresholdConfig(40, 46), input_is_hu=True,
                           segmentation_id="seg-2", input_volume_reference="synthetic-volume")
    before = sitk.GetArrayFromImage(image)
    overlay = make_slice_overlay(image, result.mask, 1, window_center_hu=50,
                                 window_width_hu=100, roi=roi)
    assert overlay.shape == (5, 6, 3)
    assert overlay.dtype == np.uint8
    np.testing.assert_array_equal(sitk.GetArrayFromImage(image), before)
