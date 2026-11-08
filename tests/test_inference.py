"""Synthetic tests for model adapters, preprocessing, inference and API persistence."""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

import numpy as np
import pytest
import SimpleITK as sitk
from fastapi.testclient import TestClient
from pydicom.uid import generate_uid

from backend.app.main import create_app
from cardiofat.inference.models import ModelMetadata, ModelStatus
from cardiofat.inference.pipeline import InferenceRequest, run_inference
from cardiofat.inference.preprocessing import PatchConfig
from cardiofat.inference.registry import (
    ModelRegistry,
    ModelRegistryError,
    UnsupportedDeviceError,
)
from tests.fixtures.dicom_factory import write_slice

HU_STATUS = "RESCALE_APPLIED_ONCE_BY_PHASE1"


class SyntheticAdapter:
    def __init__(self, *, invalid: str | None = None) -> None:
        self.invalid = invalid
        self.loaded_device: str | None = None
        self.seen: np.ndarray | None = None

    def load(self, *, weight_path: Path | None, device: str, configuration: dict) -> None:
        self.loaded_device = device

    def predict_scores(self, volume_zyx: np.ndarray, parameters: dict) -> np.ndarray:
        self.seen = volume_zyx.copy()
        if self.invalid == "nan":
            return np.full((2, *volume_zyx.shape), np.nan, dtype=np.float32)
        if self.invalid == "shape":
            return np.zeros((1, *volume_zyx.shape), dtype=np.float32)
        foreground = np.where(volume_zyx > float(parameters.get("cutoff", 0)), 2.0, -2.0)
        background = -foreground
        return np.stack((background, foreground), axis=0).astype(np.float32)


def synthetic_volume() -> sitk.Image:
    values = (np.arange(3 * 4 * 5, dtype=np.int16).reshape(3, 4, 5) - 30)
    image = sitk.GetImageFromArray(values)
    image.SetSpacing((0.7, 0.8, 2.5))
    image.SetOrigin((11.0, -7.0, 25.0))
    image.SetDirection((1, 0, 0, 0, 1, 0, 0, 0, 1))
    return image


def metadata(*, status: ModelStatus = ModelStatus.EXPERIMENTAL,
             devices: tuple[str, ...] = ("cpu",), **kwargs) -> ModelMetadata:
    model_id = kwargs.pop("model_id", "synthetic-eat-mock")
    return ModelMetadata(
        model_id=model_id, name="Synthetic test adapter", version="0.0-test",
        architecture="DeterministicMock3D", output_labels=(0, 1), target_label=1,
        segmentation_type="SYNTHETIC",
        status=status, supported_devices=devices, **kwargs,
    )


def test_inference_preserves_hu_geometry_and_physical_quantification():
    image = synthetic_volume()
    source = sitk.GetArrayFromImage(image)
    adapter = SyntheticAdapter()
    result = run_inference(
        image, adapter, metadata(),
        InferenceRequest(input_is_hu=True, hu_status=HU_STATUS),
        source_reference="opaque-series-1", device="cpu",
    )
    assert np.array_equal(adapter.seen, source)
    assert result.status.value == "COMPLETED"
    assert result.metadata["segmentation_type"] == "SYNTHETIC"
    assert result.metadata["hu_rescale_applied_in_inference"] is False
    assert result.metadata["output_validation_status"] == "PASSED"
    assert result.metadata["review_status"] == "PENDING_REVIEW"
    assert result.metadata["clinical_status"] == "NOT_VALIDATED"
    assert result.mask.GetSize() == image.GetSize()
    assert result.mask.GetSpacing() == image.GetSpacing()
    assert result.mask.GetOrigin() == image.GetOrigin()
    assert result.mask.GetDirection() == image.GetDirection()
    expected_count = int(np.count_nonzero(source > 0))
    assert result.measurement.voxel_count == expected_count
    assert result.measurement.volume_ml == pytest.approx(expected_count * 0.7 * 0.8 * 2.5 / 1000)


