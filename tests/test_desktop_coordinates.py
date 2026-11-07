import pytest

from clients.desktop.coordinates import displayed_size, screen_to_voxel


def test_display_dimensions_preserve_anisotropic_pixel_spacing():
    assert displayed_size(512, 512, 0.5, 1.0, 2.0) == (1024, 2048)


def test_screen_to_voxel_accounts_for_zoom_and_physical_aspect():
    # 512x512 pixels at 0.5 x 1.0 mm displayed at 2x become 1024x2048 px.
    assert screen_to_voxel(512, 1024, width=512, height=512,
                           spacing_x_mm=0.5, spacing_y_mm=1.0, zoom=2.0) == (256, 256)
    assert screen_to_voxel(-10, 5000, width=512, height=512,
                           spacing_x_mm=0.5, spacing_y_mm=1.0, zoom=2.0) == (0, 511)


def test_invalid_viewer_geometry_is_rejected():
    with pytest.raises(ValueError):
        displayed_size(512, 512, 0, 1, 1)
