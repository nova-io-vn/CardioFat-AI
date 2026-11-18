# GROUND TRUTH PROTOCOL — CardioFat AI

**Document path:** `docs/data/GROUND_TRUTH_PROTOCOL.md`  
**Project:** CardioFat AI  
**Document type:** Ground Truth Definition and Validation Protocol  
**Status:** Draft — Requires dataset and clinical verification  
**Version:** 1.0

---

## 1. Purpose

This document defines the protocol for identifying, verifying, creating, reviewing, and managing Ground Truth annotations for Epicardial Adipose Tissue (EAT) segmentation in CT images.

The protocol establishes:

1. The anatomical target of segmentation.
2. The distinction between EAT and surrounding fat compartments.
3. The requirements for accepting existing dataset annotations.
4. The process for creating or correcting annotations.
5. The alignment requirements between DICOM images and masks.
6. The quality-control and physician-review procedures.
7. The conditions for using Ground Truth in model training and evaluation.

**Core principle:** Ground Truth must represent a clearly defined anatomical target, have verified correspondence with the source CT, and follow a documented annotation protocol.

A folder name, image appearance, color, or pixel value alone is not sufficient to establish Ground Truth.

---

## 2. Target Structure Definition

### 2.1 Epicardial Adipose Tissue

EAT is adipose tissue located within the visceral pericardial boundary, in direct anatomical association with the heart.

For CardioFat AI, the intended segmentation target is:

```text
EAT = Epicardial Adipose Tissue
```

The target must be distinguished from fat outside the visceral pericardial boundary.

### 2.2 Anatomical distinction

| Structure | Description | Target for EAT segmentation |
|---|---|---|
| Epicardial adipose tissue | Fat within the visceral pericardial boundary | Yes |
| Paracardial adipose tissue | Fat outside the visceral pericardial boundary | No |
| Mediastinal fat | Fat within the mediastinum outside the EAT compartment | No |
| Myocardium | Heart muscle | No |
| Blood pool | Blood within cardiac chambers | No |
| Pericardial boundary | Anatomical boundary used to distinguish compartments | Boundary reference, not automatically EAT |

The exact annotation convention must be established with the dataset documentation and clinical reviewers.

### 2.3 Important anatomical consideration

HU thresholding alone cannot reliably distinguish EAT from adjacent paracardial or mediastinal fat.

The segmentation process must account for both:

- CT intensity characteristics.
- Anatomical location relative to the pericardial boundary.

A threshold-based mask without an appropriate anatomical ROI must not automatically be considered EAT Ground Truth.

---

## 3. Ground Truth Sources

Ground Truth may come from:

1. Existing annotations supplied by a public research dataset.
2. Manual annotations created by qualified imaging specialists.
3. Corrected annotations based on physician review.
4. A consensus annotation process involving multiple reviewers.

AI predictions must not be treated as Ground Truth merely because they appear anatomically plausible.

### 3.1 Source classification

| Source | Classification | Usage |
|---|---|---|
| Original dataset annotation with verified protocol | External reference annotation | Potential training and evaluation |
| Manual annotation by qualified reviewer | Manual reference annotation | Potential training and evaluation |
| Physician-reviewed corrected mask | Reviewed reference annotation | Potential training and evaluation |
| Unreviewed AI prediction | Model prediction | Not Ground Truth |
| Threshold-generated mask | Algorithmic preliminary annotation | Not Ground Truth until reviewed and approved |
| Unknown mask from an undocumented folder | Unverified annotation | Not approved |

### 3.2 Provenance requirements

Every Ground Truth mask must record:

- Source dataset.
- Pseudonymous patient ID.
- Source study and series.
- Source image references.
- Annotation file path or identifier.
- Annotation creator or source.
- Annotation date, when available.
- Annotation protocol version.
- Label mapping version.
- Review status.
- Any transformation applied.
- Approval status for training or evaluation.

---

## 4. Existing Annotation Verification

CardioFat AI has reported the following directories in the downloaded dataset:

```text
GroundTruth-CombinedRange/
GroundTruth-HigherRange/
GroundTruth-FatRange/
```

Their exact meanings are currently unverified.

### 4.0 Phase 2 observed file characteristics (2026-11-07)

