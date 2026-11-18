"""Synthetic translation and conservative color decoding regressions."""

import numpy as np

from cardiofat.dataset.visual_lab_alignment import (
    propose_translation,
    red_uncertainty_bounds,
    translate_plane,
)


def test_integer_translation_is_exact_without_wraparound():
    source = np.zeros((16, 16), dtype=np.uint8)
    source[4:7, 5:9] = np.arange(12).reshape(3, 4) + 3
    shifted = translate_plane(source, 2, -3)
    np.testing.assert_array_equal(shifted[6:9, 2:6], source[4:7, 5:9])
    np.testing.assert_array_equal(translate_plane(shifted, -2, 3), source)


def test_proposal_requires_exact_independent_intensity_evidence():
    hu = np.full((32, 32), -1000.0)
    hu[10:15, 14:20] = -190 + np.arange(30).reshape(5, 6)
    expected = np.where(hu >= -200, np.floor((hu + 200) * 1.5), 0).astype(np.uint8)
    bitmap = translate_plane(expected, -3, 5)
    result = propose_translation(hu, bitmap)
    assert (result.dy, result.dx) == (3, -5)
    assert result.source_intensity_match_fraction == 1
    assert result.source_nonzero == result.preserved_nonzero
    assert result.candidate_unique_peak


def test_color_bounds_never_force_mixed_red_blue_to_final_eat():
    rgb = np.array([[[100, 0, 0], [100, 0, 50], [0, 100, 0], [50, 50, 50]]], dtype=np.uint8)
    lower, upper, uncertain = red_uncertainty_bounds(rgb)
    np.testing.assert_array_equal(lower, [[1, 0, 0, 0]])
    np.testing.assert_array_equal(upper, [[1, 1, 0, 0]])
    np.testing.assert_array_equal(uncertain, [[0, 1, 0, 0]])
