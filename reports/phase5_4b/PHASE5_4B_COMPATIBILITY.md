# Phase 5.4B — Compatibility with CardioFat AI

## Existing adapter contract

The inspected Phase 5.4A path is:

1. ModelRegistry loads a local adapter/checkpoint and verifies weight path containment/checksum for AVAILABLE models.
2. prepare_hu_volume requires scalar 3D SimpleITK input, valid geometry, and explicit Phase 1 HU attestation; it creates a contiguous float32 ZYX array without applying rescale slope/intercept.
3. SegmentationModelAdapter.predict_scores receives float32 ZYX and returns finite scores (classes, z, y, x).
4. The pipeline optionally tiles fixed ZYX patches, averages overlapping class scores, maps argmax to declared integer labels, and selects one target label.
5. It crops recorded edge padding, creates a binary mask with the source volume's exact dimensions/spacing/origin/direction, checks physical volume using Phase 3, and stores an immutable result.

The API accepts a volume-level model ID/device/config. It does not expose model-specific image transforms to the frontend.

## Compatibility matrix

| Model class | HU preprocessing | Dimensions/spacing | Physical geometry and restoration | Patch inference | Label map | Quantification | Result |
|---|---|---|---|---|---|---|---|
| Direct 3D EAT model trained on compatible CT | Feasible only if model's actual input normalization/channels are matched; no second rescale | Current whole-volume input supports varying dimensions only if model itself is fully convolutional; spacing-specific models may require resampling | Same-grid outputs are handled. Resampling/cropping/orientation transforms need explicit inverse transform before source-grid assignment | Generic overlap tiling is available; patch size/overlap must match training and model receptive field | Direct EAT class maps cleanly if exact model label semantics are documented | Reuses physical voxel volume after exact grid check | Best shape-level fit, but no public weights candidate meets readiness |
| 2.5D neighboring-slice EAT/pericardium model | Requires exact published windowing/channels inside a custom adapter; avoid applying a display window to HU silently | Slice-by-slice input can handle variable Z only with a defined context policy; XY size constraints still apply | Must account for slice direction, end slices, and original geometry; current array is ZYX | Generic patches may cut neighboring-slice context at patch boundaries unless adapter handles halo/context | Could return pericardium or EAT scores depending on model; target must be explicit | Only direct EAT labels can be quantified as EAT | Requires a specialized adapter, not a drop-in checkpoint |
| 2D AV-level EAT model | Model-specific 2D preparation required | Outputs one slice/region rather than a full 3D mask | Current pipeline assumes full 3D output and would otherwise incorrectly create a whole-volume mask or volume | Not a fit for 3D patch interface | Label may be EAT but slice-limited | Area can be measured; whole-heart volume cannot be inferred from one slice | Not compatible with intended full-volume EAT quantification |
| Pericardium/heart segmentation | Input may be HU CT but exact model-specific normalization still required | General models may resample/crop according to model task; must reverse-map | Pericardium mask must return on exact source grid. If that cannot be proven, reject it | Often uses model-specific low-resolution/coarse-to-fine or ROI processes | Output label must stay typed as pericardium/heart | A pericardium volume is not EAT volume | Auxiliary ROI only; current UI/result pathway assumes an AI mask/volume as EAT, so semantic typing/UX gate would be needed before exposing it |
| Generic fat segmentation | May predict fat by attenuation or learned classes | General body CT differs from cardiac CT protocol/contrast | Grid restoration still required | Varies | Fat class lacks EAT compartment semantics | Total/general fat volume is not EAT volume | Not an EAT substitute |

## Specific pipeline gaps for candidate adapters

- The current PreprocessingConfig supports optional HU clip and normalization, but not a general model-specific spacing resampler/orientation transform with fully persisted invertible affine bookkeeping. A model that requires resampling cannot be safely squeezed into the current no-resampling path by merely resizing a score array.
- PatchConfig uses fixed voxel patch size and overlap, not physical millimeter patches. It is suitable only when its voxel-scale assumptions match the checkpoint's validated input protocol.
- The adapter contract takes no geometry object directly. This is adequate for a same-grid voxelwise network if preprocessing leaves the array grid intact; it is insufficient as a standalone contract for transformations that change grid/axis semantics.
- A 2D or 2.5D adapter must define slice context, edge handling, orientation, channels, and complete Z stack reconstruction. Current pipeline validates a 3D score volume but does not enforce a 2.5D context protocol.
- ModelMetadata uses generic target_label and the UI presents inference volume as EAT. Before loading a pericardium/heart model, target semantics and measurement labels must be typed so a structure mask cannot be mislabeled as EAT.
- The current inference result is a binary mask for one declared label. It does not preserve a multi-label source output as a first-class result.
- Medical image physical geometry is copied from the input after inference. That is correct only for same-grid predictions or when a separately validated inverse mapping has already restored predictions to the source grid. The pipeline must not conceal an untracked transform.

## Feasible integration path (not an implementation decision)

For a future direct, same-grid 3D EAT checkpoint: implement one model-specific adapter to load the approved framework state, batch/channel-wrap ZYX into the model's expected tensor, run inference, and return per-class CZYX scores in the original ZYX grid. Set metadata only after checking source, weights checksum, target labels, preprocessing and license. If the model requires resampling, first add a tested transform object that records source/reference geometries and restores masks through a validated inverse transform; do not resize logits to fit.

For a pericardium model: keep it as a separately named anatomical auxiliary output. A later, expert-approved EAT derivation stage would need a protocol-confirmed inner boundary, slice coverage, HU policy and a physical-grid-preserving intersection. No EAT threshold or anatomical rules are selected by this report.

No candidate should be added to the production/default registry based solely on this literature search.
