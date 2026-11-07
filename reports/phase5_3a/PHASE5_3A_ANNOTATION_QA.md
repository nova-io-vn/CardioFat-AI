# Phase 5.3A — Annotation Quality Assurance

## Technical checks

`run_annotation_qa(case, annotation, source_ct, ...)` combines existing exact-grid validation with case/protocol/revision/review consistency. It checks:

- 3D dimensions and exact size equality.
- Positive finite spacing and valid direction geometry through the ROI geometry foundation.
- Spacing, origin and direction equality against source CT at the established absolute tolerance, with no resampling.
- Binary values 0/1, empty-mask state and voxel count.
- Case/study/series relationship through the opaque manifest references, protocol-version agreement, expected revision if provided, and revision parent continuity.
- Annotation status (`PENDING_REVIEW` or `EXPERT_REVIEWED`) and consistency with manifest review status.
- Physical volume when the source and mask geometry permit it.
- 26-connected component count, occupied-slice count, internal empty-slice gaps, and optional protocol-provided expected slice indices.

Geometry mismatch, invalid labels, inconsistent revisions, or status/protocol mismatch returns `FAILED`; the result is not repaired. Empty masks, disconnected components, slice gaps, and volume values outside an optional expert-supplied review predicate return `REVIEW_REQUIRED`. An unusual finding is not automatically rejected as anatomically wrong.

Missing CT slices remain the responsibility of the Phase 1 DICOM series validation. Whether an empty mask slice is truly missing annotation depends on the approved slice protocol; optional expected indices must come from that approved protocol, never a software default.

## Clinical limits

No plausibility range, minimum component size, component count limit, Dice acceptance threshold, or anatomical rule is embedded. An expert-approved volume review callback may flag cases, but it cannot establish correctness. Technical QA does not substitute for expert review or clinical validation.