def test_patch_inference_restores_original_grid_after_edge_padding():
    image = synthetic_volume()
    adapter = SyntheticAdapter()
    result = run_inference(
        image, adapter, metadata(),
        InferenceRequest(input_is_hu=True, hu_status=HU_STATUS,
                         patch=PatchConfig((4, 3, 3), (2, 1, 1))),
        source_reference="series-synthetic", device="cpu",
    )
    assert result.mask.GetSize() == image.GetSize()
    assert result.mask.GetOrigin() == image.GetOrigin()
    assert result.metadata["preprocessing"]["padding_mode"] == "edge"
    assert tuple(result.metadata["preprocessing"]["original_shape_zyx"]) == (3, 4, 5)


def test_preprocessing_rejects_unconfirmed_hu_and_invalid_geometry():
    image = synthetic_volume()
    adapter = SyntheticAdapter()
    request = InferenceRequest(input_is_hu=True, hu_status="UNKNOWN")
    with pytest.raises(ValueError, match="HU already rescaled"):
        run_inference(image, adapter, metadata(), request,
                      source_reference="series-synthetic", device="cpu")
    invalid = synthetic_volume()
    invalid.SetDirection((1, 0, 0, 0, 2, 0, 0, 0, 1))
    with pytest.raises(ValueError, match="geometry is invalid"):
        run_inference(invalid, adapter, metadata(),
                      InferenceRequest(input_is_hu=True, hu_status=HU_STATUS),
                      source_reference="series-synthetic", device="cpu")


@pytest.mark.parametrize("invalid", ["shape", "nan"])
def test_invalid_model_outputs_are_rejected(invalid):
    with pytest.raises(ValueError, match="Model output shape|finite numeric"):
        run_inference(synthetic_volume(), SyntheticAdapter(invalid=invalid), metadata(),
                      InferenceRequest(input_is_hu=True, hu_status=HU_STATUS),
                      source_reference="series-synthetic", device="cpu")


def test_registry_checks_provenance_checksum_path_and_device(tmp_path):
    registry = ModelRegistry(tmp_path / "weights")
    with pytest.raises(ValueError, match="AVAILABLE models require"):
        metadata(status=ModelStatus.AVAILABLE)

    weights_root = tmp_path / "weights"
    weights_root.mkdir()
    weights = weights_root / "model.bin"
    weights.write_bytes(b"synthetic weights")
    checksum = hashlib.sha256(weights.read_bytes()).hexdigest()
    available = metadata(status=ModelStatus.AVAILABLE, weight_path="model.bin",
                         weight_sha256=checksum, source="synthetic test", license="test-only",
                         devices=("cpu", "cuda"))
    registry.register(available, SyntheticAdapter)
    loaded_metadata, adapter = registry.load(available.model_id, "cpu")
    assert loaded_metadata.model_id == available.model_id
    assert adapter.loaded_device == "cpu"
    cpu_only = metadata(model_id="cpu-only-model")
    cpu_registry = ModelRegistry(weights_root)
    cpu_registry.register(cpu_only, SyntheticAdapter)
    with pytest.raises(UnsupportedDeviceError):
        cpu_registry.load(cpu_only.model_id, "cuda")
    with pytest.raises(ValueError, match="Model ID is already registered"):
        registry.register(available, SyntheticAdapter)

    traversal = metadata(status=ModelStatus.EXPERIMENTAL, weight_path="../outside.bin")
    other = ModelRegistry(weights_root)
    other.register(traversal, SyntheticAdapter)
    with pytest.raises(ModelRegistryError, match="escapes"):
        other.load(traversal.model_id, "cpu")


def make_synthetic_dicom_series(directory: Path) -> list[Path]:
    study_uid, series_uid = generate_uid(), generate_uid()
    return [write_slice(directory / f"slice-{z}.dcm", study_uid=study_uid,
                        series_uid=series_uid, z=float(z)) for z in range(3)]


