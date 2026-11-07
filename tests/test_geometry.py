import numpy as np
import pytest

from cardiofat.dicom.geometry import slice_normal, sort_positions, voxel_volume_mm3


def test_physical_slice_order_uses_position_projection():
    order, positions = sort_positions([(0, 0, 2), (0, 0, 0), (0, 0, 1)], (1, 0, 0, 0, 1, 0))
    assert order == [1, 2, 0]
    np.testing.assert_array_equal(positions, [0, 1, 2])


def test_voxel_volume_uses_xyz_spacing():
    assert voxel_volume_mm3((0.7, 0.8, 1.5)) == pytest.approx(0.84)


@pytest.mark.parametrize("spacing", [None, (1, 2), (1, 0, 1), (1, float("nan"), 1)])
def test_invalid_geometry_spacing_is_rejected(spacing):
    with pytest.raises(ValueError):
        voxel_volume_mm3(spacing)


def test_invalid_orientation_is_rejected():
    with pytest.raises(ValueError):
        slice_normal((1, 0, 0, 1, 0, 0))
