"""Synthetic regression tests for the local nnU-Net bridge; no medical fixtures."""
import json
from dataclasses import replace

import numpy as np
import pytest

from cardiofat.inference.local_model import available_devices, registry_from_config
from cardiofat.inference.nnunet import (
    SPACING_PARAMETER,
    NNUNetAdapter,
    file_sha256,
    predict_full_precision,
)
from cardiofat.inference.pipeline import InferenceRequest, run_inference
from cardiofat.inference.preprocessing import PatchConfig
from cardiofat.inference.registry import ModelRegistryError
from tests.test_inference import HU_STATUS, synthetic_volume


class Predictor:
    def __init__(self, **kwargs):
        self.seen = None
        self.options = kwargs

    def initialize_from_trained_model_folder(self, *args, **kwargs):
        pass

    def predict_single_npy_array(self, values, properties, **kwargs):
        self.seen = (values.copy(), properties)
        foreground = (values[0] > 0).astype(np.float32)
        return foreground, np.stack((1 - foreground, foreground))


def test_network_forward_disables_inherited_autocast():
    import torch

    seen = []

    def forward(tensor):
        seen.append((tensor.dtype, torch.is_autocast_enabled("cpu")))
        return tensor @ tensor

    with torch.autocast("cpu", dtype=torch.bfloat16):
        result = predict_full_precision(forward, torch.ones((2, 2), dtype=torch.float16), "cpu")
        assert torch.is_autocast_enabled("cpu")
    assert seen == [(torch.float32, False)]
    assert result.dtype == torch.float32
    assert torch.isfinite(result).all()


def test_local_model_records_float32_precision(artifact):
    _, _, _, config = artifact
    metadata = registry_from_config(config).get_metadata("cardiofat-eat-pilot20")
    assert metadata.configuration["inference_precision"] == "float32"
    assert metadata.configuration["cuda_autocast"] is False


def test_fine_tune_registration_has_distinct_experimental_provenance(artifact):
    _, _, _, config = artifact
    values = json.loads(config.read_text())
    values["model_variant"] = "dataset503-finetune20"
    config.write_text(json.dumps(values))
    metadata = registry_from_config(config).get_metadata("cardiofat-eat-dataset503")
    assert metadata.version == "kaggle-v2-20epochs"
    assert metadata.status.value == "EXPERIMENTAL"
    assert "Dataset503" in metadata.source
    values["model_variant"] = "unrecognized"
    config.write_text(json.dumps(values))
    with pytest.raises(ValueError, match="Unknown local model variant"):
        registry_from_config(config)


def test_unverified_precision_is_rejected(artifact):
    root, checkpoint, checksum, _ = artifact
    with pytest.raises(ValueError, match="float32"):
        NNUNetAdapter(root, checksum, predictor_factory=Predictor).load(
            weight_path=checkpoint, device="cpu", configuration={"inference_precision": "float16"},
        )


@pytest.fixture
def artifact(tmp_path):
    folder = tmp_path / "model/fold_0"
    folder.mkdir(parents=True)
    checkpoint = folder / "checkpoint_final.pth"
    checkpoint.write_bytes(b"synthetic-not-a-checkpoint")
    (folder.parent / "plans.json").write_text("{}")
    (folder.parent / "dataset.json").write_text(json.dumps({"labels": {"background": 0, "EAT": 1, "ignore": 2}}))
    files = {p.relative_to(tmp_path).as_posix(): file_sha256(p) for p in tmp_path.rglob("*") if p.is_file()}
    manifest = tmp_path / "MODEL_ARTIFACT_MANIFEST.json"
    manifest.write_text(json.dumps({"status": "COMPLETED_TECHNICAL_RUN", "files_sha256": files}))
    config = tmp_path / "registration.json"
    config.write_text(json.dumps({"format": "cardiofat-local-nnunet-v1", "artifact_root": str(tmp_path),
                                  "artifact_manifest_sha256": file_sha256(manifest),
                                  "checkpoint_relative_path": checkpoint.relative_to(tmp_path).as_posix()}))
    return tmp_path, checkpoint, file_sha256(manifest), config


