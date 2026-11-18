"""Framework-neutral inference foundation for validated 3D CT volumes."""

from .base import SegmentationModelAdapter
from .models import InferenceStatus, ModelMetadata, ModelStatus
from .pipeline import InferenceRequest, InferenceResult, run_inference
from .preprocessing import PatchConfig, PreprocessingConfig
from .registry import ModelRegistry

__all__ = [
    "InferenceRequest", "InferenceResult", "InferenceStatus", "ModelMetadata",
    "ModelRegistry", "ModelStatus", "PatchConfig", "PreprocessingConfig",
    "SegmentationModelAdapter", "run_inference",
]
