"""Validated whole-volume and overlapping patch inference orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any

import numpy as np
import SimpleITK as sitk

from cardiofat.segmentation.volume import VolumeMeasurement, measure_mask_volume

from .base import SegmentationModelAdapter
from .models import InferenceStatus, ModelMetadata
from .preprocessing import (
    PatchConfig,
    PreparedVolume,
    PreprocessingConfig,
    prepare_hu_volume,
)
from .progress import ProgressCallback


@dataclass(frozen=True)
class InferenceRequest:
    input_is_hu: bool
    hu_status: str
    preprocessing: PreprocessingConfig = field(default_factory=PreprocessingConfig)
    patch: PatchConfig | None = None
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class InferenceResult:
    status: InferenceStatus
    mask: sitk.Image = field(repr=False, compare=False)
    measurement: VolumeMeasurement
    metadata: dict[str, Any]


def _tile_starts(length: int, patch_size: int, overlap: int) -> list[int]:
    stride = patch_size - overlap
    starts = list(range(0, max(1, length - patch_size + 1), stride))
    last = length - patch_size
    if not starts or starts[-1] != last:
        starts.append(last)
    return starts


def _validated_scores(
    scores: np.ndarray, class_count: int, shape_zyx: tuple[int, int, int]
) -> np.ndarray:
    result = np.asarray(scores)
    if result.shape != (class_count, *shape_zyx):
        raise ValueError("Model output shape does not match required class and volume dimensions")
    if not np.issubdtype(result.dtype, np.number) or not np.isfinite(result).all():
        raise ValueError("Model scores must be finite numeric values")
    return result.astype(np.float32, copy=False)


def _infer_scores(
    adapter: SegmentationModelAdapter,
    prepared: PreparedVolume,
    metadata: ModelMetadata,
    request: InferenceRequest,
    progress: ProgressCallback | None = None,
) -> np.ndarray:
    volume = prepared.volume_zyx
    if request.patch is None:
        scores = adapter.predict_scores(volume, dict(request.parameters))
        return _validated_scores(scores, len(metadata.output_labels), volume.shape)

    patch = request.patch
    starts = [
        _tile_starts(volume.shape[axis], patch.size_zyx[axis], patch.overlap_zyx[axis])
        for axis in range(3)
    ]
    accumulated = np.zeros((len(metadata.output_labels), *volume.shape), dtype=np.float32)
    weights = np.zeros(volume.shape, dtype=np.uint32)
    total = int(np.prod([len(axis) for axis in starts]))
    completed = 0
    for z in starts[0]:
        for y in starts[1]:
            for x in starts[2]:
                ends = (z + patch.size_zyx[0], y + patch.size_zyx[1], x + patch.size_zyx[2])
                patch_volume = volume[z:ends[0], y:ends[1], x:ends[2]]
                patch_scores = adapter.predict_scores(patch_volume, dict(request.parameters))
                patch_scores = _validated_scores(patch_scores, len(metadata.output_labels), patch.size_zyx)
                accumulated[:, z:ends[0], y:ends[1], x:ends[2]] += patch_scores
                weights[z:ends[0], y:ends[1], x:ends[2]] += 1
                completed += 1
                if progress:
                    progress("PREDICTING", completed, total)
    if np.any(weights == 0):
        raise ValueError("Patch inference left uncovered voxels")
    accumulated /= weights[np.newaxis, ...]
    return accumulated


def run_inference(
    image: sitk.Image,
    adapter: SegmentationModelAdapter,
    metadata: ModelMetadata,
    request: InferenceRequest,
    *,
    source_reference: str,
    device: str,
    progress: ProgressCallback | None = None,
) -> InferenceResult:
    """Run a model on a Phase 1 HU image and return a validated binary target mask."""
    if not source_reference or len(source_reference) > 128:
        raise ValueError("A non-identifying source series reference is required")
    if device not in metadata.supported_devices:
        raise ValueError("Requested device is not supported by model metadata")
    if metadata.input_requirements.get("preprocessing_owner") == "adapter":
        if request.preprocessing != PreprocessingConfig() or request.patch is not None:
            raise ValueError("This model owns preprocessing and patching; outer transforms are refused")
        if "_source_spacing_zyx" in request.parameters:
            raise ValueError("Physical spacing must come from the source image, not caller parameters")
        request = replace(request, parameters={**request.parameters,
                          "_source_spacing_zyx": tuple(reversed(image.GetSpacing()))})
    if progress:
        progress("PREPROCESSING", None, None)
    prepared = prepare_hu_volume(
        image, hu_status=request.hu_status, input_is_hu=request.input_is_hu,
        config=request.preprocessing, patch=request.patch,
    )
    setter = getattr(adapter, "set_progress_callback", None)
    if setter:
        setter(progress)
    try:
        scores = _infer_scores(adapter, prepared, metadata, request, progress)
    finally:
        if setter:
            setter(None)
    if progress:
        progress("RESTORING_GEOMETRY", None, None)
    z0, y0, x0 = prepared.pad_before_zyx
    original_z, original_y, original_x = prepared.original_shape_zyx
    scores = scores[:, z0:z0 + original_z, y0:y0 + original_y, x0:x0 + original_x]
    if scores.shape[1:] != prepared.original_shape_zyx:
        raise ValueError("Model output could not be restored to the original volume grid")
    class_indices = np.argmax(scores, axis=0)
    label_lut = np.asarray(metadata.output_labels, dtype=np.int64)
    label_volume = label_lut[class_indices]
    mask_array = (label_volume == metadata.target_label).astype(np.uint8)
    mask = sitk.GetImageFromArray(mask_array)
    mask.CopyInformation(image)
    if progress:
        progress("QUANTIFYING", None, None)
    measurement = measure_mask_volume(mask, image)
    if measurement.status != "VALID":
        raise ValueError("Model output geometry failed physical quantification validation")
    model_configuration = dict(metadata.configuration)
    result_metadata: dict[str, Any] = {
        "status": "EXPERIMENTAL",
        "inference_status": InferenceStatus.COMPLETED.value,
        "model_id": metadata.model_id,
        "model_name": metadata.name,
        "model_version": metadata.version,
        "segmentation_type": metadata.segmentation_type,
        "measurement_target": metadata.segmentation_type,
        "architecture": metadata.architecture,
        "weight_sha256": metadata.weight_sha256,
        "source_reference": source_reference,
        "device": device,
        "inference_timestamp": datetime.now(UTC).isoformat(),
        "input_hu_status": request.hu_status,
        "hu_rescale_applied_in_inference": False,
        "preprocessing": prepared.operations,
        "model_preprocessing": dict(metadata.preprocessing),
        "model_configuration": model_configuration,
        "inference_parameters": dict(request.parameters),
        "output_labels": list(metadata.output_labels),
        "target_label": metadata.target_label,
        "output_validation_status": "PASSED",
        "geometry_valid": True,
        "dimensions_xyz": list(image.GetSize()),
        "spacing_xyz_mm": list(image.GetSpacing()),
        "origin_lps_mm": list(image.GetOrigin()),
        "direction_lps": list(image.GetDirection()),
        "coordinate_system": "LPS",
        "voxel_count": measurement.voxel_count,
        "voxel_volume_mm3": measurement.voxel_volume_mm3,
        "volume_mm3": measurement.volume_mm3,
        "volume_ml": measurement.volume_ml,
        "review_status": "PENDING_REVIEW",
        "expert_status": "UNVERIFIED",
        "clinical_status": "NOT_VALIDATED",
        "warnings": ["Experimental model output; not clinically validated or expert-confirmed."],
    }
    return InferenceResult(InferenceStatus.COMPLETED, mask, measurement, result_metadata)
