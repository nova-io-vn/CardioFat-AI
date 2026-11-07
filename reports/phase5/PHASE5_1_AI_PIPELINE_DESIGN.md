# Phase 5.1 — Proposed AI Pipeline Design

**Status:** Design only. Existing Phase 1–4 services remain unchanged in this phase.

## End-to-end flow

```text
DICOM files
  → series discovery and UID validation
  → selected-series geometry/pixel validation
  → stored pixels decoded and HU rescale applied exactly once
  → HU volume + source geometry (LPS)
  → expert-approved anatomical ROI / annotation protocol
  → model-specific derived preprocessing with recorded transforms
  → inference (logits/probabilities and candidate mask)
  → inverse transform to source grid; reject if exact mapping cannot be established
  → explicitly configured postprocessing (or none)
  → geometry validation and physical volume calculation
  → human review and immutable revisions
  → provenance-preserving export
```

## Stage contracts

| Stage | Inputs | Outputs / required checks |
|---|---|---|
| Discovery | User-selected local directory or controlled import | Sanitized study/series candidates; invalid UID, unreadable file, duplicate SOP, and multi-series conditions are explicit. No patient identifiers to UI/logs. |
| Series validation | Candidate series | One selected series; consistent dimensions/orientation, valid pixel data, unique physical positions and supported single-frame arrangement. Reject unsupported or ambiguous cases; do not silently skip slices. |
| HU conversion | pydicom stored pixel arrays and per-slice slope/intercept | Floating-point HU array and conversion provenance. Apply `HU = stored × slope + intercept` once per slice. Do not use a library-rescaled array as input to a second rescale. Window/level is presentation-only. |
| Geometry | Ordered slices and DICOM physical metadata | Source volume with dimensions, spacing, origin, direction, coordinate system, slice locations and validation status. Existing loader uses physical projection order and rejects irregular/duplicate geometry. |
| ROI/protocol | Source volume plus expert-defined protocol/manual ROI | ROI mask on exact source grid, protocol/version/status, source and review status. Do not invent a fixed region or infer pericardium from HU. |
| Model preprocessing | HU volume, ROI, frozen preprocessing config | Derived tensor plus a fully recorded transform chain (orientation, spacing, crop/pad, intensity handling). No windowed screenshots as model input. No unrecorded normalization or resampling. |
| Inference | Tensor, model/checkpoint/version, config | Logits/probability map and candidate mask, all linked to source series, ROI/protocol, preprocessing provenance and runtime. Output status remains experimental/pending review. |
| Inverse mapping | Candidate output and transform record | Mask mapped to source voxel grid with dimensions, spacing, origin, direction checked. If the inverse transform is not validated or exact alignment cannot be proven, reject rather than resize/shift/register silently. |
| Postprocessing | Source-grid candidate mask and explicit parameters | Optional derived mask and complete operation record. Do not overwrite raw model output. |
| Quantification | Valid source-grid binary mask and validated source geometry | Voxel count and physical volume; require consistent supported geometry. For regular spacing: `mm³ = count × sx × sy × sz`, `mL = mm³ / 1000`. Do not substitute SliceThickness for verified slice spacing. |
| Review/export | Immutable prediction, revisions, reviewer action | Separate model prediction, human-edited revisions and review state; export mask plus geometry, config, provenance and non-identifying manifest. ACCEPT does not confer expert verification or Ground Truth status. |

## Reuse and missing inference interface

Reusable foundations include the Phase 1 pydicom/SimpleITK loader and HU conversion, Phase 1 geometry/validation, Phase 3 exact-grid ROI model/validation and experimental threshold result model, and Phase 4 storage/review/export services. The current threshold service is not a general model inference adapter. A later implementation should add a narrow inference interface accepting an HU image, exact-grid ROI and explicit model/preprocessing configuration, and returning source-grid probability/mask objects with immutable provenance. Do not rewrite the completed DICOM and ROI foundations merely to introduce model inference.

Current data geometry is anisotropic (reported in-plane approximately 0.26–0.39 mm and z about 3 mm). Therefore any model resampling, patch design or 2D/2.5D/3D selection must be explicit, recorded, and evaluated for source-grid restoration. The current environment has no CUDA device, which constrains practical 3D training but does not itself dictate the clinical architecture.

## Data and privacy boundaries

- Keep original DICOM read-only; write derived volumes, tensors, predictions and revisions only to configured protected storage.
- Keep identifiers out of API responses, filenames, manifests, logs and audit records. Use an access-controlled local mapping if patient-level grouping needs a stable key.
- No external inference/API calls with patient data.
- Maintain separate source image, baseline/model output, human revision, and any future approved reference labels.
- Record dataset/source version, series reference, geometry, HU conversion, transforms, model/checkpoint, config, protocol version, code version and timestamp.
- No predictions or experimental masks become labels automatically.
