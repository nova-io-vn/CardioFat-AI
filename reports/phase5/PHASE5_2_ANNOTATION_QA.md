# Phase 5.2 — Annotation Quality Assurance Plan

**Status:** Proposed QA plan. No patient annotations or clinical QA findings were reviewed.

## QA layers

### 1. File and provenance integrity

- Confirm the `.mha` and JSON metadata are both present, format version is supported, IDs are opaque, timestamps are parseable, and annotation/revision/protocol references are populated.
- Confirm version numbers are unique per annotation and parent-version links point to an existing earlier revision; do not rewrite a broken chain silently.
- Confirm each edit creates a new version and the prior mask file/hash remains unchanged. A missing pair or inconsistent metadata is quarantined for investigation.
- Do not treat file hashes as proof of clinical content or identity correspondence.

### 2. Technical mask validation

- Empty mask: flag for reviewer disposition. It can represent a technical failure or a valid absence under an approved protocol; do not automatically reject on its own.
- Unexpected dimensions: error; compare against the source image and inspect import/export history.
- Geometry mismatch (spacing, origin, direction, physical alignment): error/blocker for quantification and reference use. No implicit resampling, translation, or registration.
- Unexpected label values: error until reconciled with the versioned label map.
- Missing/unreadable slices or mask-file corruption: error; check series validation, mask file integrity, and protocol coverage. Do not silently interpolate missing annotations.
- Invalid or incomplete source CT geometry: blocker for physical volume and a geometry-matched reference mask.

### 3. Anatomical review flags

- Disconnected components: display count and location in physical coordinates and flag for expert review. Do not impose an arbitrary component-size or component-count cutoff.
- Implausible volume: compare against case overlays, annotation scope, geometry, and expert-defined plausibility criteria. Numeric bounds are `REQUIRES_EXPERT_CONFIRMATION`; no automatic rejection threshold is specified.
- Missing slices: distinguish DICOM physical-position gaps from omitted annotation coverage. Use DICOM validator warnings and approved slice-inclusion rules; geometry alone cannot determine whether anatomy should be labeled on a slice.
- Boundary inconsistency: review continuity and compartment separation across adjacent slices under the approved anatomical protocol.
- Revision inconsistency: compare each revision to parent; record changed voxel count/regions and reason when supported by tooling. No edit is overwritten.

### 4. Inter-reviewer agreement

When independent expert masks exist, compare on the exact same physical source grid. Candidate descriptive measures include Dice/IoU, surface distance in mm, and physical volume difference/agreement. The expert/statistical lead must choose the primary measures, empty-mask handling, sampling, and acceptable disagreement (`REQUIRES_EXPERT_CONFIRMATION`). Report disagreements and adjudications, not only a consensus result. Agreement does not prove correctness or clinical validity.

## Disposition states

- `PASS_TECHNICAL`: required data/geometry/revision checks pass.
- `REVIEW_REQUIRED`: anatomy or unusual finding needs expert disposition.
- `FAIL_TECHNICAL`: unreadable data, invalid geometry, label-map mismatch, broken revision, or another blocking technical defect.
- `EXCLUDED`: expert/data owner records a reason under approved criteria.
- `PENDING`: required check or approver not yet available.

These QA disposition labels are distinct from the annotation lifecycle statuses (`DRAFT`, `PENDING_REVIEW`, `EXPERT_REVIEWED`, `REJECTED`) and from clinical validation. No status alone makes a mask a gold standard.

## Technical versus clinical validation

Software can verify file readability, mask values, revision metadata, geometry equality, and deterministic volume calculation prerequisites. Only qualified expert review under an approved protocol can assess anatomical interpretation; formal clinical validation requires a separate approved study and is outside this phase.
