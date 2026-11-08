import json

import numpy as np
import pytest
import SimpleITK as sitk

from cardiofat.roi.geometry import crop_to_roi, roi_bounding_box
from cardiofat.roi.mask import (
    apply_roi_mask,
    create_empty_mask,
    create_roi,
    roi_voxel_count,
)
from cardiofat.roi.models import ROI, ROISource
from cardiofat.roi.protocols import ProtocolStatus, ROIProtocol
from cardiofat.roi.storage import load_roi, save_roi
from cardiofat.roi.validation import ROIValidationError, validate_roi
from tests.fixtures.roi_factory import synthetic_image, synthetic_roi


def test_synthetic_image_and_roi_have_valid_matching_geometry():
    image = synthetic_image()
    roi = synthetic_roi(image)
    result = validate_roi(roi, image)
    assert result.valid
    assert result.voxel_count == 2
    assert roi.dimensions_xyz == image.GetSize()


def test_empty_mask_creation_and_validation():
    image = synthetic_image()
    mask = create_empty_mask(image)
    roi = ROI("empty", mask, ROISource.SYNTHETIC, "empty fixture")
    result = validate_roi(roi, image)
    assert not result.valid
    assert "empty" in " ".join(result.errors)


def test_dimensions_mismatch_is_rejected_without_resizing():
    image = synthetic_image()
    mask = sitk.Image((5, 5, 4), sitk.sitkUInt8)
    mask.SetSpacing(image.GetSpacing())
    mask.SetOrigin(image.GetOrigin())
    mask.SetDirection(image.GetDirection())
    with pytest.raises(ROIValidationError, match="dimensions"):
        create_roi(image, mask, roi_id="wrong-size", source=ROISource.SYNTHETIC,
                   creation_method="synthetic")


def test_spacing_and_origin_mismatch_are_rejected():
    image = synthetic_image()
    mask = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    mask.CopyInformation(image)
    mask.SetSpacing((0.71, 0.8, 1.5))
    mask[2, 1, 1] = 1
    with pytest.raises(ROIValidationError, match="geometry mismatch"):
        create_roi(image, mask, roi_id="wrong-grid", source=ROISource.SYNTHETIC,
                   creation_method="synthetic")


def test_apply_mask_preserves_image_and_geometry():
    image = synthetic_image()
    roi = synthetic_roi(image)
    masked = apply_roi_mask(image, roi, outside_value=-1000)
    values = sitk.GetArrayFromImage(masked)
    assert np.count_nonzero(values != -1000) == 2
    assert masked.GetOrigin() == image.GetOrigin()
    assert masked.GetDirection() == image.GetDirection()


def test_bounding_box_and_crop_keep_physical_location():
    image = synthetic_image()
    roi = synthetic_roi(image)
    start, stop = roi_bounding_box(roi, image)
    assert start == (2, 1, 1)
    assert stop == (4, 3, 2)
    cropped = crop_to_roi(image, roi)
    assert cropped.image.GetSize() == (2, 2, 1)
    assert cropped.image.GetOrigin() == image.TransformIndexToPhysicalPoint(start)
    assert cropped.image.GetSpacing() == image.GetSpacing()
    assert cropped.image.GetDirection() == image.GetDirection()
    assert roi_voxel_count(roi, image) == 2


def test_save_load_roundtrip_preserves_mask_alignment(tmp_path):
    image = synthetic_image()
    roi = synthetic_roi(image)
    _, metadata = save_roi(roi, tmp_path, reference_image=image)
    loaded = load_roi(metadata, reference_image=image)
    assert loaded.roi_id == roi.roi_id
    assert loaded.dimensions_xyz == roi.dimensions_xyz
    assert loaded.spacing_xyz_mm == roi.spacing_xyz_mm
    assert loaded.origin_mm == roi.origin_mm
    assert loaded.direction == roi.direction
    np.testing.assert_array_equal(sitk.GetArrayViewFromImage(loaded.mask),
                                  sitk.GetArrayViewFromImage(roi.mask))


def test_protocol_defaults_unverified_and_verification_requires_evidence():
    protocol = ROIProtocol("eat-v1", "EAT ROI", "1.0")
    assert protocol.status is ProtocolStatus.UNVERIFIED
    with pytest.raises(ValueError, match="authorized approval"):
        ROIProtocol("eat-v2", "EAT ROI", "2.0", status=ProtocolStatus.VERIFIED)


def test_roi_rejects_tampered_geometry_metadata(tmp_path):
    image = synthetic_image()
    _, path = save_roi(synthetic_roi(image), tmp_path, reference_image=image)
    data = json.loads(path.read_text())
    data["origin_mm"] = [100, 200, 300]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="physical geometry"):
        load_roi(path, reference_image=image)
