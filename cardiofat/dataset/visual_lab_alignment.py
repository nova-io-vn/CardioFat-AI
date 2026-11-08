"""Auditable integer translation proposals for Visual Lab derived bitmaps.

The source's documented [-200,-30] conversion is used only to check image
correspondence, never as a new clinical EAT segmentation threshold.
"""

from dataclasses import dataclass

import numpy as np
from scipy.signal import fftconvolve


@dataclass(frozen=True)
class TranslationEvidence:
    dy: int
    dx: int
    source_nonzero: int
    preserved_nonzero: int
    matching_intensity: int
    source_intensity_match_fraction: float
    candidate_unique_peak: bool


def translate_plane(array: np.ndarray, dy: int, dx: int) -> np.ndarray:
    """Translate without interpolation or wrapping; out-of-grid pixels are zero."""
    result = np.zeros_like(array)
    height, width = array.shape[:2]
    y0, y1 = max(0, dy), min(height, height + dy)
    x0, x1 = max(0, dx), min(width, width + dx)
    if y1 > y0 and x1 > x0:
        result[y0:y1, x0:x1] = array[y0-dy:y1-dy, x0-dx:x1-dx]
    return result


def propose_translation(hu_plane: np.ndarray, fat_bitmap: np.ndarray) -> TranslationEvidence:
    """Propose translation by support correlation, then independently check intensities.

    It is a candidate only; the caller must enforce its acceptance policy.
    No rotation, scaling, registration interpolation or source mutation occurs.
    """
    if hu_plane.ndim != 2 or fat_bitmap.shape != hu_plane.shape:
        raise ValueError("Source planes must have identical 2D dimensions")
    expected = np.where((hu_plane >= -200) & (hu_plane <= -30),
                        np.floor((hu_plane + 200) * 1.5), 0).astype(np.uint8)
    support = fat_bitmap > 0
    count = int(support.sum())
    if count == 0:
        raise ValueError("Empty intensity support cannot establish correspondence")
    score = fftconvolve((expected > 0).astype(float), support[::-1, ::-1].astype(float), mode="full")
    peak = np.unravel_index(np.argmax(score), score.shape)
    dy, dx = int(peak[0] - support.shape[0] + 1), int(peak[1] - support.shape[1] + 1)
    shifted = translate_plane(fat_bitmap, dy, dx)
    valid = shifted > 0
    preserved = int(valid.sum())
    matched = int(np.count_nonzero(valid & (shifted == expected)))
    unique = np.count_nonzero(np.isclose(score, score[peak], rtol=0, atol=1e-5)) == 1
    return TranslationEvidence(dy, dx, count, preserved, matched, matched / count, bool(unique))


def red_uncertainty_bounds(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return pure-red lower bound and red-bearing colored upper bound.

    Mixed red/blue/green colors are unresolved, not forced to an EAT label.
    These are annotation-decoding bounds, not clinical uncertainty estimates.
    """
    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8:
        raise ValueError("RGB uint8 annotation required")
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    gray = (r == g) & (g == b)
    lower = (r > 0) & (g == 0) & (b == 0)
    upper = (r > 0) & ~gray
    return lower.astype(np.uint8), upper.astype(np.uint8), (upper & ~lower).astype(np.uint8)


def find_exact_translation_fast(hu_plane: np.ndarray, bitmap: np.ndarray) -> TranslationEvidence | None:
    """Use coarse support only for search; acceptance still uses full exact evidence."""
    if bitmap.shape != hu_plane.shape or bitmap.ndim != 2:
        return None
    yy, xx = np.where(bitmap > 0)
    if len(yy) == 0:
        return None
    expected = np.where((hu_plane >= -200) & (hu_plane <= -30),
                        np.floor((hu_plane + 200) * 1.5), 0).astype(np.uint8)
    coarse = (bitmap > 0)[::4, ::4]
    score = fftconvolve((expected > 0)[::4, ::4].astype(float),
                        coarse[::-1, ::-1].astype(float), mode="full")
    py, px = np.unravel_index(np.argmax(score), score.shape)
    center = ((int(py) - coarse.shape[0] + 1) * 4, (int(px) - coarse.shape[1] + 1) * 4)
    sample = np.linspace(0, len(yy)-1, min(64, len(yy)), dtype=int)
    sy, sx = yy[sample], xx[sample]
    values = bitmap[sy, sx]
    height, width = bitmap.shape
    ymin, ymax, xmin, xmax = yy.min(), yy.max(), xx.min(), xx.max()
    for dy in range(center[0]-4, center[0]+5):
        if ymin+dy < 0 or ymax+dy >= height:
            continue
        for dx in range(center[1]-4, center[1]+5):
            if xmin+dx < 0 or xmax+dx >= width:
                continue
            if not np.array_equal(expected[sy+dy, sx+dx], values):
                continue
            if np.array_equal(expected[yy+dy, xx+dx], bitmap[yy, xx]):
                evidence = propose_translation(hu_plane, bitmap)
                if (evidence.dy, evidence.dx) == (dy, dx) and evidence.candidate_unique_peak:
                    return evidence
    return None
