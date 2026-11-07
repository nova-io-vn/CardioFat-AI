# Baseline segmentation protocol

**Status:** Experimental technical baseline; no EAT protocol verified  
**Clinical use:** Not validated and not approved for clinical use

## Algorithm

The baseline computes an inclusive threshold candidate from an already
rescaled HU image and a required, geometry-matched ROI:

```text
candidate = ROI AND (HU >= lower_hu) AND (HU <= upper_hu)
```

Both finite threshold values must be supplied by the caller; no EAT HU range is
defaulted or inferred. The caller must explicitly assert that the image values
are HU. Segmentation does not apply Rescale Slope/Intercept and records that
fact in configuration to prevent double rescaling. Phase 1 loading applies the
per-instance DICOM rescale once before producing its HU image.

Optional 3D binary opening, closing, or largest-component filtering is
available only when explicitly selected. The default is no postprocessing.
Configuration is stored in the result object. Every candidate is labeled
`EXPERIMENTAL`, includes a warning, and remains pending human review.

## Geometry and volume

The candidate mask inherits the input image's full geometry. A volume is
reported only for a 3D mask whose size, spacing, origin, and direction match a
valid reference image:

```text
voxel_volume_mm3 = spacing_x_mm * spacing_y_mm * spacing_z_mm
volume_mm3 = nonzero_voxel_count * voxel_volume_mm3
volume_ml = volume_mm3 / 1000
```

The regular-grid spacing comes from image geometry; SliceThickness is not used
as a substitute. Missing, invalid, or mismatched geometry returns
`INVALID_GEOMETRY` and no physical volume.

## Evaluation restrictions

This baseline has only been exercised using synthetic images and masks. No
performance measurements are reported. Phase 2 determined the supplied
Ground Truth semantics and DICOM/BMP correspondence are unknown, so those
images are ineligible for training, threshold selection, and independent
evaluation until provenance, label semantics, patient-level mapping, and
physical alignment are verified. Empty-mask metric behavior requires an
explicit policy; this helper is not a benchmark protocol or a clinical metric
claim.

Any future research evaluation must also follow
`docs/evaluation/BENCHMARK_PROTOCOL.md`, use eligible patient-level data, and
keep test data out of tuning.
