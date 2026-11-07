# ROI and baseline segmentation architecture

**Phase:** 3 — technical foundation  
**Status:** Implemented and tested on synthetic data only  
**Clinical status:** Not validated; anatomical protocol remains unverified

## Coordinate model

`SimpleITK.Image` is the source of truth for each 3D grid. Its array view is
indexed in `z,y,x` order; image voxel indices are `x,y,z`. Physical points are
mapped from image voxel indices using the image origin, spacing, and direction
matrix. This project uses SimpleITK's LPS physical coordinate convention.
The ROI mask has its own index space and must have exactly the same dimensions
and physical mapping as its reference image. Equal array shape alone is not
registration. No implicit resampling, resizing, translation, or transform is
performed.

ROI crops retain spacing and direction. The cropped origin is obtained by
mapping the crop's starting `x,y,z` voxel index through the source image's
physical transform. Crop bounds are half-open voxel-index ranges.

## Components

- `cardiofat.roi.models`: ROI metadata, source, coordinate convention and
  review status.
- `cardiofat.roi.protocols`: versioned protocol metadata; protocols default
  to `UNVERIFIED`. `VERIFIED` requires source and authorized approval
  references.
- `cardiofat.roi.validation`: non-empty binary mask, dimensions and physical
  geometry checks. A mismatch raises; it is never repaired automatically.
- `cardiofat.roi.mask` and `geometry`: empty masks, explicit ROI construction,
  masking, voxel count, bounding box and geometry-preserving crops.
- `cardiofat.roi.storage`: local MetaImage mask plus JSON metadata. Existing
  outputs are not overwritten. Callers must provide non-identifying opaque
  references only; persisted metadata deliberately omits source patient tags.
- `cardiofat.segmentation.threshold`: explicit inclusive HU interval within a
  required ROI. The caller must explicitly confirm the input is already HU;
  this module never performs rescale.
- `postprocessing`: optional opening, closing or largest-component operation;
  the operation and iteration count are part of the result configuration.
  Default is `none`.
- `volume`: physical mask volume only after valid matching 3D geometry.
- `visualization`: creates an in-memory RGB slice overlay for technical review;
  it does not save images or constitute a clinical viewer.
- `metrics`: binary Dice/IoU helper. Both-empty masks require an explicit
  policy; metrics are not used to establish dataset eligibility.

## Processing flow

```text
Phase 1 HU SimpleITK image
  -> explicitly constructed ROI on exact image grid
  -> caller-supplied HU lower/upper bounds
  -> optional explicitly configured morphology/component filtering
  -> experimental candidate mask
  -> geometry-checked physical volume
  -> optional in-memory slice overlay for human inspection
```

Every baseline result is labeled `EXPERIMENTAL`, includes threshold and
postprocessing configuration, ROI/protocol references, geometry status and a
warning that the anatomical and HU protocols are unverified. It cannot be
marked clinically validated by this implementation.

## Limitations

No cardiac anatomical ROI algorithm, pericardial boundary detector, HU range,
or EAT-specific postprocessing has been selected. Phase 2 found the available
Ground Truth semantics and DICOM/BMP correspondence unknown; neither is used
here. The current overlay is an array helper, not an interactive review UI.
Irregular slice-spacing volumes are not represented by the regular-grid
SimpleITK volume interface used here; Phase 1 refuses uniform reconstruction
when detected. No real patient data has been used for Phase 3 verification.