Read-only inspection found all files in the three reported categories to be readable 512×512 BMP images stored in RGB 24-bit mode. Most files have many distinct RGB colors per image; 38 files in each category were grayscale RGB, while the remaining files were classified as multicolor RGB by channel comparison. These observations describe encoding only. They do **not** establish binary/multiclass label semantics, identify EAT pixels, or show that the images are manual masks rather than processed CT/display images.

SHA-256 inspection found 38 byte-identical duplicate groups across `GroundTruth-CombinedRange` and `GroundTruth-HigherRange`, plus one repeated-content group within `GroundTruth-FatRange`. This is evidence of file-content duplication only; it does not establish why the categories overlap or whether their intended targets differ.

No unique exact filename-stem matches were found between the BMP categories and `Dicom-Originals`. Dimensions happen to match at 512×512, which is insufficient to verify image identity or physical slice alignment. DICOM/BMP correspondence remains `UNKNOWN`.

Accordingly, all three categories remain `UNKNOWN` for label semantics and `UNVERIFIED — NOT APPROVED AS GROUND TRUTH`. Training and independent evaluation remain not approved pending source annotation documentation, provenance, label mapping, and verified physical alignment.

### 4.1 Verification requirements

For each directory:

1. Read the official dataset documentation.
2. Identify the annotation file format.
3. Inspect image dimensions.
4. Inspect the data type.
5. Extract unique pixel values.
6. Determine whether the annotation is binary or multi-class.
7. Inspect color channels or palette information.
8. Determine the anatomical meaning of each label.
9. Identify the corresponding original DICOM image or series.
10. Verify spatial alignment.
11. Establish whether the annotation follows the intended EAT definition.
12. Record the result in the annotation manifest.

### 4.2 Annotation inspection record

| Field | Description |
|---|---|
| `annotation_id` | Unique annotation identifier |
| `source_directory` | Original directory |
| `file_path` | Relative annotation path |
| `file_format` | Actual file format |
| `dimensions` | Image or mask dimensions |
| `data_type` | Pixel data type |
| `unique_values` | Actual unique values |
| `color_palette` | Palette or color-channel information |
| `label_semantics` | Verified meaning of labels |
| `source_image_id` | Corresponding DICOM image or series |
| `alignment_status` | Physical alignment verification |
| `verification_status` | Overall status |

### 4.3 Acceptance conditions

An existing annotation may be accepted as Ground Truth only when:

- Its source and provenance are known.
- Its intended anatomical target is documented.
- Its label semantics are verified.
- Its relationship to the original CT is established.
- Its physical alignment is validated.
- Its annotation protocol is appropriate for the intended task.
- Its usage is permitted by the applicable license and data authorization.

If any critical condition is unresolved, mark the annotation:

```text
UNVERIFIED — NOT APPROVED AS GROUND TRUTH
```

---

## 5. Annotation Representation

### 5.1 Recommended semantic labels

The project should maintain a semantic label mapping independent of the original file encoding.

| Semantic label | Internal ID | Description |
|---|---:|---|
| `BACKGROUND` | 0 | Non-target region |
| `EAT` | 1 | Epicardial adipose tissue |
| `UNKNOWN` | Reserved | Unverified or unmapped region |

Additional structures may be represented if the annotation protocol requires them:

- `PERICARDIUM`
- `PARACARDIAL_FAT`
- `MYOCARDIUM`
- `OTHER`

These labels must not be added to an existing annotation unless their meanings are supported by the source documentation or an approved annotation protocol.

### 5.2 Binary and multi-class masks

A binary mask may use:

```text
0 = BACKGROUND
1 = EAT
```

A multi-class mask may use multiple integer values, each mapped to a documented anatomical class.

Never convert a multi-class mask into a binary EAT mask until the original class meanings are verified.

### 5.3 Mask storage

Preferred options depend on the source and workflow:

- NIfTI for research-oriented 3D image and mask workflows.
- NRRD for compatible medical-image segmentation workflows.
- DICOM SEG when interoperable DICOM segmentation is required.
- Original annotation format when preservation of dataset provenance is necessary.

Any conversion must preserve spatial geometry and record the transformation.

---

## 6. Image and Mask Alignment Protocol

Correct alignment is mandatory before training or evaluation.

