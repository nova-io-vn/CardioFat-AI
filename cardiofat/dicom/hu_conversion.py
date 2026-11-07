"""Explicit conversion from stored CT values to Hounsfield Units."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray


class HUConversionError(ValueError):
    """Raised when rescale metadata is invalid or conversion is repeated."""


def apply_rescale(
    stored_pixels: ArrayLike,
    slope: float | None,
    intercept: float | None,
    *,
    values_are_hu: bool = False,
) -> NDArray[np.float64]:
    """Apply ``HU = stored * slope + intercept`` exactly once.

    pydicom ``pixel_array`` returns decoded stored values; it does not apply
    Modality LUT/rescale. The loader follows that path and records the result
    as HU. Callers holding already-rescaled values must set ``values_are_hu``
    to prevent an accidental second conversion.
    """
    if values_are_hu:
        raise HUConversionError("Input is already marked as HU; rescale refused")
    if slope is None or intercept is None:
        raise HUConversionError("RescaleSlope and RescaleIntercept are required")
    slope_value, intercept_value = float(slope), float(intercept)
    if not np.isfinite(slope_value) or not np.isfinite(intercept_value):
        raise HUConversionError("Rescale parameters must be finite")
    pixels = np.asarray(stored_pixels)
    if pixels.dtype.kind not in "iuf":
        raise HUConversionError("Pixel values must be real numeric values")
    return pixels.astype(np.float64, copy=False) * slope_value + intercept_value
