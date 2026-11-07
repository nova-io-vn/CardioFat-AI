"""Synthetic geometry fixtures for ROI and segmentation tests."""

import numpy as np
import SimpleITK as sitk

from cardiofat.roi.mask import create_roi
from cardiofat.roi.models import ROISource


def synthetic_image() -> sitk.Image:
    array = np.arange(4 * 5 * 6, dtype=np.float32).reshape(4, 5, 6)
    image = sitk.GetImageFromArray(array)
    image.SetSpacing((0.7, 0.8, 1.5))
    image.SetOrigin((12.0, -8.0, 31.0))
    image.SetDirection((0.0, -1.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0))
    return image


def synthetic_roi(image: sitk.Image | None = None):
    image = image or synthetic_image()
    mask = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    mask.CopyInformation(image)
    mask[2, 1, 1] = 1
    mask[3, 2, 1] = 1
    return create_roi(image, mask, roi_id="synthetic-roi", source=ROISource.SYNTHETIC,
                      creation_method="synthetic fixture", protocol_id="protocol-unverified")