### 6.1 Required checks

For every image-mask pair, verify:

1. Same patient or subject.
2. Same study and intended series.
3. Correct slice correspondence.
4. Correct image dimensions.
5. Correct axis ordering.
6. Correct origin.
7. Correct voxel spacing.
8. Correct orientation.
9. Correct coordinate system.
10. No undocumented crop, resize, or spatial transformation.

### 6.2 Geometry comparison

The system should compare:

```text
image.shape        vs mask.shape
image.spacing      vs mask.spacing
image.origin       vs mask.origin
image.direction    vs mask.direction
```

A matching array shape does not prove spatial alignment.

If resampling is necessary:

- Record the source geometry.
- Record the target geometry.
- Record the interpolation method.
- Use nearest-neighbor interpolation for categorical masks.
- Preserve the original annotation.
- Validate the transformed result visually and programmatically.

### 6.3 Slice correspondence

Slice correspondence should be based on reliable metadata or official dataset mapping.

Do not rely exclusively on:

- Alphabetical file ordering.
- Sequential file numbers.
- Matching file names.
- Similar visual appearance.

If the correspondence is uncertain, reject the pair from supervised training and evaluation.

---

## 7. Manual Annotation Protocol

If existing annotations are unsuitable or incomplete, CardioFat AI may create new annotations.

### 7.1 Annotation requirements

Manual annotation should be performed by a qualified imaging specialist familiar with cardiac CT anatomy and the intended EAT definition.

The annotator should have access to:

- Original CT images in an appropriate viewing environment.
- Correct CT intensity representation.
- Multi-slice navigation.
- Axial, coronal, and sagittal views where appropriate.
- Physical image geometry.
- A clearly documented annotation protocol.
- Mask editing and export tools.

### 7.2 Annotation workflow

**Step 1 — Load the original CT**

- Select the correct patient and series.
- Confirm the image is CT.
- Verify orientation and geometry.
- Confirm intensity representation and HU conversion.

**Step 2 — Identify anatomical structures**

- Identify the heart.
- Identify the relevant pericardial boundary.
- Distinguish the epicardial compartment from surrounding fat.
- Review neighboring slices to maintain anatomical consistency.

**Step 3 — Define the target region**

- Follow the approved EAT definition.
- Include only tissue within the specified anatomical boundary.
- Exclude adjacent paracardial and mediastinal fat.
- Apply the approved superior and inferior extent of annotation.
- Record uncertain or ambiguous regions.

**Step 4 — Create the mask**

- Use a documented label mapping.
- Preserve the original image geometry.
- Avoid unrecorded transformations.
- Save the annotation separately from the source image.

**Step 5 — Review**

- Inspect the mask across multiple slices.
- Check anatomical continuity.
- Check for accidental inclusion of non-target structures.
- Confirm image-mask alignment.

**Step 6 — Approve or return for correction**

The annotation must be reviewed according to the agreed quality-control procedure.

### 7.3 Annotation extent

The superior and inferior limits of the EAT annotation must be defined by the approved clinical or dataset protocol.

Do not invent a fixed slice range or anatomical landmark rule without confirming it with the relevant experts.

---

## 8. Annotation Quality Control

### 8.1 Review levels

Recommended workflow:

1. Initial annotation.
2. Independent review.
3. Correction of disagreements.
4. Final approval.
5. Versioned export.

For research datasets with multiple annotators, maintain separate original annotations rather than overwriting one annotator's work.

### 8.2 Review checklist

- [ ] Correct patient and series selected.
- [ ] Correct anatomical target used.
- [ ] Pericardial boundary interpreted consistently.
- [ ] Paracardial fat excluded.
- [ ] Mediastinal fat excluded.
- [ ] Relevant slice extent followed.
- [ ] Mask is spatially aligned.
- [ ] No unintended empty or missing slices.
- [ ] No unexplained disconnected components.
- [ ] Label values are valid.
- [ ] Annotation provenance is recorded.
- [ ] Reviewer approval is recorded.

### 8.3 Disagreement management

If multiple reviewers disagree:

- Preserve each original annotation.
- Record the affected region or slices.
- Record the type of disagreement.
- Request adjudication by an appropriately qualified reviewer.
- Save the adjudicated annotation as a new version.
- Document the decision and rationale.

