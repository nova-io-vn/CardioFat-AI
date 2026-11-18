"""Decode an explicitly selected color convention without guessing correspondence."""

import numpy as np
import SimpleITK as sitk

from cardiofat.roi.validation import has_valid_geometry


def decode_explicit_palette(rgb: np.ndarray, palette: dict[tuple[int, int, int], int]) -> np.ndarray:
    """Decode an externally confirmed exact palette; unknown colors block export."""
    values = np.asarray(rgb)
    if values.ndim != 3 or values.shape[2] != 3 or values.dtype != np.uint8:
        raise ValueError("Expected an RGB uint8 annotation")
    labels = np.zeros(values.shape[:2], dtype=np.uint8)
    covered = np.zeros(values.shape[:2], dtype=bool)
    for color, label in palette.items():
        if len(color) != 3 or any(not isinstance(c, int) or not 0 <= c <= 255 for c in color):
            raise ValueError("Palette colors must be RGB bytes")
        if label not in (0, 1, 2, 3):
            raise ValueError("Palette label is unsupported")
        selected = np.all(values == color, axis=2)
        labels[selected] = label
        covered |= selected
    if not covered.all():
        raise ValueError("Unknown palette colors require explicit encoding confirmation")
    return labels


def decode_channel_tints(rgb: np.ndarray) -> np.ndarray:
    """Decode confirmed pure red/green/blue tints and grayscale background.

    Labels are 0 background, 1 EAT, 2 mediastinal fat, 3 boundary.
    This convention must first be confirmed for the actual annotation export.
    Mixed colors are rejected, never assigned to background silently.
    """
    values = np.asarray(rgb)
    if values.ndim != 3 or values.shape[2] != 3 or values.dtype != np.uint8:
        raise ValueError("Expected an RGB uint8 annotation")
    r, g, b = values[..., 0], values[..., 1], values[..., 2]
    gray = (r == g) & (g == b)
    red = (r > 0) & (g == 0) & (b == 0)
    green = (g > 0) & (r == 0) & (b == 0)
    blue = (b > 0) & (r == 0) & (g == 0)
    if not np.all(gray | red | green | blue):
        raise ValueError("Unrecognized mixed annotation colors; encoding needs review")
    labels = np.zeros(values.shape[:2], dtype=np.uint8)
    labels[red], labels[green], labels[blue] = 1, 2, 3
    return labels


def assemble_eat_mask(
    source_ct: sitk.Image, labels_by_slice: dict[int, np.ndarray], *,
    mapping_confirmed: bool, mapping_evidence: str,
) -> sitk.Image:
    """Assemble only a complete, explicitly confirmed identity-grid correspondence."""
    if not mapping_confirmed or not mapping_evidence.strip():
        raise ValueError("Confirmed image-to-annotation mapping evidence is required")
    if not has_valid_geometry(source_ct) or source_ct.GetNumberOfComponentsPerPixel() != 1:
        raise ValueError("Source CT must have valid scalar 3D geometry")
    x, y, z = source_ct.GetSize()
    if set(labels_by_slice) != set(range(z)):
        raise ValueError("Every source slice must be annotated; missing labels are not background")
    output = np.zeros((z, y, x), dtype=np.uint8)
    for index, labels in labels_by_slice.items():
        plane = np.asarray(labels)
        if plane.shape != (y, x) or not np.isin(plane, (0, 1, 2, 3)).all():
            raise ValueError("Annotation dimensions or label values are invalid")
        output[index] = plane == 1
    mask = sitk.GetImageFromArray(output)
    mask.CopyInformation(source_ct)
    return mask
