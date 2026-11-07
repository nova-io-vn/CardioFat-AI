# Phase 5.2 — Patient-Level Dataset Split Plan

**Status:** Strategy only. No split manifest was created because verified labels, authorized cohort, and reliable patient linkage are not established.

## Governing unit and leakage controls

- Split at the patient level, never at the slice level.
- All studies, series, reconstructions, repeat scans, annotation revisions, and derived images from one person must stay in one partition.
- Resolve grouping through a restricted data-custodian linkage. Study/Series UIDs or internal case codes alone must not be assumed to equal a patient identity.
- Detect duplicate images/masks and related derived files before freezing partitions; keep duplicates and source lineage in one partition.
- Exclude unresolved identity groups from formal train/validation/test assignment until safely resolved. Do not split ambiguous cases by filename or image count.

## Partition roles

| Partition | Permitted role | Controls |
|---|---|---|
| Training | Fit model parameters using approved labels | No held-out validation/test patients; version labels and preprocessing. |
| Validation | Select architecture/configuration, thresholds and checkpoints | Patient-disjoint from training; never use independent test feedback for tuning. |
| Independent test | Final frozen evaluation only | Freeze patient manifest, labels, metrics and analysis plan before inference; no tuning or selective case removal after results. |

No percentage or patient count is prescribed. The biostatistician/clinical lead must approve cohort size, allocation, stratification factors, and whether an independent test cohort is feasible. If a cohort is too small for a defensible holdout, keep the pilot as annotation/protocol development and plan a separately governed future cohort or patient-level cross-validation with a nested/tightly isolated model-selection procedure. Do not relabel cross-validation as independent testing.

## Split creation and freezing

1. Freeze eligible case list, dataset version, protocol version, annotation revision, and patient grouping before model development.
2. Assign entire patient groups using a documented reproducible seed/algorithm. If stratification is required, expert/statistical approval is needed and strata must not disclose sensitive data.
3. Store a restricted manifest with opaque patient-group tokens and a separate non-identifying export with case token, partition, eligibility, and version references. Direct identifiers and re-identification keys remain outside the repository.
4. Run a validator that asserts each patient token appears in one partition only and related studies/derived files remain co-located.
5. Version and freeze the independent test manifest. Any change requires a documented new dataset/split version and rationale; never silently move cases after reviewing model results.
6. Track exclusions and technical failures with reason codes; report all cases in cohort flow and do not silently drop failed cases.

## Current readiness

Current evidence does not support a split: the dataset contains 878 readable DICOM files, with 380 instances in 9 valid Study/Series UID groups and 498 instances with malformed required UIDs according to Phase 2; these are not verified patient counts. The BMP categories do not have established DICOM correspondence or verified EAT semantics. Therefore no existing case is currently eligible for supervised model split assignment. No model metrics are reported.