Do not automatically resolve disagreements by selecting the largest mask or averaging labels.

### 8.4 Inter-annotator agreement

When multiple independent annotations are available, agreement may be assessed using:

- Dice Similarity Coefficient.
- Intersection over Union.
- Surface distance metrics.
- Volume difference.

These metrics quantify agreement; they do not independently establish clinical correctness.

---

## 9. Ground Truth Status Management

Use the following statuses.

| Status | Meaning | Permitted use |
|---|---|---|
| `NOT_INSPECTED` | Annotation has not been inspected | None |
| `INSPECTED` | File structure and values inspected | Technical inspection only |
| `SEMANTICS_PENDING` | Label meaning is not verified | No supervised use |
| `ALIGNMENT_PENDING` | Image-mask alignment is not verified | No supervised use |
| `VERIFIED` | Semantics, provenance, and alignment verified | Potential training/evaluation |
| `REVIEW_REQUIRED` | Requires expert review | No final evaluation |
| `CLINICALLY_REVIEWED` | Reviewed by an appropriate clinical expert | Subject to protocol approval |
| `APPROVED_FOR_TRAINING` | Approved for training under study design | Training |
| `APPROVED_FOR_EVALUATION` | Approved as evaluation reference | Validation or testing |
| `REJECTED` | Does not meet requirements | None |

Approval for training does not automatically imply approval for final testing.

---

## 10. Ground Truth Manifest

Every annotation must have a machine-readable record.

Example:

```json
{
  "annotation_id": "GT_0001",
  "dataset_id": "DATASET_PUBLIC_001",
  "patient_id": "PATIENT_0001",
  "series_id": "SERIES_0001",
  "source_image_path": null,
  "annotation_path": null,
  "annotation_source": "UNKNOWN",
  "target_structure": "EAT",
  "annotation_type": "UNKNOWN",
  "label_mapping_version": null,
  "annotation_protocol_version": null,
  "geometry_verified": false,
  "correspondence_verified": false,
  "semantics_verified": false,
  "clinical_review_status": "NOT_REVIEWED",
  "ground_truth_status": "NOT_INSPECTED",
  "approved_for_training": false,
  "approved_for_evaluation": false,
  "notes": "Placeholder record. Requires inspection."
}
```

Do not fill unknown fields with guessed values.

---

## 11. Ground Truth Versioning

Ground Truth must be version-controlled independently from model predictions.

Recommended version format:

```text
GT_MAJOR.MINOR.PATCH
```

Examples:

- `GT_1.0.0`: First approved annotation protocol.
- `GT_1.1.0`: Non-breaking annotation updates.
- `GT_2.0.0`: Major change to target definition or annotation protocol.

The exact versioning scheme may be adapted, but every change must be traceable.

When an annotation is corrected:

1. Preserve the original.
2. Create a new annotation version.
3. Record the reason for correction.
4. Record the reviewer.
5. Update the manifest.
6. Re-evaluate affected experiments if necessary.

Never silently overwrite a reference mask used in a published or recorded experiment.

---

## 12. Training and Evaluation Rules

### 12.1 Training eligibility

An annotation can be used for supervised training only when:

- Its target semantics are verified.
- Its image correspondence is verified.
- Its spatial geometry is valid.
- Its label mapping is documented.
- Its data usage is authorized.
- Its patient split is assigned.
- Its quality status meets the project's training criteria.

### 12.2 Validation eligibility

Validation data must meet the same core data-quality requirements as training data.

It must be separated at patient level.

### 12.3 Test eligibility

Final test annotations must:

- Be independently verified.
- Have documented provenance.
- Have valid image-mask alignment.
- Be held out from training.
- Not be used for repeated model tuning.
- Remain unchanged for the defined benchmark.

### 12.4 No Ground Truth leakage

Do not:

- Train on test masks.
- Tune thresholds using test Ground Truth.
- Select model checkpoints based on test results.
- Manually correct test predictions using access to the reference mask.
- Mix slices from the same patient across splits.

Any deviation must be documented and reflected in the evaluation design.

---

## 13. Handling Uncertain and Unlabelled Cases

### 13.1 Uncertain anatomical regions

