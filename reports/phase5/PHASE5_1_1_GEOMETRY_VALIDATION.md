# Phase 5.1.1 — Annotation Geometry Validation

## Checks implemented

`validate_annotation(annotation, source_ct)` returns an `AnnotationValidationReport` for each validation call. It reports overall validity, geometry status, voxel count, individual dimensions/spacing/origin/direction comparisons, physical alignment, and explicit errors.

The source CT and mask must both be 3D and have valid physical geometry. Validation checks:

1. Dimensions are exactly equal.
2. Spacing values match with absolute tolerance `1e-5` mm (no relative tolerance).
3. Origin values match at the same tolerance.
4. Direction matrix entries match at the same tolerance.
5. Their physical voxel-to-coordinate mapping is therefore the same under these checks.
6. Mask values are binary 0/1 and mask is non-empty.

Invalid dimensions, spacing, origin or direction are errors. The validator does not resample, shift, register, resize or repair a mask. Validation of physical alignment is limited to grid metadata equality and geometry validity; it is not an anatomical correctness assessment.

## Format import/export validation

Import verifies the documented format marker, colocated safe mask filename, recorded dimensions/spacing/origin/direction against the `.mha` content, and then compares the loaded mask grid against the caller-supplied CT. Export refuses invalid annotations and refuses to overwrite a revision.

## Verification evidence

Synthetic tests cover matching geometry, dimensions mismatch, spacing mismatch, origin mismatch, direction mismatch, empty masks, binary round-trip, revision immutability and overwrite rejection. No patient DICOM/BMP was used. Real-data mask alignment has not been tested.
