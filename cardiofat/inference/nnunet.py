"""Local nnU-Net bridge using its own preprocessing and inverse transforms."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from importlib import metadata as packages
from pathlib import Path
from typing import Any

import numpy as np

from .progress import ProgressCallback

PINNED_COMMIT = "4d545737e61fffe3399bcca83501e853b8cdec1a"
SPACING_PARAMETER = "_source_spacing_zyx"


def predict_full_precision(predict: Callable[..., Any], tensor: Any, device_type: str) -> Any:
    """Disable inherited AMP for network patches; retain upstream tiling/transforms.

    The local GTX 1650 Ti runtime produced nonfinite probabilities under CUDA
    autocast on a previously working synthetic fixture. Explicit float32 patch
    execution passed the same fixture on CPU and CUDA. Never repair NaN outputs.
    """
    import torch

    with torch.autocast(device_type, enabled=False):
        return predict(tensor.float())


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_model_artifact(root: Path, expected_manifest_sha256: str) -> dict:
    """Verify the operator-pinned artifact before any checkpoint deserialization."""
    root = root.resolve()
    manifest_path = root / "MODEL_ARTIFACT_MANIFEST.json"
    if file_sha256(manifest_path) != expected_manifest_sha256:
        raise ValueError("Model artifact manifest checksum mismatch")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "COMPLETED_TECHNICAL_RUN":
        raise ValueError("Model artifact is not a completed technical run")
    for name, checksum in manifest["files_sha256"].items():
        path = root / name
        if ("\\" in name or ":" in name or ".." in name.split("/") or path.is_symlink()
                or not path.resolve().is_relative_to(root) or file_sha256(path) != checksum):
            raise ValueError("Model artifact file checksum or location mismatch")
    return manifest


class NNUNetAdapter:
    """Consume raw HU ZYX; return probabilities on the exact original array grid.

    The official predictor owns crop, padding, resampling, normalization and
    inverse transforms. Only hash-pinned artifacts produced by the authorized
    training run are supported. No network access or model download occurs.
    """

    def __init__(self, artifact_root: Path, manifest_sha256: str,
                 *, predictor_factory: Callable[..., Any] | None = None) -> None:
        self.artifact_root = artifact_root.resolve()
        self.manifest_sha256 = manifest_sha256
        self._factory = predictor_factory  # Explicit synthetic injection for unit tests only.
        self._predictor = None
        self._progress: ProgressCallback | None = None

    def set_progress_callback(self, callback: ProgressCallback | None) -> None:
        """Attach only for the current serialized inference job, then clear it."""
        self._progress = callback

    def load(self, *, weight_path: Path | None, device: str, configuration: dict[str, Any]) -> None:
        if configuration.get("inference_precision", "float32") != "float32":
            raise ValueError("This local runtime requires float32 network inference")
        manifest = verify_model_artifact(self.artifact_root, self.manifest_sha256)
        if weight_path is None or device not in {"cpu", "cuda"}:
            raise ValueError("A verified local checkpoint and supported device are required")
        weight_path = weight_path.resolve()
        relative = weight_path.relative_to(self.artifact_root).as_posix()
        if relative not in manifest["files_sha256"] or weight_path.name != "checkpoint_final.pth":
            raise ValueError("Only the frozen final checkpoint is supported")
        model_folder = weight_path.parent.parent
        if weight_path.parent.name != "fold_0":
            raise ValueError("The pilot has only fold 0")
        for name in ("plans.json", "dataset.json"):
            if (model_folder / name).relative_to(self.artifact_root).as_posix() not in manifest["files_sha256"]:
                raise ValueError("Model configuration is not covered by the pinned manifest")
        dataset = json.loads((model_folder / "dataset.json").read_text())
        if dataset["labels"] != {"background": 0, "EAT": 1, "ignore": 2}:
            raise ValueError("Unexpected model label mapping")
        if self._factory is None:
            direct = json.loads(packages.distribution("nnunetv2").read_text("direct_url.json") or "{}")
            if direct.get("vcs_info", {}).get("commit_id") != PINNED_COMMIT:
                raise ValueError("The validated nnU-Net source revision is required")
            import torch
            from nnunetv2.inference.predict_from_raw_data import nnUNetPredictor

            if device == "cuda" and not torch.cuda.is_available():
                raise ValueError("CUDA is unavailable")
            owner = self

            class ReportingPredictor(nnUNetPredictor):
                # These hooks are verified against the pinned official source revision.
                def _internal_get_sliding_window_slicers(self, image_size):
                    slicers = super()._internal_get_sliding_window_slicers(image_size)
                    self._done_tiles = 0
                    self._total_tiles = len(slicers)
                    if owner._progress:
                        owner._progress("PREDICTING", 0, self._total_tiles)
                    return slicers

                def _internal_maybe_mirror_and_predict(self, x):
                    value = predict_full_precision(
                        super()._internal_maybe_mirror_and_predict, x, self.device.type,
                    )
                    if owner._progress and self.device.type == "cuda":
                        torch.cuda.synchronize(self.device)
                    self._done_tiles += 1
                    if owner._progress:
                        owner._progress("PREDICTING", self._done_tiles, self._total_tiles)
                    return value

            factory, selected_device = ReportingPredictor, torch.device(device)
        else:
            factory, selected_device = self._factory, device
        predictor = factory(tile_step_size=0.5, use_gaussian=True, use_mirroring=True,
                            # Keep volume accumulators in RAM on small-VRAM GPUs;
                            # the network still runs its sliding-window patches on CUDA.
                            perform_everything_on_device=False, device=selected_device,
                            verbose=False, verbose_preprocessing=False, allow_tqdm=False)
        # Upstream loads a pickle checkpoint here. Integrity/provenance above is
        # mandatory; never accept checkpoint paths from a frontend request.
        predictor.initialize_from_trained_model_folder(str(model_folder), use_folds=(0,),
                                                       checkpoint_name=weight_path.name)
        self._predictor = predictor

    def predict_scores(self, volume_zyx: np.ndarray, parameters: dict[str, Any]) -> np.ndarray:
        if self._predictor is None:
            raise ValueError("Model is not loaded")
        if set(parameters) != {SPACING_PARAMETER}:
            raise ValueError("Only backend-derived physical spacing may be supplied")
        spacing = np.asarray(parameters[SPACING_PARAMETER], dtype=float)
        if spacing.shape != (3,) or not np.isfinite(spacing).all() or np.any(spacing <= 0):
            raise ValueError("Validated source spacing in ZYX order is required")
        values = np.asarray(volume_zyx, dtype=np.float32)
        if values.ndim != 3 or not np.isfinite(values).all():
            raise ValueError("A finite HU volume in ZYX order is required")
        if self._progress:
            self._progress("PREPROCESSING", None, None)
        segmentation, probabilities = self._predictor.predict_single_npy_array(
            values[np.newaxis], {"spacing": spacing.tolist()}, save_or_return_probabilities=True,
        )
        scores = np.asarray(probabilities, dtype=np.float32)
        if self._progress:
            self._progress("RESTORING_GEOMETRY", None, None)
        if (np.asarray(segmentation).shape != values.shape or scores.shape != (2, *values.shape)
                or not np.isfinite(scores).all() or np.any(scores < 0) or np.any(scores > 1)
                or not np.allclose(scores.sum(axis=0), 1, atol=1e-3)):
            raise ValueError("nnU-Net output was not restored to the source grid or valid probabilities")
        return scores
