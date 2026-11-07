"""Read-only inspection of BMP image encoding and pixel characteristics."""

from __future__ import annotations

import struct
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError


@dataclass(frozen=True)
class ImageCategoryInspection:
    category: str
    file_count: int
    readable_count: int
    corrupted_count: int
    empty_or_constant_count: int
    dimensions: tuple[tuple[tuple[int, int], int], ...]
    modes: tuple[tuple[str, int], ...]
    bit_depths: tuple[tuple[int | None, int], ...]
    value_min: int | None
    value_max: int | None
    unique_value_count_max: int
    common_pixel_values: tuple[tuple[str, int], ...]
    appearance_counts: tuple[tuple[str, int], ...]
    unexpected_file_count: int


def _bmp_bits(path: Path) -> int | None:
    try:
        with path.open("rb") as stream:
            header = stream.read(30)
        if len(header) >= 30 and header[:2] == b"BM":
            return struct.unpack_from("<H", header, 28)[0]
    except OSError:
        return None
    return None


def inspect_image_category(directory: str | Path, category: str) -> ImageCategoryInspection:
    """Summarize BMP properties; raw filenames and pixels are never returned."""
    root = Path(directory)
    if not root.is_dir():
        return ImageCategoryInspection(category, 0, 0, 0, 0, (), (), (), None, None, 0, (), (), 0)
    all_files = [p for p in root.rglob("*") if p.is_file()]
    bmp_files = sorted(p for p in all_files if p.suffix.lower() == ".bmp")
    dimensions: Counter[tuple[int, int]] = Counter()
    modes: Counter[str] = Counter()
    bits: Counter[int | None] = Counter()
    pixel_values: Counter[str] = Counter()
    appearances: Counter[str] = Counter()
    minimum: int | None = None
    maximum: int | None = None
    unique_max = 0
    corrupted = 0
    constant = 0
    readable = 0
    for path in bmp_files:
        try:
            with Image.open(path) as image:
                image.load()
                arr = np.asarray(image)
                mode = image.mode
                size = image.size
        except (OSError, UnidentifiedImageError, ValueError, SyntaxError):
            corrupted += 1
            continue
        readable += 1
        dimensions[size] += 1
        modes[mode] += 1
        bits[_bmp_bits(path)] += 1
        if arr.size == 0:
            constant += 1
            continue
        minimum = int(arr.min()) if minimum is None else min(minimum, int(arr.min()))
        maximum = int(arr.max()) if maximum is None else max(maximum, int(arr.max()))
        if arr.ndim == 3 and arr.shape[-1] >= 3:
            gray_rgb = bool(np.array_equal(arr[..., 0], arr[..., 1]) and np.array_equal(arr[..., 1], arr[..., 2]))
            packed = (arr[..., :3].astype(np.uint32) << [16, 8, 0]).sum(axis=-1).ravel()
            values, counts = np.unique(packed, return_counts=True)
            unique_count = len(values)
            selected = range(unique_count) if unique_count <= 256 else np.argpartition(counts, -32)[-32:]
            for index in selected:
                value, count = values[index], counts[index]
                rgb = (int(value) >> 16, (int(value) >> 8) & 255, int(value) & 255)
                pixel_values[str(rgb)] += int(count)
            if gray_rgb:
                appearances["grayscale_rgb"] += 1
            elif unique_count <= 64:
                appearances["color_coded_or_palette_like"] += 1
            else:
                appearances["rgb_color_image"] += 1
        else:
            values, counts = np.unique(arr, return_counts=True)
            unique_count = len(values)
            selected = range(unique_count) if unique_count <= 256 else np.argpartition(counts, -32)[-32:]
            for index in selected:
                pixel_values[str(int(values[index]))] += int(counts[index])
            if unique_count <= 1:
                appearances["constant_or_empty_candidate"] += 1
            elif unique_count == 2:
                appearances["binary_like"] += 1
            elif unique_count <= 16:
                appearances["low_cardinality_multiclass_candidate"] += 1
            else:
                appearances["grayscale_intensity_like"] += 1
        unique_max = max(unique_max, unique_count)
        if unique_count <= 1:
            constant += 1
    return ImageCategoryInspection(
        category=category,
        file_count=len(bmp_files),
        readable_count=readable,
        corrupted_count=corrupted,
        empty_or_constant_count=constant,
        dimensions=tuple(dimensions.most_common(20)),
        modes=tuple(sorted(modes.items())),
        bit_depths=tuple(sorted(bits.items(), key=lambda item: -1 if item[0] is None else item[0])),
        value_min=minimum,
        value_max=maximum,
        unique_value_count_max=unique_max,
        common_pixel_values=tuple(pixel_values.most_common(32)),
        appearance_counts=tuple(sorted(appearances.items())),
        unexpected_file_count=len(all_files) - len(bmp_files),
    )
