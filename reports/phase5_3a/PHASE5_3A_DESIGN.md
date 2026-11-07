# Phase 5.3A — Annotation QA and Pilot Governance Design

**Status:** Implemented as local tooling and tested with synthetic fixtures. No actual pilot manifest or split was created. This is not clinical validation.

## Existing foundations reused

- Phase 1 DICOM series loader/validator: explicit series grouping, pixel metadata validation, physical slice ordering, HU conversion, and regular-grid handling.
- Phase 3 ROI/segmentation: exact-grid validation, explicit experimental baseline, and geometry-gated volume helper.
- Phase 5.1.1 annotations: opaque annotation record, `.mha`/JSON revision import/export, and geometry report.
- Phase 4 repository: local persistence and review workflow prototype. It is single-user and lacks authenticated reviewer identity/role governance.

No existing module was rewritten. New governance services live under `cardiofat/annotations/` and are independent of any real dataset import.

## New services

- `case_manifest.py`: opaque case/study/series references, permission/protocol/annotation/QA/review status, reason code, timestamps, immutable manifest updates, and non-overwriting JSON snapshots. Direct identifier field names are rejected on load.
- `qa.py`: case and annotation consistency, expected revision/protocol/review checks, exact-grid result, binary-mask check, empty-mask flag, 26-connected component count, per-slice occupancy and optional expected-slice/volume-review hooks. No default volume threshold is supplied.
- `agreement.py`: pairwise annotator report for same case, source series, protocol version, confirmed source CT mapping, and exact physical grid. Reports Dice, IoU, voxel counts, physical volumes, absolute/symmetric relative volume differences, mean surface distance, and pooled bidirectional HD95.
- `split.py`: accepts caller-supplied patient-group assignments only, checks coverage, permission, patient leakage, and (for official plans) expert-reviewed/QA-approved cases, all three partition roles, explicit protocol/provenance confirmations, and versioned non-overwriting persistence. It never chooses assignments or a ratio.
- `readiness.py`: explicit case and dataset gates. Any pending/failed prerequisite blocks READY; clinical validation always remains `NOT_VALIDATED`.

## Governance boundaries

Opaque tokens are format-checked, not pseudonymized or authenticated by this package. The authorized data custodian must create them and keep identity linkage outside repository/storage manifests. Confirmation enums and Boolean approvals are caller-provided attestations; the software cannot verify the person, source document, or authority behind them.

The current Phase 2 evidence remains controlling: 878 readable DICOM candidates; 380 instances grouped into 9 valid Study/Series UID groups; 498 instances with malformed required UID fields; 3,468 BMPs; no reliable DICOM/BMP mapping; and GroundTruth-like folder semantics unknown. Those groups are not verified patient counts. No BMP GroundTruth folder is imported or accepted by these services.
