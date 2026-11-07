# Phase 5.3A — Dataset Split Governance

## Assignment model

`SplitAssignment` binds an opaque case ID and data-custodian-provided patient-group token to one of `TRAINING`, `VALIDATION`, or `INDEPENDENT_TEST`. The module validates caller assignments; it does not randomize, stratify, infer identities, or select a ratio.

An official split requires:

- Every manifest case assigned exactly once and no unknown case IDs.
- Confirmed data permission for every case.
- A single partition per patient-group token.
- All three partition roles represented.
- Every case marked expert-reviewed, QA-passed and review-approved.
- Explicit expert-protocol confirmation and verified annotation provenance attestations.
- A versioned dataset and split identifier.

Invalid official plans raise an error and cannot be persisted. Draft plans are visibly non-official and their validation report may contain errors/warnings. Saved manifest snapshots refuse overwrite. The data custodian must ensure patient-group tokens are opaque and stable across all studies/series; token syntax checks cannot prove anonymization.

## Leakage controls

All studies, reconstructions, repeated acquisitions, derived images, slices, masks, and revisions from one patient remain in one partition. Duplicate content and source lineage must be resolved before freezing. The validator rejects a patient token appearing across partitions, missing/duplicate case assignments, and unauthorized cases. Independent test membership is frozen before model selection and cannot be used for tuning.

No percentage is prescribed. If the available cohort cannot support all roles, do not force a split. Keep the pilot as protocol development or obtain a separately governed cohort; do not call cross-validation an independent test.

## Current status

No actual split was created. Phase 2’s nine valid Study/Series groups are not a confirmed patient count, 498 DICOM instances have malformed required UID fields, patient linkage has not been resolved for this task, and reference annotations remain unverified. These data cannot currently pass the official split gate.
