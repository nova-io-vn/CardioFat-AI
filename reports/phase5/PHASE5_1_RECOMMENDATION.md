# Phase 5.1 — Recommendation

## Decision

**Is the current dataset ready for EAT model training? No.** None of the current categories is eligible for supervised EAT model training, validation, or independent testing on the evidence available. The unverified GroundTruth-named BMPs must not be used as targets. The unlabeled DICOM may only be considered conditionally for a separately approved unsupervised/self-supervised objective; it is not an EAT-labelled cohort.

## What can be used now

- Existing synthetic fixtures and synthetic test volumes for technical pipeline, geometry, HU and UI integration testing.
- Existing software modules as a foundation: DICOM series validation/HU conversion/geometry, exact-grid ROI validation, explicit experimental threshold service, volume calculation, and backend persistence/review/export.
- Real DICOM only for authorized, controlled, read-only technical QC or future inference preparation after resolving malformed UIDs, patient grouping, completeness and governance. No model training is recommended now.
- BMPs only for permitted non-clinical format/display inspection. They are not established as DICOM-linked images or HU images.

## What must be excluded for now

- All three GroundTruth-named BMP categories as supervised labels, validation references, or independent test references.
- `FatImages` as quantitative HU input or EAT target.
- All current data for definitive benchmark claims, because no verified CT/reference mapping, patient-level split, or expert-approved EAT protocol exists.
- Ambiguous DICOM instances with malformed required UIDs from grouped-series training/evaluation until resolved through an authorized, documented process.

## Required expert and data-owner confirmation

1. Confirm local dataset provenance, permitted use, license/terms, and whether it is a particular published dataset release.
2. Establish category-by-category annotation semantics, label map, generation method, annotation source/reviewer, and whether labels represent EAT, mediastinal fat, thresholds, or display overlays.
3. Establish a trustworthy mapping from BMP images/labels to source CT series and physical slices; verify alignment in source geometry.
4. Approve EAT anatomical protocol: visceral pericardial boundary, slice inclusion extent, contrast and scan handling, ambiguous cases, and adjudication. Any HU range needs a justified expert-approved source.
5. Confirm patient identity grouping safely and establish a patient-level manifest and split without exposing identifiers.
6. Confirm intended hardware and deployment/license constraints before choosing framework/checkpoints.

## Provisional model direction

Do not train or download weights yet. Once the blockers are resolved, use **nnU-Net v2 as the provisional first trainable benchmark framework**, not as an EAT pretrained model. It offers a reproducible 2D/3D framework that can be compared against a MONAI implementation where the project needs tighter integration or explicit architecture control. Do not choose 2D versus 3D in advance: the small set of valid UID groups, unknown usable patient count, slice anisotropy, annotation extent, and available hardware must inform that choice. MONAI is installed; nnU-Net v2 is not. No CUDA device was detected. Public cardiac/anatomical checkpoints and promptable foundation models are not substitutes for verified EAT labels or a validated EAT model.

## Next implementation step

Before Phase 5.2, conduct a data-owner/expert verification gate: establish provenance/authorization, local label semantics and mapping, expert ROI/annotation protocol, and patient-level case linkage. Then create a versioned, non-identifying dataset manifest and freeze a patient-level split only for verified cases. No Phase 5.2 implementation should begin until the user explicitly approves after review.

## Verification and scope

This Phase 5.1 added assessment reports only. No model was trained, no weights downloaded, no dependencies installed, no external service received patient data, and no DICOM/BMP source file was modified. The current suite was run: `61 passed`; Ruff, compileall and `git diff --check` completed successfully (the latter emitted a pre-existing README line-ending warning). These are software checks, not evidence of dataset readiness or clinical validity.
