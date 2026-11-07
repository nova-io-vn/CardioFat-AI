# Phase 5.1 — Proposed Evaluation Protocol

**Status:** Prospective protocol design only. No reference annotations were accepted and no performance metric was calculated.

## Preconditions

Do not compute segmentation performance until all of the following are documented and approved:

1. Source CT-to-reference mapping at series and physical slice/voxel level.
2. Expert-approved EAT definition and annotation protocol, including label values and slice extent.
3. Reference masks with provenance, reviewer status, geometry and version.
4. Explicit policies for uncertain boundaries, empty references, incomplete series and excluded cases.
5. Use authorization and a patient-level case linkage/split process.

BMPs in current GroundTruth-named folders do not satisfy these preconditions on current evidence.

## Cohort and leakage control

- Patient is the primary split and statistical unit. All studies/series/slices from one person belong to one split.
- Use a protected identity linkage mechanism under approved access; do not place direct identifiers in project manifests or logs. If identity cannot be reliably resolved, exclude the ambiguous cases from split-based evaluation until resolved.
- Freeze and version a patient-level manifest before model development. Separate train, validation and held-out test by patient. Do not tune thresholds, preprocessing, checkpoints or postprocessing on the test set.
- Detect exact duplicate files/content across categories and ensure linked duplicates or same-patient data cannot cross splits. Preserve provenance; do not silently delete duplicates.
- If external data are later used, report source and protocol differences and keep external evaluation separate from internal tuning.
- Record all eligible, excluded, failed and incomplete cases with non-identifying reason codes; do not silently drop failures.

## Metrics and reporting

Calculate metrics per case first, then summarize across patients with the aggregation method and sample counts stated. Avoid treating slices as independent observations.

- **Dice:** `2|P∩R|/(|P|+|R|)` for prediction `P` and reference `R`.
- **IoU:** `|P∩R|/|P∪R|`.
- **Sensitivity/recall:** `TP/(TP+FN)`.
- **Precision:** `TP/(TP+FP)`.
- State the pre-specified handling for empty prediction/reference pairs and zero denominators; do not silently assign Dice 1 or 0. Report such cases separately and follow the approved benchmark policy.
- **False-positive/false-negative regions:** report voxel burden and connected-region counts/locations in physical space where meaningful, with component definition and connectivity fixed in advance. Review clinically important failures qualitatively without exposing identities.
- **Absolute volume error:** `|predicted mL − reference mL|` per case, using validated physical geometry for both masks.
- **Relative volume error:** define denominator as reference volume; when reference volume is zero or invalid, report N/A under the predeclared policy rather than divide by zero.
- Report patient-level distribution (for example median and interquartile range; mean/standard deviation where justified), confidence intervals only with a stated method, and case count. Do not invent an acceptance threshold.
- Consider surface-distance metrics only after geometry, spacing, and boundary annotation policy are established; this phase does not set a clinical threshold.

## Observer variability

If expert references become available, obtain independent annotations for a predeclared subset or cohort as approved by domain experts. Quantify inter-observer agreement and repeat annotation by the same observer for intra-observer variability using overlap, surface and physical-volume agreement. Preserve each annotation separately, record protocol/version, and use an adjudication process that does not conceal disagreement. Annotation count/sample size and acceptance thresholds require expert/statistical review; none are invented here.

## Comparison and reproducibility

Compare a simple configured baseline and candidate 2D/2.5D/3D models on the same frozen patient split and verified references. Freeze preprocessing and postprocessing per experiment. Record dataset, label, split, model/checkpoint, config, seed, environment, code revision, hardware, failures and exclusions. A test set is used once for final reporting and not for model selection. Report technical verification, retrospective benchmark, expert review and clinical validation as distinct evidence categories.

No CardioFat model performance or clinical validity is established by this proposed protocol.
