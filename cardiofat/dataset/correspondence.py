"""Conservative filename and dimensions evidence for DICOM/BMP mapping."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image
from pydicom.errors import InvalidDicomError

from cardiofat.utils.dicom_io import read_dicom


@dataclass(frozen=True)
class CorrespondenceFinding:
    dicom_files: int
    bmp_files: int
    unique_stem_matches: int
    ambiguous_stem_matches: int
    dimension_matches: int
    exact_pixel_matches: int
    confidence: str
    conclusion: str


def _unique_stems(root: Path, suffixes: set[str]) -> tuple[dict[str, Path], set[str]]:
    grouped: dict[str, list[Path]] = {}
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in suffixes:
            grouped.setdefault(path.stem.casefold(), []).append(path)
    return ({stem: paths[0] for stem, paths in grouped.items() if len(paths) == 1},
            {stem for stem, paths in grouped.items() if len(paths) > 1})


def assess_filename_correspondence(dicom_root: str | Path, bmp_root: str | Path) -> CorrespondenceFinding:
    """Assess exact-stem matches; filenames/dimensions alone never prove mapping."""
    droot, broot = Path(dicom_root), Path(bmp_root)
    dicom_files = [p for p in droot.rglob("*") if p.is_file() and p.suffix.lower() in {".dcm", ".dicom", ".ima"}]
    bmp_files = [p for p in broot.rglob("*") if p.is_file() and p.suffix.lower() == ".bmp"]
    d_unique, d_ambiguous = _unique_stems(droot, {".dcm", ".dicom", ".ima"})
    b_unique, b_ambiguous = _unique_stems(broot, {".bmp"})
    shared = set(d_unique) & set(b_unique)
    dim_matches = exact_matches = 0
    for stem in shared:
        d_path, b_path = d_unique[stem], b_unique[stem]
        try:
            ds = read_dicom(d_path, force=False)
            pixel = ds.pixel_array
            with Image.open(b_path) as img:
                img.load()
                array = np.asarray(img)
                if array.ndim == 3 and array.shape[-1] >= 3:
                    if not (np.array_equal(array[..., 0], array[..., 1])
                            and np.array_equal(array[..., 1], array[..., 2])):
                        continue
                    array = array[..., 0]
                elif array.ndim != 2:
                    continue
            if pixel.ndim == 2 and array.shape[:2] == pixel.shape:
                dim_matches += 1
                if np.array_equal(array, pixel):
                    exact_matches += 1
        except (InvalidDicomError, OSError, ValueError, KeyError, AttributeError):
            continue
    d_all, b_all = set(d_unique) | d_ambiguous, set(b_unique) | b_ambiguous
    shared_all = d_all & b_all
    ambiguous = sum(stem in d_ambiguous or stem in b_ambiguous for stem in shared_all)
    return CorrespondenceFinding(
        dicom_files=len(dicom_files),
        bmp_files=len(bmp_files),
        unique_stem_matches=len(shared),
        ambiguous_stem_matches=ambiguous,
        dimension_matches=dim_matches,
        exact_pixel_matches=exact_matches,
        confidence="UNKNOWN",
        conclusion=("Filename and dimension evidence is exploratory only. Physical slice correspondence is UNKNOWN; "
                    "no mapping is approved without verified case identity, series selection, ordering, and geometry."),
    )
