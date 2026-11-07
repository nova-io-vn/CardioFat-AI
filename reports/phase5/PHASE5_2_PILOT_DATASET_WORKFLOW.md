# Phase 5.2 — Pilot Dataset Workflow

**Status:** Proposed workflow. No patient data were accessed and no pilot cases were selected in this phase.

## Entry gate

Before any case is opened, the data owner must document authorization, permitted purpose, local storage/access controls, retention rules, and authorized reviewer roles. A clinical/domain expert must approve an operational annotation protocol version. If either gate is missing, stop before patient data access. Existing BMP GroundTruth-named folders are not reference labels and are excluded.

## Case selection and identity protection

1. Define pilot selection criteria with the clinical lead and data owner (for example, the intended acquisition types and technical coverage); do not choose a case count, clinical threshold, or representativeness claim without their approval.
2. Select only cases with documented use authorization. Record inclusion/exclusion reasons in an access-controlled manifest.
3. A designated data custodian assigns a random opaque internal case code. Store any linkage to source patient identity separately under restricted access; never put the linkage or direct identifiers in repository reports, annotation JSON, logs, or Git.
4. Keep all studies and series from the same person linked for leakage prevention, using the custodian-controlled mapping. An unresolved patient relationship is a blocker for splitting and evaluation.
5. Pilot cases used to refine the annotation protocol are development cases; do not later present them as an untouched independent test cohort.

## Per-case processing and annotation sequence

1. **Register source:** assign case/study/series opaque references and record source dataset/version and authorization reference outside public logs.
2. **Verify series:** use Phase 1 discovery, metadata, validation, and loader. Require one intended CT series; explicitly address malformed UIDs, duplicate SOP/physical positions, incomplete coverage, unsupported multi-frame data, inconsistent dimensions/orientation, and irregular spacing. Never silently skip slices.
3. **Verify HU:** inspect per-instance rescale metadata and the Phase 1 conversion path; confirm conversion is applied exactly once. Record conversion method and validation result, not identifying headers.
4. **Verify geometry:** record size, spacing, origin, direction, coordinate convention, physical slice positions, and validation status. Do not substitute SliceThickness for measured spacing.
5. **Annotate:** use only an approved protocol version. Save the initial annotation as a new versioned mask with status `DRAFT`, then submit as `PENDING_REVIEW` per the approved workflow.
6. **Review:** qualified reviewer records a pseudonymous reviewer code and role; review mask/CT overlays, slice coverage, uncertainty flags, and technical QA. Revisions create new immutable versions. `EXPERT_REVIEWED` means the workflow review was recorded, not that the mask is clinically validated.
7. **Validate mask:** run the annotation geometry report against the source CT. Require dimensions, spacing, origin, direction and physical grid match. Resolve failure by returning to source and creating a corrected revision through the approved editor; never automatically resize, shift, register, or overwrite.
8. **Close case:** preserve original CT read-only, retain all annotation revisions and review decisions, document exclusions, and export a non-identifying manifest/provenance record to approved protected storage.

## Pilot dataset manifest (restricted local storage)

Suggested fields: opaque case code, opaque study/series references, patient-group token held or derived under custodian controls, acquisition/series eligibility flags, source dataset version, authorization reference, HU status, geometry status, protocol ID/version/status, annotation revision/status, reviewers as pseudonymous codes, QC flags, exclusion reason code, and split assignment/version when established. Do not include raw patient identifiers or direct DICOM UIDs in shared manifests.

## Acceptance for a technically prepared pilot case

- Authorization and approved protocol are documented.
- Patient linkage is resolvable by the custodian for grouping without exposing identity.
- Selected series passes defined DICOM, HU, and geometry gates or has a documented exclusion.
- Annotation provenance and revision chain are complete.
- Mask is geometrically aligned and review status is recorded.
- Outstanding anatomical uncertainty and QC flags are dispositioned by the expert workflow.
- Source data remains unchanged.

Passing these checks means the case is technically prepared for the next approved research step; it is not a statement that the mask is a validated clinical reference.
