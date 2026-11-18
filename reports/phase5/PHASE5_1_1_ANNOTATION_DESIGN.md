# Phase 5.1.1 — Annotation Data Design

## Scope and status

This tooling prepares a versioned, geometry-checked annotation record. It does not define EAT boundaries, approve a protocol, or certify a reference mask. Existing BMP GroundTruth folders remain unverified and are not imported by this tooling automatically.

## Data model

`cardiofat.annotations.Annotation` records:

- Opaque internal `case_id`, `study_reference`, `series_reference`, and `annotation_id` tokens. The software does not resolve these to DICOM identifiers or patient identity.
- Positive integer revision `version` and optional `parent_version`.
- Binary SimpleITK 3D mask.
- `DRAFT`, `PENDING_REVIEW`, `EXPERT_REVIEWED`, or `REJECTED` status.
- Optional reviewer role and pseudonymous reviewer token. `EXPERT_REVIEWED` requires both fields, but the software cannot authenticate the reviewer or their authority.
- Protocol version; default/unknown value is `UNVERIFIED`.
- Creation and modification timestamps (UTC).
- Geometry validation status (`NOT_CHECKED`, `VALID`, `INVALID`).
- Fixed `clinical_validation_status=NOT_VALIDATED`; code rejects attempts to assert clinical validation.

Status is a workflow record only. Saving, importing, or assigning `EXPERT_REVIEWED` does not certify protocol correctness, establish Ground Truth, or imply clinical validation.

## Revision behavior

`create_revision` returns a new annotation object with incremented version and parent link while leaving the original record and mask untouched. Export uses distinct `<annotation_id>_vNNNN.mha` and matching JSON names; existing files cause an error instead of overwrite. This is immutable-file behavior, not a secured multi-user audit store.

## Format

Mask storage is compressed MetaImage `.mha`, which carries image dimensions and physical geometry. A colocated UTF-8 JSON file (`cardiofat-annotation-v1`) carries non-identifying provenance and repeats dimensions, spacing, origin, direction, coordinate convention and status. Import verifies metadata against the mask file and then validates the complete mask grid against the supplied source CT. No resampling or repair occurs. Keep the pair together; do not edit mask metadata externally without revalidation.

## Protocol boundary

The protocol version field records an externally defined version; `UNVERIFIED` is used when none has been approved. No anatomical boundary, slice range, or HU threshold is introduced here. An expert-reviewed mask is not automatically an approved research reference standard.