def test_ai_inference_api_runs_in_background_persists_overlay_and_exports(tmp_path):
    registry = ModelRegistry(tmp_path / "model-weights")
    mock_metadata = metadata()
    registry.register(mock_metadata, SyntheticAdapter)
    app = create_app(tmp_path / "storage", model_registry=registry)
    source = tmp_path / "dicom"
    source.mkdir()
    paths = make_synthetic_dicom_series(source)
    with TestClient(app) as client:
        imported = client.post("/api/v1/studies/import", files=[
            ("files", (path.name, path.read_bytes(), "application/dicom")) for path in paths
        ])
        assert imported.status_code == 200
        series_id = imported.json()["series"][0]["id"]
        listed = client.get("/api/v1/models").json()["items"]
        assert listed[0]["model_id"] == mock_metadata.model_id
        assert listed[0]["weights_path_exposed"] is False
        started = client.post(f"/api/v1/series/{series_id}/ai-inferences", json={
            "model_id": mock_metadata.model_id, "device": "cpu", "parameters": {"cutoff": -900},
        })
        assert started.status_code == 202, started.text
        inference_id = started.json()["id"]
        completed = None
        for _ in range(100):
            response = client.get(f"/api/v1/ai-inferences/{inference_id}")
            assert response.status_code == 200
            completed = response.json()
            if completed["status"] in {"COMPLETED", "FAILED"}:
                break
            time.sleep(0.02)
        assert completed["status"] == "COMPLETED", completed
        assert completed["metadata"]["volume_ml"] is not None
        assert completed["metadata"]["job_processing_seconds"] >= 0
        assert completed["metadata"]["inference_and_quantification_seconds"] >= 0
        assert completed["metadata"]["clinical_status"] == "NOT_VALIDATED"
        assert completed["metadata"]["hu_rescale_applied_in_inference"] is False
        overlay = client.get(f"/api/v1/ai-inferences/{inference_id}/mask.png?slice_index=0")
        assert overlay.status_code == 200
        geometry = client.get(f"/api/v1/series/{series_id}/geometry").json()
        record = app.state.repository.get_ai_inference(inference_id)
        mask = app.state.repository.read_image(record["mask_file"])
        assert list(mask.GetSize()) == geometry["dimensions_xyz"]
        assert list(mask.GetSpacing()) == geometry["spacing_xyz_mm"]
        assert list(mask.GetOrigin()) == geometry["origin_lps_mm"]
        assert list(mask.GetDirection()) == geometry["direction_lps"]
        exported = client.post("/api/v1/exports", json={
            "object_type": "ai_inference", "object_id": inference_id, "include_mask": True,
        })
        assert exported.status_code == 200, exported.text
        assert exported.json()["clinical_status"] == "NOT_VALIDATED"


def test_ai_inference_api_reports_missing_model_and_sanitizes_failure(tmp_path):
    empty_registry = ModelRegistry(tmp_path / "empty-weights")
    empty_app = create_app(tmp_path / "empty-storage", model_registry=empty_registry)
    with TestClient(empty_app) as client:
        assert client.get("/api/v1/models").json()["items"] == []
        response = client.post("/api/v1/series/does-not-exist/ai-inferences", json={
            "model_id": "unknown-model", "device": "cpu",
        })
        assert response.status_code == 404

    registry = ModelRegistry(tmp_path / "broken-weights")
    broken_meta = metadata(model_id="broken-model")
    registry.register(broken_meta, lambda: SyntheticAdapter(invalid="shape"))
    app = create_app(tmp_path / "broken-storage", model_registry=registry)
    source = tmp_path / "broken-dicom"
    source.mkdir()
    paths = make_synthetic_dicom_series(source)
    with TestClient(app) as client:
        imported = client.post("/api/v1/studies/import", files=[
            ("files", (path.name, path.read_bytes(), "application/dicom")) for path in paths
        ])
        series_id = imported.json()["series"][0]["id"]
        started = client.post(f"/api/v1/series/{series_id}/ai-inferences", json={
            "model_id": "broken-model", "device": "cpu",
        })
        assert started.status_code == 202
        inference_id = started.json()["id"]
        for _ in range(100):
            result = client.get(f"/api/v1/ai-inferences/{inference_id}").json()
            if result["status"] in {"COMPLETED", "FAILED"}:
                break
            time.sleep(0.02)
        assert result["status"] == "FAILED"
        assert result["metadata"]["error_code"] == "INFERENCE_FAILED"
        assert "path" not in result["metadata"]["error_message"].lower()
