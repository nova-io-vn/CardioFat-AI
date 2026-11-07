# Phase 5.4A - Input Preprocessing

## Implemented contract

- Requires scalar 3D SimpleITK input with valid finite spacing, origin and orthonormal direction.
- Requires explicit HU attestation plus `RESCALE_APPLIED_ONCE_BY_PHASE1`; otherwise rejects the input.
- Copies pixels into contiguous float32 ZYX. It does not apply RescaleSlope/RescaleIntercept.
- Optional HU clipping and standardization are caller/model configuration only. No normalization, HU range, or EAT threshold is selected by default.
- Optional fixed-size overlapping patches are defined in ZYX. If an axis is shorter than the patch, symmetric edge padding is recorded. Logits are averaged in overlaps, then padding is cropped from the class scores.
- Original dimensions and padding transforms are recorded. Result masks inherit the exact source geometry with `CopyInformation`; no resampling, resize, shift, or registration occurs.

## Limits

The adapter currently defines a single-channel 3D score interface. Architecture-specific channel layouts, resampling, model-specific orientation transforms, and training-time normalization must be supplied and independently reviewed before a real adapter is registered. Patch aggregation is a generic software policy, not a model-specific or clinical protocol.
