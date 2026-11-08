"""Local-only model registry and explicit adapter loading."""

from __future__ import annotations

import hashlib
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .base import SegmentationModelAdapter
from .models import ModelMetadata, ModelStatus


class ModelRegistryError(ValueError):
    """Safe registry, provenance, or weight loading error."""


class UnsupportedDeviceError(ModelRegistryError):
    """Requested device is not declared by the model adapter metadata."""


@dataclass(frozen=True)
class ModelRegistration:
    metadata: ModelMetadata
    factory: Callable[[], SegmentationModelAdapter]


class ModelRegistry:
    """In-memory model catalog. It never downloads, extracts, or executes weights."""

    def __init__(self, weights_root: str | Path) -> None:
        self.weights_root = Path(weights_root).resolve()
        self._records: dict[str, ModelRegistration] = {}
        self._loaded: dict[tuple[str, str], SegmentationModelAdapter] = {}
        self._lock = threading.RLock()

    def register(self, metadata: ModelMetadata, factory: Callable[[], SegmentationModelAdapter]) -> None:
        with self._lock:
            if metadata.model_id in self._records:
                raise ModelRegistryError("Model ID is already registered")
            if metadata.status is ModelStatus.AVAILABLE:
                self._verified_weight_path(metadata, require_checksum=True)
            self._records[metadata.model_id] = ModelRegistration(metadata, factory)

    def list_metadata(self) -> list[ModelMetadata]:
        with self._lock:
            return [record.metadata for record in self._records.values()]

    def get_metadata(self, model_id: str) -> ModelMetadata:
        with self._lock:
            record = self._records.get(model_id)
        if record is None:
            raise ModelRegistryError("Model is not registered")
        return record.metadata

    def load(self, model_id: str, device: str) -> tuple[ModelMetadata, SegmentationModelAdapter]:
        if device not in {"cpu", "cuda"}:
            raise UnsupportedDeviceError("Device must be cpu or cuda")
        with self._lock:
            record = self._records.get(model_id)
            if record is None:
                raise ModelRegistryError("Model is not registered")
            metadata = record.metadata
            if metadata.status is ModelStatus.DISABLED:
                raise ModelRegistryError("Model is disabled")
            if device not in metadata.supported_devices:
                raise UnsupportedDeviceError("Requested device is not supported by this model")
            cache_key = (model_id, device)
            if cache_key in self._loaded:
                return metadata, self._loaded[cache_key]
            weight_path = (self._verified_weight_path(metadata, require_checksum=True)
                           if metadata.status is ModelStatus.AVAILABLE else
                           self._verified_weight_path(metadata, require_checksum=False))
            adapter = record.factory()
            try:
                adapter.load(weight_path=weight_path, device=device,
                             configuration=dict(metadata.configuration))
            except Exception as exc:  # adapter errors may include sensitive local paths
                raise ModelRegistryError("Model adapter could not be loaded") from exc
            self._loaded[cache_key] = adapter
            return metadata, adapter

    def _verified_weight_path(self, metadata: ModelMetadata, *, require_checksum: bool) -> Path | None:
        if metadata.weight_path is None:
            if require_checksum:
                raise ModelRegistryError("Model weights are unavailable")
            return None
        candidate = (self.weights_root / metadata.weight_path).resolve()
        if not candidate.is_relative_to(self.weights_root):
            raise ModelRegistryError("Weight path escapes the configured model root")
        if not candidate.is_file():
            raise ModelRegistryError("Model weight file is unavailable")
        if require_checksum or metadata.weight_sha256:
            if not metadata.weight_sha256:
                raise ModelRegistryError("Model weight checksum is missing")
            digest = hashlib.sha256()
            with candidate.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            if digest.hexdigest().lower() != metadata.weight_sha256.lower():
                raise ModelRegistryError("Model weight checksum does not match registry metadata")
        return candidate
