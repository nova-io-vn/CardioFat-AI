"""HU preprocessing and reversible patch/padding bookkeeping."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import SimpleITK as sitk

from cardiofat.roi.validation import has_valid_geometry


@dataclass(frozen=True)
class PreprocessingConfig:
    """Explicit intensity operations; rescale slope/intercept are never applied here."""

    clip_min_hu: float | None = None
    clip_max_hu: float | None = None
    normalize_mean: float | None = None
    normalize_std: float | None = None

    def __post_init__(self) -> None:
        values = (self.clip_min_hu, self.clip_max_hu, self.normalize_mean, self.normalize_std)
        if any(value is not None and not np.isfinite(value) for value in values):
            raise ValueError("Preprocessing values must be finite")
        if (self.clip_min_hu is not None and self.clip_max_hu is not None
                and self.clip_min_hu >= self.clip_max_hu):
            raise ValueError("HU clip minimum must be lower than clip maximum")
        if (self.normalize_mean is None) != (self.normalize_std is None):
            raise ValueError("Normalization mean and standard deviation must be supplied together")
        if self.normalize_std is not None and self.normalize_std <= 0:
            raise ValueError("Normalization standard deviation must be positive")


@dataclass(frozen=True)
class PatchConfig:
    """Patch sizes and overlap in array order ZYX; None means whole-volume inference."""

    size_zyx: tuple[int, int, int]
    overlap_zyx: tuple[int, int, int] = (0, 0, 0)

    def __post_init__(self) -> None:
        if len(self.size_zyx) != 3 or any(size < 1 for size in self.size_zyx):
            raise ValueError("Patch dimensions must be positive ZYX values")
        if len(self.overlap_zyx) != 3 or any(
            overlap < 0 or overlap >= self.size_zyx[axis]
            for axis, overlap in enumerate(self.overlap_zyx)
        ):
            raise ValueError("Patch overlap must be non-negative and smaller than patch size")


@dataclass(frozen=True)
class PreparedVolume:
    """Normalized HU array plus exact reversible spatial crop/padding bookkeeping."""

    volume_zyx: np.ndarray
    original_shape_zyx: tuple[int, int, int]
    pad_before_zyx: tuple[int, int, int]
    pad_after_zyx: tuple[int, int, int]
    operations: dict[str, object]


def prepare_hu_volume(
    image: sitk.Image,
    *,
    hu_status: str,
    input_is_hu: bool,
    config: PreprocessingConfig,
    patch: PatchConfig | None,
) -> PreparedVolume:
    """Validate a Phase 1 HU image and prepare float32 voxels without rescaling."""
    if not input_is_hu or hu_status != "RESCALE_APPLIED_ONCE_BY_PHASE1":
        raise ValueError("Inference input must be HU already rescaled exactly once by Phase 1")
    if image.GetDimension() != 3 or image.GetNumberOfComponentsPerPixel() != 1:
        raise ValueError("Inference requires a scalar 3D image")
    if not has_valid_geometry(image):
        raise ValueError("Inference volume geometry is invalid")
    array = sitk.GetArrayFromImage(image).astype(np.float32, copy=False)
    if not np.isfinite(array).all():
        raise ValueError("Inference volume contains non-finite HU values")
    original_shape = tuple(int(value) for value in array.shape)
    result = array.copy()
    if config.clip_min_hu is not None or config.clip_max_hu is not None:
        result = np.clip(result, config.clip_min_hu, config.clip_max_hu)
    if config.normalize_mean is not None and config.normalize_std is not None:
        result = (result - config.normalize_mean) / config.normalize_std

    pad_before = [0, 0, 0]
    pad_after = [0, 0, 0]
    if patch is not None:
        for axis, patch_size in enumerate(patch.size_zyx):
            missing = max(0, patch_size - result.shape[axis])
            pad_before[axis] = missing // 2
            pad_after[axis] = missing - pad_before[axis]
        if any(pad_before) or any(pad_after):
            result = np.pad(result, tuple(zip(pad_before, pad_after, strict=True)), mode="edge")
    return PreparedVolume(
        np.ascontiguousarray(result, dtype=np.float32),
        original_shape,
        tuple(pad_before),
        tuple(pad_after),
        {
            "input": "HU",
            "hu_rescale": "NOT_APPLIED_IN_INFERENCE",
            "clip_min_hu": config.clip_min_hu,
            "clip_max_hu": config.clip_max_hu,
            "normalize_mean": config.normalize_mean,
            "normalize_std": config.normalize_std,
            "patch_size_zyx": list(patch.size_zyx) if patch else None,
            "patch_overlap_zyx": list(patch.overlap_zyx) if patch else None,
            "padding_mode": "edge" if patch else None,
            "pad_before_zyx": pad_before,
            "pad_after_zyx": pad_after,
            "original_shape_zyx": original_shape,
        },
    )
