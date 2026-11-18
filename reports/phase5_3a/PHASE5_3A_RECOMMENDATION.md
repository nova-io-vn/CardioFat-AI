# Phase 5.3A — Recommendation

## Result

Software now supports opaque pilot case manifests, technical annotation QA, pairwise inter-annotator agreement on a caller-confirmed shared CT grid, patient-level split validation, and explicit readiness gates. No real cases were loaded or approved, no official split was created, and no model metrics were calculated.

## Current gate status

The existing local dataset is **not ready** for pilot annotation or model development on currently verified evidence. Phase 2 found direct identifiers in DICOM metadata, malformed required UIDs in 498 readable instances, no reliable DICOM/BMP correspondence, and unknown semantics/provenance for all three GroundTruth-named BMP folders. The latter remain excluded as EAT references. No dataset-use authorization or expert-approved operational EAT protocol was supplied for this phase.

## Unresolved decisions

- Data owner: usage authorization, permitted purpose, storage/retention and access approval.
- Clinical/domain experts: EAT boundary, eligible CT acquisitions, superior/inferior extent, HU policy, uncertainty conventions, label map, reviewer qualifications, adjudication, QA limits, and any interpretation thresholds.
- Data custodian: safe identity-to-opaque-token linkage and patient grouping.
- Statistical lead: pilot size and selection, split feasibility, agreement sampling/metrics, and any acceptance criteria.

## Suggested Phase 5.3B

After those approvals, consider implementing an authenticated review/audit workflow and controlled manifest persistence, then conduct a small authorized annotation pilot strictly under the signed protocol. First validate import/export, reviewer attribution, revision lineage and QC dispositions on approved cases. Keep the pilot separate from any future independent test cohort. Do not start model training until verified reference labels and patient-level partition governance pass. Phase 5.3B is not started here.

## Evidence boundary

Synthetic software tests demonstrate only deterministic code behavior for known masks/geometry/statuses. They do not verify patient data eligibility, annotation quality, EAT anatomy, inter-reviewer acceptability, model performance, or clinical validity. Clinical validation remains `NOT_VALIDATED`.
