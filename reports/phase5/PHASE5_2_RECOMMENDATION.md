# Phase 5.2 — Recommendation

## Decision

Phase 5.2 deliverables are planning templates only. **Do not begin patient annotation yet** until there is documented data-use authorization and an expert-approved EAT protocol. Existing GroundTruth-named BMP folders remain excluded as reference masks because their local semantics and DICOM alignment are unverified.

## Workflow readiness

Phase 5.1.1 provides useful primitives for binary 3D masks: non-overwriting revisions, `.mha` plus JSON import/export, and exact-grid geometry checks. It does not provide an authenticated multi-reviewer workbench, enforced role-based state transitions, data-custodian identity linkage, protocol approval governance, structured anatomical uncertainty tools, a split-manifest service, or a full annotation adjudication dashboard. Current UI/API review state must not be assumed to satisfy these governance needs.

## Required expert/data-owner decisions

1. Confirm dataset authorization, permitted use, local storage, retention, and access responsibilities.
2. Approve EAT boundary definition and handling of adjacent fat compartments and uncertain anatomy.
3. Approve eligible CT acquisition/reconstruction criteria and slice extent rules.
4. Decide whether/how HU information supports annotation; approve any numeric HU policy with evidence. None is specified here.
5. Approve binary/multiclass label mapping and uncertainty representation.
6. Define reviewer qualifications, independent annotation fraction, adjudicator role, disagreement measures, and QA acceptance criteria.
7. Define pilot size and selection method, then establish safe patient-level linkage and split feasibility with a statistician.

## Next step

Have the clinical/domain experts and data owner complete and approve `PHASE5_2_EAT_ANNOTATION_PROTOCOL_TEMPLATE.md`. After approval, execute the pilot workflow only on authorized cases, in protected local storage, with the data custodian assigning opaque codes. Do not start model training or create a formal benchmark until annotation QA and patient-level split gates pass and the user explicitly approves the next phase.

## Evidence boundary

No patient DICOM/BMP was accessed, modified, or uploaded in this phase. No model was trained and no performance metrics were calculated. Synthetic software checks, where run, establish only implementation behavior; they do not establish anatomical correctness, inter-reviewer agreement, or clinical validity.