def test_adapter_preserves_hu_grid_and_quantification(artifact):
    root, checkpoint, checksum, config = artifact
    adapter = NNUNetAdapter(root, checksum, predictor_factory=Predictor)
    adapter.load(weight_path=checkpoint, device="cpu", configuration={})
    assert adapter._predictor.options["perform_everything_on_device"] is False
    image = synthetic_volume()
    original = np.array(__import__('SimpleITK').GetArrayFromImage(image))
    metadata = registry_from_config(config).get_metadata("cardiofat-eat-pilot20")
    result = run_inference(image, adapter, metadata, InferenceRequest(input_is_hu=True, hu_status=HU_STATUS),
                           source_reference="synthetic", device="cpu")
    values, properties = adapter._predictor.seen
    np.testing.assert_array_equal(values[0], original)
    assert properties["spacing"] == [2.5, 0.8, 0.7]
    assert result.mask.GetOrigin() == image.GetOrigin()
    assert result.mask.GetDirection() == image.GetDirection()
    assert result.mask.GetSpacing() == image.GetSpacing()
    assert result.measurement.volume_ml == pytest.approx(np.count_nonzero(original > 0) * .7 * .8 * 2.5 / 1000)


@pytest.mark.parametrize("available", [True, False])
def test_cuda_is_only_advertised_when_runtime_detects_it(monkeypatch, available):
    import torch

    monkeypatch.setattr(torch.cuda, "is_available", lambda: available)
    assert available_devices() == (("cpu", "cuda") if available else ("cpu",))


@pytest.mark.parametrize("parameters", [{}, {SPACING_PARAMETER: [0, 1, 1]}, {SPACING_PARAMETER: [1, float('nan'), 1]}, {SPACING_PARAMETER: [1, 1, 1], "override": 1}])
def test_adapter_refuses_invalid_spacing_and_overrides(artifact, parameters):
    root, checkpoint, checksum, _ = artifact
    adapter = NNUNetAdapter(root, checksum, predictor_factory=Predictor)
    adapter.load(weight_path=checkpoint, device="cpu", configuration={})
    with pytest.raises(ValueError):
        adapter.predict_scores(np.zeros((2, 3, 4)), parameters)


def test_experimental_weight_checksum_is_enforced(artifact):
    _, checkpoint, _, config = artifact
    registry = registry_from_config(config)
    checkpoint.write_bytes(b"tampered")
    with pytest.raises(ModelRegistryError, match="checksum"):
        registry.load("cardiofat-eat-pilot20", "cpu")


def test_tampered_configuration_is_rejected(artifact):
    root, checkpoint, checksum, _ = artifact
    (checkpoint.parent.parent / "plans.json").write_text('{"changed":true}')
    with pytest.raises(ValueError, match="checksum"):
        NNUNetAdapter(root, checksum, predictor_factory=Predictor).load(weight_path=checkpoint, device="cpu", configuration={})


def test_nonfinite_restored_probabilities_are_rejected(artifact):
    class InvalidPredictor(Predictor):
        def predict_single_npy_array(self, values, properties, **kwargs):
            return np.zeros(values.shape[1:]), np.full((2, *values.shape[1:]), np.nan)

    root, checkpoint, checksum, _ = artifact
    adapter = NNUNetAdapter(root, checksum, predictor_factory=InvalidPredictor)
    adapter.load(weight_path=checkpoint, device="cpu", configuration={})
    with pytest.raises(ValueError, match="valid probabilities"):
        adapter.predict_scores(np.zeros((3, 32, 32)), {SPACING_PARAMETER: (3, .8, .7)})


def test_outer_patching_and_caller_spacing_are_refused(artifact):
    _, _, _, config = artifact
    metadata = registry_from_config(config).get_metadata("cardiofat-eat-pilot20")
    request = InferenceRequest(input_is_hu=True, hu_status=HU_STATUS)
    for invalid in (replace(request, patch=PatchConfig((3, 4, 5))),
                    replace(request, parameters={SPACING_PARAMETER: (1, 1, 1)})):
        with pytest.raises(ValueError):
            run_inference(synthetic_volume(), Predictor(), metadata, invalid, source_reference="synthetic", device="cpu")
