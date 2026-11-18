# Phase 5.4A - Quantification Integration

Inference output is quantified using the existing Phase 3 `measure_mask_volume(mask, source_image)` function. It first verifies both 3D grids and exact dimensions, spacing, origin and direction. The physical voxel volume is `spacing_x * spacing_y * spacing_z`; mask volume is nonzero voxel count times physical voxel volume, converted from mm3 to mL.

A geometry failure causes the inference job to fail before storage as completed. No SliceThickness substitution is introduced. Zero-voxel output is technically measurable as zero on a valid grid, but it is not interpreted as an anatomical conclusion.

Result metadata includes voxel count, voxel volume, mm3, mL and geometry validation. Status remains `EXPERIMENTAL`, review is `PENDING_REVIEW`, expert status is `UNVERIFIED`, and clinical status is `NOT_VALIDATED`.
