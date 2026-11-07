"""Explicit optional binary-mask postprocessing."""

from __future__ import annotations

from typing import Literal

import numpy as np
import SimpleITK as sitk
from scipy import ndimage

PostprocessingOperation = Literal["none", "opening", "closing", "largest_component"]


def postprocess_mask(
    mask: sitk.Image,
    *,
    operation: PostprocessingOperation = "none",
    iterations: int = 1,
) -> sitk.Image:
    """Apply one explicitly selected operation and preserve mask geometry."""
    if mask.GetDimension() != 3:
        raise ValueError("A 3D binary mask is required")
    if operation not in {"none", "opening", "closing", "largest_component"}:
        raise ValueError("Unsupported postprocessing operation")
    if isinstance(iterations, bool) or not isinstance(iterations, int) or iterations < 1:
        raise ValueError("iterations must be a positive integer")
    array = sitk.GetArrayFromImage(mask) != 0
    if operation == "opening":
        array = ndimage.binary_opening(array, iterations=iterations)
    elif operation == "closing":
        array = ndimage.binary_closing(array, iterations=iterations)
    elif operation == "largest_component":
        labels, count = ndimage.label(array)
        if count:
            sizes = np.bincount(labels.ravel())
            sizes[0] = 0
            array = labels == int(sizes.argmax())
    result = sitk.GetImageFromArray(array.astype(np.uint8))
    result.CopyInformation(mask)
    return result
