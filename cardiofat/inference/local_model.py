"""Explicit local registration of the owner-trained experimental nnU-Net."""

from __future__ import annotations

import json
from pathlib import Path

from .models import ModelMetadata, ModelStatus
from .nnunet import PINNED_COMMIT, NNUNetAdapter, file_sha256, verify_model_artifact
from .registry import ModelRegistry


def available_devices() -> tuple[str, ...]:
    """Expose CUDA only when the installed PyTorch runtime detects it."""
    try:
        import torch
    except ImportError:
        return ("cpu",)
    return ("cpu", "cuda") if torch.cuda.is_available() else ("cpu",)


def registry_from_config(config_path: Path) -> ModelRegistry:
    """Read an operator-owned config; no paths originate in an HTTP request."""
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("format") != "cardiofat-local-nnunet-v1":
        raise ValueError("Unsupported local model registration format")
    root = Path(config["artifact_root"]).expanduser()
    if not root.is_absolute() or str(root).startswith("\\\\"):
        raise ValueError("Only explicit local model storage is supported")
    root = root.resolve()
    manifest_sha256 = config["artifact_manifest_sha256"]
    manifest = verify_model_artifact(root, manifest_sha256)
    checkpoint_name = config["checkpoint_relative_path"]
    if checkpoint_name not in manifest["files_sha256"]:
        raise ValueError("Checkpoint is not covered by the frozen artifact manifest")
    checkpoint = (root / checkpoint_name).resolve()
    if checkpoint.name != "checkpoint_final.pth" or checkpoint.parent.name != "fold_0":
        raise ValueError("The frozen final checkpoint from fold 0 is required")
    plans = json.loads((checkpoint.parent.parent / "plans.json").read_text())
    normalization = plans.get("foreground_intensity_properties_per_channel", {})
    variant = config.get("model_variant", "pilot20")
    if variant == "pilot20":
        model_id, name, version = "cardiofat-eat-pilot20", "CardioFat EAT Pilot", "20epochs-20261107"
        source = "Owner-trained EXP-NNUNET2DPILOT-20261107-001; Visual Lab Cardiac Fat Database"
    elif variant == "dataset503-finetune20":
        model_id = "cardiofat-eat-dataset503"
        name, version = "CardioFat EAT Dataset503 Fine-tune", "kaggle-v2-20epochs"
        source = "Owner-trained Dataset503, Kaggle Version 2; Visual Lab derivatives and reviewed masks"
    else:
        raise ValueError("Unknown local model variant")
    record = ModelMetadata(
        model_id=model_id, name=f"{name} (EXPERIMENTAL)",
        version=version, architecture="nnU-Net 2D PlainConvUNet",
        output_labels=(0, 1), target_label=1, status=ModelStatus.EXPERIMENTAL,
        weight_path=checkpoint.relative_to(root).as_posix(), weight_sha256=file_sha256(checkpoint),
        source=source,
        license="Architecture Apache-2.0; dataset attribution required; redistribution terms require review",
        supported_devices=available_devices(),
        input_requirements={"preprocessing_owner": "adapter", "array_order": "ZYX", "input_units": "HU",
                            "acquisition_domain": "Source non-contrast cardiac CT research cohort"},
        preprocessing={},
        configuration={"nnunet_source_commit": PINNED_COMMIT, "fold": 0,
                       "inference_precision": "float32", "cuda_autocast": False,
                       "checkpoint": "checkpoint_final.pth", "configuration": "2d",
                       "artifact_manifest_sha256": manifest_sha256,
                       "normalization": normalization, "full_volume_reference_eligible": False},
        segmentation_type="EAT",
    )
    registry = ModelRegistry(root)
    registry.register(record, lambda: NNUNetAdapter(root, manifest_sha256))
    return registry