If an annotator cannot confidently classify a region:

- Mark it as uncertain if the annotation format supports it.
- Record the affected slices or region.
- Request expert review.
- Exclude unresolved regions from quantitative comparison if required by the approved protocol.

Do not silently classify uncertain regions as EAT or background.

### 13.2 Unlabelled CT cases

Unlabelled cases can support:

- DICOM loading tests.
- Image geometry validation.
- User-interface testing.
- Inference testing.
- Runtime measurement.
- Workflow development.

They cannot provide supervised reference metrics without approved annotations.

### 13.3 AI-assisted annotation

AI may generate an initial candidate mask to assist an annotator.

However:

- The original AI output must remain identifiable.
- The corrected mask must be stored separately.
- The reviewer must inspect the complete relevant anatomy.
- The reviewer must approve the final annotation.
- The AI-generated mask must not be represented as an independent reference standard.

---

## 14. Required Automated Tests

Codex should implement automated validation tests for:

### 14.1 Label tests

- Unique label values can be extracted.
- Every accepted label has a semantic mapping.
- Unexpected values are detected.
- Binary conversion is performed only with an approved mapping.

### 14.2 Geometry tests

- Image and mask dimensions are compatible.
- Spacing is valid.
- Origin and direction are checked.
- Physical alignment is verified.
- Resampling is recorded.
- Categorical masks use nearest-neighbor interpolation when resampled.

### 14.3 Provenance tests

- Every accepted mask has a source identifier.
- Every mask has a dataset identifier.
- Every approved annotation has a mapping version.
- Every approved annotation has a protocol version or documented source protocol.
- No unverified mask is silently promoted to Ground Truth.

### 14.4 Split tests

- Patient IDs do not overlap across train, validation, and test.
- Derived images remain in their patient's split.
- Duplicate cases are detected where possible.

---

## 15. Open Questions Requiring Expert Confirmation

| ID | Question | Required evidence | Status |
|---|---|---|---|
| GT-01 | What is the exact EAT anatomical definition used in the source dataset? | Original annotation protocol | OPEN |
| GT-02 | What do the three Ground Truth directories represent? | Official dataset documentation | OPEN |
| GT-03 | Are annotations based on a fixed HU range? | Source protocol | OPEN |
| GT-04 | Are annotations binary or multi-class? | Pixel-value inspection | OPEN |
| GT-05 | What are the superior and inferior annotation limits? | Source protocol or expert agreement | OPEN |
| GT-06 | How are pericardial boundaries handled? | Annotation protocol | OPEN |
| GT-07 | How are ambiguous or partially visible regions handled? | Expert agreement | OPEN |
| GT-08 | Are the annotations independently reviewed? | Dataset documentation | OPEN |
| GT-09 | Are all annotation files aligned to original DICOM? | Correspondence verification | OPEN |
| GT-10 | Which annotations are approved for final evaluation? | Clinical and methodological review | OPEN |

These questions must be resolved before declaring the reference standard validated.

---

## 16. Implementation Requirements for Codex

When working with Ground Truth:

1. Read `DATA_DICTIONARY.md` and `DATASET_DOCUMENTATION.md`.
2. Never infer label meaning from directory names.
3. Never infer EAT anatomy from HU thresholds alone.
4. Preserve original annotation files.
5. Inspect unique pixel values and image formats.
6. Verify image-mask correspondence.
7. Preserve origin, spacing, direction, and coordinate system.
8. Use explicit versioned label mappings.
9. Keep AI predictions separate from reference annotations.
10. Never use unverified masks for supervised benchmark evaluation.
11. Enforce patient-level data splitting.
12. Maintain a complete annotation manifest.
13. Record all corrections and reviewer decisions.
14. Report unresolved questions instead of guessing.
15. Add automated tests for alignment, labels, provenance, and split leakage.

If an implementation decision would change the anatomical target or the meaning of a reference label, stop and request approval.

---

## 17. Document Status

| Area | Status |
|---|---|
| EAT target concept | Defined at project level |
| Detailed annotation boundary | Requires expert confirmation |
| Existing dataset label semantics | Pending verification |
| DICOM-mask correspondence | Pending verification |
| Annotation format mapping | Pending inspection |
| Manual annotation procedure | Defined as draft |
| Review workflow | Defined as draft |
| Ground Truth manifest | Defined |
| Training approval | Pending |
| Final evaluation approval | Pending |

