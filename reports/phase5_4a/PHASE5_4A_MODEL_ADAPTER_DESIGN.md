# Phase 5.4A - Model Adapter Design

## Status

A framework-neutral adapter contract, metadata model, local registry and explicit loader are implemented. No production model is registered. Synthetic adapters are defined only in tests.

## Contract

`SegmentationModelAdapter` exposes `load(weight_path, device, configuration)` and `predict_scores(volume_zyx, parameters)`. Inputs are contiguous float32 ZYX HU arrays; outputs must be finite numeric CZYX scores with class count and patch dimensions matching metadata. The pipeline maps `argmax` indices to the model's declared output label values and extracts the declared target label.

## Metadata and registry

Metadata records ID, name, version, architecture, output labels, target label, status, source/license, supported CPU/CUDA devices, input requirements, preprocessing, model configuration, weight path/checksum, and fixed clinical status `NOT_VALIDATED`. Public API metadata never includes the weights path.

`AVAILABLE` registration requires a local weights file below the configured model root, SHA-256, source, and license. The checksum is verified before use. Path traversal is rejected. There is no network loader or download path. `DISABLED` models cannot load. Device selection is checked against model metadata; the adapter receives the requested device and is responsible for backend-specific runtime checks.

## Current registry

The application default registry contains no models. No architecture/weights were selected because existing project documentation leaves architecture selection pending and Phase 2/5.3A has no approved EAT reference labels or operational expert protocol. The proposed model-card ID in documentation is not treated as a registered checkpoint.
