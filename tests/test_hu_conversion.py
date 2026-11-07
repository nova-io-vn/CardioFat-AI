import numpy as np
import pytest

from cardiofat.dicom.hu_conversion import HUConversionError, apply_rescale


def test_hu_conversion_supports_signed_values_non_unit_slope_and_intercept():
    stored = np.array([-1000, -500, 0], dtype=np.int16)
    np.testing.assert_array_equal(apply_rescale(stored, 2.0, -100.0), [-2100, -1100, -100])


@pytest.mark.parametrize("slope,intercept", [(None, 0), (1, None)])
def test_missing_rescale_parameters_are_rejected(slope, intercept):
    with pytest.raises(HUConversionError):
        apply_rescale([1], slope, intercept)


def test_double_rescaling_is_rejected():
    with pytest.raises(HUConversionError, match="already marked as HU"):
        apply_rescale([-1000], 1, -1024, values_are_hu=True)