**Final principle:** Ground Truth is the reference standard against which CardioFat AI is trained and evaluated. Its anatomical meaning, source, alignment, and review status must be established before any model performance claim is made.

## Owner-reported expert confirmation update

The owner states a physician reviewed and accepted all current annotations. Preserve that report and request an opaque review/protocol evidence reference for reproducibility; do not invent reviewer identity, date or case-specific signed findings. This does not automatically resolve technical slice mapping, mixed-color encoding, complete anatomical coverage or patient linkage. Training/export gates still require confirmed image-mask physical alignment, explicit encoding, complete labels, permission and a patient-level split. No current BMP was automatically turned into a clinical reference or training target by this software update.

## Verified Visual Lab pilot update

A later authorized read-only reconstruction established four complete-mapping cases/166 slices after exact intensity-verified integer translations and independent pure-red annotation checks. Five of nine valid-UID series were excluded; 498 malformed-UID instances remain excluded. The earlier case-001 preview is superseded by stricter QA; use case-004. Research policy vl-mixed-ignore-v1 labels pure red as EAT and mixed red-bearing pixels as ignore=2. No ambiguous voxel was forced into EAT/background. Partial-label nnU-Net export and a fixed 2 train / 1 validation / 1 held-out internal test split were written outside Git. This enables feasibility training only, not a dense-reference full-volume benchmark. See reports/training_preparation/VISUAL_LAB_PILOT_REPORT.md for evidence, sources and limitations. Prior statements that no real export exists describe the earlier preparation stage. No training or cloud upload has run.

## Current full-data recovery status (2026-11-07)

This update supersedes the four-case training pilot above. All 878 original DICOM instances now have separate technical copies with internal UIDs and 20 validated HU volumes; originals retain their original metadata, including malformed UIDs. Ten cases / 419 CT slices have partial masks with 391 technically verified annotation planes; 28 entire slices, mixed red-bearing boundaries and uncovered translated bitmap margins are ignore=2. Ten other cases / 459 slices await reliable correspondence. GroundTruth-FatRange and HigherRange were inventoried, not accepted as independent reference labels by this recovery.

The old Dataset501 four-case export is superseded for training because translated footprint margins were not explicitly ignored. No training used that export. Source PatientID grouping is recorded privately, not independently adjudicated patient identity. The owner reports physician acceptance; transformed-overlay and complete anatomical coverage review remain pending. No clinical validation or dense full-volume benchmark eligibility is claimed.

The owner chose to recover more data before choosing a split: no new split, training or upload was performed. See [full normalization report](../../reports/training_preparation/FULL_DATA_NORMALIZATION_REPORT.md) and its redacted QA JSON. Private HU/mask derivatives and source maps remain outside Git.

## Approved 6/2/2 handoff (2026-11-07)

After additional recovery diagnostics, the owner explicitly approved 6 training / 2 validation / 2 independent test cases. This supersedes the earlier split deferral. A fresh private Dataset502_CardioFatPartialV2 export contains 10 cases / 419 CT slices / 391 matched annotation planes with explicit ignore=2. Ten unresolved cases remain excluded; no unknown voxel became a negative label. All NIfTI voxel/grid read-backs passed. The independent test has only partial references; it is not a dense full-volume EAT benchmark.

An allowlisted Colab development bundle contains only the 8 training/validation cases, dataset.json, fixed fold-0 splits and a checksum manifest. No original DICOM/BMP, holdout images/labels or private source mapping is included. Local creation of this bundle does not authorize cloud transfer. The notebook checks the frozen manifest, files, geometry, GPU and installed ignore-label behavior before planning. Installation, preprocessing and training have separate explicit start controls. No package was installed locally and no training/upload occurred.

Experiment: EXP-NNUNET2D-20261107-001, PLANNED. The local PyTorch build is CPU-only. Colab GPU connection, exact cloud-destination authorization, runtime dependency checks and training budget remain pending. See [Colab preparation report](../../reports/training_preparation/COLAB_PREPARATION_REPORT.md). Clinical validation remains NOT_VALIDATED.
