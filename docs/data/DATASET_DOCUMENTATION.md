# DATASET DOCUMENTATION — CardioFat AI

## Additional authorized import check: Diastolic1 (2026-11-17)

The user requested inspection of `datasets/archive/Diastolic1`. Read-only source
inspection found **188 files**, 99,193,414 bytes, all readable single-frame CT
DICOM; one valid Study/Series group, no duplicate SOP instances and no findings
from the existing geometry validator. Dimensions: 512×512×188. Imported XYZ
spacing: 0.48828125×0.48828125×approximately 0.7 mm, derived by the existing
physical-position pipeline. Transfer syntax: Explicit VR Little Endian; 16 bits
allocated, 12 stored, unsigned MONOCHROME2; slope 1 and intercept −1024 in all
188 headers inspected.

The original application rejected this series because 49,283,072 voxels exceeded
its 25,000,000-voxel resource budget. After a bounded increase to 67,108,864,
actual local API import accepted all 188 instances. Source pixel-to-HU and
physical-position checks passed at three sampled slices; the viewer endpoint
returned a 512×512 display PNG. SHA-256, byte sizes and modification timestamps
of all source files were unchanged. Only ordinary local derived application
storage was created; no originals were rewritten or exported externally.

This is an additional folder inspection, not a revision of the earlier Visual
Lab inventory. No annotations, labels or patient grouping were accepted for
training. The folder name does not verify acquisition phase, EAT suitability,
clinical image quality, dataset license or model generalization. AI inference,
reference-mask correspondence and clinical validation were not performed.
Evidence: reports/training_preparation/DIASTOLIC1_IMPORT_QA_20261117.json.

**Document path:** `docs/data/DATASET_DOCUMENTATION.md`  
**Project:** CardioFat AI  
**Document type:** Dataset Documentation  
**Status:** Draft — Dataset inspection and verification required  
**Version:** 1.0

---

## 1. Purpose

This document describes the datasets used by CardioFat AI, their sources, directory structures, file formats, metadata, annotation conventions, quality-control procedures, and usage restrictions.

The objectives are to:

1. Maintain a traceable record of every dataset.
2. Understand the relationship between original CT images and segmentation annotations.
3. Verify whether image and mask files can be used for quantitative analysis.
4. Prevent incorrect Ground Truth interpretation.
5. Support reproducible training, validation, and testing.
6. Protect patient privacy and comply with dataset licenses.

This document is a living record. Update it whenever a new dataset is added, inspected, transformed, or approved for model development.

**Important:** A folder name or file extension does not establish the clinical meaning, image intensity scale, annotation convention, or physical geometry of a file.

## Phase 1 DICOM tooling status (2026-11-07)

The repository now contains a read-only DICOM discovery and loading API in
`cardiofat.dicom`. It groups readable files by Study/Series Instance UID,
extracts technical metadata without PatientName/PatientID fields, validates
single-frame CT metadata, applies per-instance rescale parameters to decoded
stored pixels, and preserves regular LPS geometry in a SimpleITK image.
Automated verification uses synthetic DICOM fixtures only.

No real dataset file was inspected by the Phase 1 implementation task. The
existing dataset inventory, annotation semantics, DICOM-to-BMP correspondence,
license, case counts, and real-series HU/geometry remain pending verification.
The loader does not support Enhanced/multi-frame CT, color images, irregular
slice spacing, or a single-slice volume without explicit inter-slice spacing.

---

## 2. Dataset Inventory

CardioFat AI currently has the following reported data sources and data groups.

| Dataset ID | Dataset name | Data type | Current status |
|---|---|---|---|
| `DATASET_INTERNAL_001` | Internal CT collection | DICOM CT | Reported available; requires inventory |
| `DATASET_PUBLIC_001` | Visual Lab Cardiac Fat Database | Public research dataset | Downloaded; requires verification |
| `DATASET_UNLABELED_001` | Unlabelled CT collection | CT images without verified annotations | Reported available; requires inventory |

The project currently has approximately 20 patient datasets and one additional unlabelled dataset, according to the project inventory reported by the user. These counts must be confirmed by inspecting the actual files.

Do not interpret the approximate number of patients as the number of independent CT series or usable annotated cases.

---

## 3. Dataset Sources

### 3.1 Visual Lab Cardiac Fat Database

**Source:** Visual Lab — Cardiac Fat Database  
**URL:** https://visual.ic.uff.br/en/cardio/ctfat/

| Field | Value |
|---|---|
| `dataset_id` | `DATASET_PUBLIC_001` |
| `dataset_name` | Visual Lab Cardiac Fat Database |
| `source_type` | Public research dataset |
| `modality` | CT — must be verified per series |
| `intended_task` | Cardiac fat analysis |
| `download_status` | Reported downloaded |
| `license_status` | Requires verification |
| `annotation_protocol_status` | Requires verification |
| `dicom_correspondence_status` | Requires verification |

#### Required investigation

Before using this dataset:

1. Read the official dataset description.
2. Identify the intended anatomical target.
3. Determine whether the annotations represent EAT, another fat compartment, or multiple classes.
4. Determine how annotation files correspond to original DICOM images.
5. Inspect file dimensions and pixel values.
6. Check whether annotations are binary or multi-class.
7. Verify whether image files preserve original CT intensities.
8. Read the license and permitted research or redistribution conditions.

Do not assume that every annotation included in this dataset is directly suitable as EAT Ground Truth for CardioFat AI.

### 3.2 Internal CT collection

**Dataset ID:** `DATASET_INTERNAL_001`

This dataset must be documented separately from public datasets.

Required information:

- Data owner or authorized source.
- Data access authorization.
- Imaging protocol.
- Contrast status.
- DICOM series characteristics.
- Patient and study counts.
- Annotation availability.
- De-identification status.
- Restrictions on processing, storage, and export.

Do not upload internal clinical data to public repositories or external AI services without explicit authorization.

### 3.3 Unlabelled CT collection

**Dataset ID:** `DATASET_UNLABELED_001`

This collection may be useful for:

- Testing DICOM ingestion.
- Testing image geometry reconstruction.
- Evaluating application performance.
- Testing visualization.
- Developing a manual annotation workflow.
- Exploring inference behavior after a model is available.

It must not be used as Ground Truth for supervised evaluation unless validated annotations are created.

---

## 4. Reported Directory Structure

The following directory names have been reported for the downloaded Visual Lab dataset:

```text
VisualLab_CardiacFat/
├── Dicom-Originals/
├── FatImages/
├── GroundTruth-CombinedRange/
├── GroundTruth-HigherRange/
└── GroundTruth-FatRange/
```

This structure is a reported inventory, not a verified interpretation of the contents.

### 4.1 Directory inspection table

| Directory | Reported content | What must be verified |
|---|---|---|
| `Dicom-Originals/` | Original DICOM images | Series count, metadata, geometry, HU conversion |
| `FatImages/` | Fat-related image files | Format, intensity scale, image transformation, slice correspondence |
| `GroundTruth-CombinedRange/` | Ground Truth-labelled files | Label semantics, class values, annotation protocol |
| `GroundTruth-HigherRange/` | Ground Truth-labelled files | Meaning of higher range and relationship to other annotations |
| `GroundTruth-FatRange/` | Ground Truth-labelled files | Meaning of fat range and relationship to other annotations |

**Do not assume:**

- `FatImages` contains original CT pixel data.
- The three Ground Truth folders contain interchangeable masks.
- `HigherRange`, `FatRange`, and `CombinedRange` correspond to specific HU intervals.
- Files with matching names necessarily represent matching DICOM slices.
- A visually plausible mask is clinically correct.

### 4.2 Required file inventory

Create an inventory for every directory.

Recommended fields:

| Field | Description |
|---|---|
| `dataset_id` | Dataset identifier |
| `relative_path` | Relative file path |
| `file_name` | File name |
| `file_extension` | File extension |
| `file_size_bytes` | File size |
| `sha256` | File checksum |
| `image_width` | Width, if applicable |
| `image_height` | Height, if applicable |
| `image_depth` | Depth, if applicable |
| `pixel_type` | Data type |
| `unique_values` | Unique mask values, when applicable |
| `metadata_available` | Whether metadata exists |
| `inspection_status` | Inspection state |

The inventory must not contain patient-identifying information.

---

## 5. Data Format Classification

Every file must be classified according to its actual format and content.

### 5.1 DICOM

DICOM files are the authoritative source for original CT pixel data and physical image geometry when the series is complete and valid.

Inspect:

- Pixel data.
- Rows and columns.
- Pixel spacing.
- Image position.
- Image orientation.
- Slice ordering.
- Rescale slope.
- Rescale intercept.
- Bits stored.
- Transfer syntax.
- Study and series identifiers.

A DICOM series must be reconstructed using spatial metadata rather than relying only on file-name ordering.

### 5.2 PNG and BMP

PNG and BMP files may represent:

- Original or transformed image slices.
- Binary segmentation masks.
- Multi-class segmentation masks.
- Color-coded annotations.
- Screenshots or visual exports.
- Cropped, resized, or windowed images.

Their format alone does not establish their clinical or quantitative validity.

Before using these files:

1. Inspect dimensions.
2. Inspect pixel data type.
3. Inspect unique pixel values.
4. Inspect color channels and palettes.
5. Check whether values are binary, categorical, or continuous.
6. Compare image dimensions with original DICOM.
7. Determine whether cropping or resizing has occurred.
8. Establish slice correspondence.
9. Verify any transformation needed to align them with DICOM.

**Critical:** A windowed or colorized PNG/BMP image cannot be treated as original CT HU data without a documented and validated conversion.

### 5.3 NIfTI, NRRD, and DICOM SEG

If these formats are found, inspect:

- Dimensions.
- Affine or spatial transform.
- Origin.
- Direction.
- Voxel spacing.
- Label values.
- Segment metadata.
- Source image references.

Do not assume that masks and source images share the same coordinate space merely because they have similar dimensions.

---

## 6. Dataset-to-DICOM Correspondence

The relationship between annotations and source CT images is a critical validation requirement.

Each annotation must be mapped to:

1. A patient or pseudonymous subject.
2. A study.
3. A series.
4. A slice or 3D volume.
5. A physical coordinate system.
6. A documented label mapping.

### 6.1 Correspondence record

Recommended structure:

```json
{
  "correspondence_id": "CORR_0001",
  "dataset_id": "DATASET_PUBLIC_001",
  "patient_id": "PATIENT_0001",
  "series_id": "SERIES_0001",
  "source_image_path": "Dicom-Originals/example.dcm",
  "annotation_path": "GroundTruth-FatRange/example.png",
  "correspondence_method": "PENDING_VERIFICATION",
  "dimension_match": null,
  "physical_alignment_verified": false,
  "label_mapping_verified": false,
  "status": "PENDING"
}
```

Example paths are placeholders, not verified dataset files.

### 6.2 Validation methods

Potential correspondence evidence includes:

- Official dataset mapping documentation.
- DICOM SOP Instance UID references.
- Slice position and orientation.
- Explicit index mapping from the dataset creator.
- Validated image-to-mask registration.

Matching file names or matching dimensions alone are insufficient evidence of physical alignment.

### 6.3 Correspondence statuses

```text
PENDING
VERIFIED
PARTIALLY_VERIFIED
REJECTED
```

A mask with unresolved correspondence must not be used as verified Ground Truth.

---

## 7. Annotation Documentation

Every annotation source must have a separate annotation record.

### 7.1 Required annotation metadata

| Field | Description |
|---|---|
| `annotation_id` | Unique annotation identifier |
| `dataset_id` | Source dataset |
| `annotation_source` | Human annotator, algorithm, or dataset provider |
| `annotation_type` | Binary, multi-class, contour, or other |
| `target_structure` | Intended anatomical structure |
| `label_values` | Actual pixel or voxel values |
| `label_names` | Verified semantic mapping |
| `annotation_protocol` | Reference protocol or documentation |
| `review_status` | Verification state |
| `mapping_status` | Image-mask mapping status |

### 7.2 Annotation verification checklist

- [ ] Original annotation documentation has been reviewed.
- [ ] Actual pixel values have been inspected.
- [ ] Label values have been mapped to semantic structures.
- [ ] Target anatomy has been confirmed.
- [ ] Annotation resolution has been checked.
- [ ] Correspondence to source DICOM has been established.
- [ ] Physical alignment has been checked.
- [ ] Any known limitations have been documented.

### 7.3 Annotation status

```text
NOT_INSPECTED
INSPECTED
MAPPING_VERIFIED
SEMANTICS_VERIFIED
CLINICALLY_REVIEWED
APPROVED_FOR_EVALUATION
REJECTED
```

Only data meeting the required criteria may be approved for evaluation.

---

## 8. Dataset Quality Assessment

Each dataset must be assessed before it is used for model development.

### 8.1 Image quality checks

| Check | Purpose |
|---|---|
| File integrity | Detect corrupted or unreadable files |
| DICOM metadata | Confirm required imaging metadata |
| Series consistency | Ensure slices belong to one series |
| Geometry consistency | Confirm valid physical coordinates |
| HU conversion | Confirm intensity conversion |
| Slice completeness | Detect missing or duplicate slices |
| Image resolution | Record dimensions and spacing |
| Contrast status | Identify imaging protocol when possible |

### 8.2 Annotation quality checks

| Check | Purpose |
|---|---|
| Label consistency | Detect unexpected label values |
| Mask completeness | Identify missing annotation slices |
| Image-mask alignment | Confirm spatial correspondence |
| Anatomical plausibility | Identify potential annotation problems |
| Inter-annotator agreement | Measure agreement when multiple annotations exist |
| Annotation protocol | Confirm target definition |

### 8.3 Quality status

Assign one of the following statuses:

```text
NOT_ASSESSED
PASS
PASS_WITH_LIMITATIONS
FAIL
PENDING_REVIEW
```

A dataset that fails a critical image geometry or Ground Truth validation requirement must not be included in the validated benchmark.

---

## 9. Dataset Splitting and Leakage Prevention

### 9.1 Split levels

Use patient-level splitting.

```text
TRAIN
VALIDATION
TEST
```

All slices, series, and derived files belonging to the same patient must remain in the same split.

### 9.2 Split record

| Field | Description |
|---|---|
| `patient_id` | Pseudonymous patient ID |
| `dataset_id` | Dataset identifier |
| `split` | TRAIN, VALIDATION, or TEST |
| `split_version` | Split version |
| `split_date` | Split creation date |
| `split_method` | Splitting method |
| `seed` | Random seed, if applicable |

### 9.3 Leakage prevention

The project must prevent:

- Slices from the same patient appearing in different splits.
- Duplicate scans appearing across splits.
- Derived images from the same original study crossing splits.
- Test data being used for training or hyperparameter tuning.
- Test Ground Truth being used to manually optimize predictions.

Maintain a versioned split manifest and verify patient-level uniqueness programmatically.

---

## 10. Recommended Dataset Directory Organization

Keep original data separate from derived artifacts.

```text
data/
├── raw/
│   ├── internal/
│   └── visual_lab/
│       ├── Dicom-Originals/
│       ├── FatImages/
│       ├── GroundTruth-CombinedRange/
│       ├── GroundTruth-HigherRange/
│       └── GroundTruth-FatRange/
│
├── inventory/
│   ├── dataset_inventory.csv
│   ├── file_inventory.csv
│   ├── dicom_metadata.csv
│   └── correspondence_manifest.csv
│
├── interim/
│   ├── converted_volumes/
│   └── aligned_annotations/
│
├── processed/
│   ├── images/
│   ├── masks/
│   └── manifests/
│
├── splits/
│   ├── train.csv
│   ├── validation.csv
│   └── test.csv
│
└── predictions/
    ├── model_version/
    └── experiment_id/
```

This is a proposed organization. Do not move or rename existing original data without explicit approval.

### 10.1 Directory rules

- `raw/`: Original source data; read-only during processing.
- `inventory/`: Metadata and inventory files.
- `interim/`: Temporary derived data.
- `processed/`: Validated and standardized inputs.
- `splits/`: Versioned patient-level split manifests.
- `predictions/`: Model outputs and experiment artifacts.

Add patient data directories to `.gitignore`.

---

## 11. Dataset Manifest

Maintain a machine-readable dataset manifest.

Example:

```json
{
  "dataset_id": "DATASET_PUBLIC_001",
  "dataset_name": "Visual Lab Cardiac Fat Database",
  "version": "1.0",
  "source_url": "https://visual.ic.uff.br/en/cardio/ctfat/",
  "download_date": null,
  "license": "PENDING_VERIFICATION",
  "patient_count": null,
  "study_count": null,
  "series_count": null,
  "image_count": null,
  "annotation_count": null,
  "modality": "CT",
  "annotation_semantics": "UNKNOWN",
  "image_mask_correspondence": "PENDING",
  "quality_status": "NOT_ASSESSED",
  "approved_for_training": false,
  "approved_for_evaluation": false
}
```

All counts and status fields must be populated from verified inspection results.

---

## 12. Dataset Inspection Workflow

Follow this sequence when inspecting a new dataset.

### Step 1 — Register the dataset

- Assign a dataset ID.
- Record the source.
- Record download or acquisition information.
- Check license and access authorization.

### Step 2 — Inventory files

- Enumerate files.
- Record extensions and sizes.
- Calculate checksums.
- Count files by type.
- Identify unreadable or unexpected files.

### Step 3 — Inspect DICOM

- Read metadata.
- Group images by study and series.
- Check dimensions.
- Verify HU conversion.
- Reconstruct physical geometry.
- Check missing or duplicate slices.

### Step 4 — Inspect annotations

- Identify file formats.
- Inspect pixel values and dimensions.
- Determine label structure.
- Review source documentation.
- Identify the target anatomical structure.

### Step 5 — Establish correspondence

- Map each annotation to the correct image.
- Verify spatial alignment.
- Document transformations.
- Reject uncertain mappings.

### Step 6 — Quality assessment

- Run image quality checks.
- Run mask quality checks.
- Record limitations.
- Assign quality status.

### Step 7 — Approve usage

Determine whether the dataset is approved for:

- Application testing.
- Preprocessing development.
- Model training.
- Validation.
- Final benchmark evaluation.

Approval for one purpose does not automatically mean approval for all purposes.

---

## 13. Dataset Usage Matrix

| Dataset status | Application testing | Training | Validation | Final testing |
|---|---:|---:|---:|---:|
| Raw DICOM, no labels | Yes | No supervised training | No supervised evaluation | No supervised evaluation |
| Unverified masks | Limited technical testing | No | No | No |
| Verified image-mask correspondence, unverified semantics | Technical testing only | No | No | No |
| Verified labels and geometry | Yes | Yes, subject to split | Yes, subject to split | Yes, subject to split |
| Clinically reviewed reference labels | Yes | Subject to study design | Yes | Preferred reference where available |

The table describes general eligibility, not automatic approval. License, access permissions, and the approved study design must also be satisfied.

---

## 14. Known Limitations and Risks

Potential dataset limitations include:

1. Small number of independent patients.
2. Different CT acquisition protocols.
3. Contrast and non-contrast imaging differences.
4. Variable slice thickness and spacing.
5. Different reconstruction kernels.
6. Annotation inconsistency.
7. Incomplete image-mask correspondence.
8. Unknown HU range or anatomical ROI definition.
9. Differences between public research data and intended deployment data.
10. Limited external validation.

These are risks to investigate, not confirmed defects of the current dataset.

The project must report actual limitations discovered during inspection.

### 14.1 Phase 2 local inspection findings (2026-11-07)

The verified local root is `datasets/`. The read-only inventory found:

| Category | Files | Bytes | Verified encoding/inspection |
|---|---:|---:|---|
| `Dicom-Originals` | 878 | 467,710,266 | All headers readable; all pixel payloads decoded; all report Modality CT and dimensions 512×512 |
| `FatImages` | 926 | 243,743,572 | All readable BMP; 512×512, grayscale `L`, 8-bit |
| `GroundTruth-CombinedRange` | 849 | 667,726,614 | All readable BMP; 512×512, RGB, 24-bit |
| `GroundTruth-HigherRange` | 849 | 667,726,614 | All readable BMP; 512×512, RGB, 24-bit |
| `GroundTruth-FatRange` | 844 | 663,795,872 | All readable BMP; 512×512, RGB, 24-bit |

No unexpected extensions, empty subdirectories, corrupted DICOM pixel payloads, or corrupted BMP files were observed. All DICOM files had Rescale Slope 1 and Rescale Intercept −1024; this establishes metadata availability, not an independent clinical validation of converted HU values. One orientation was observed. Among instances grouped into valid-UID series, physical slice spacing was approximately 3 mm; nine groups containing 380 instances passed Phase 1 series geometry validation.

**Critical UID finding:** 498 of 878 DICOM instances had one or more syntactically invalid required Study/Series/SOP UIDs (1,494 invalid UID fields in total). These files remained readable and pixel-decodable but were excluded from valid series grouping. Therefore the nine UID-valid groups are not a complete series inventory and must not be interpreted as the total number of studies or patients.

Non-empty PatientName, PatientID, and PatientBirthDate tags were present in all 878 DICOM files. No values were written to reports. Treat the source as directly identifying and keep it access-controlled.

Exact SHA-256 comparison of the 3,468 BMP files found 39 duplicate copies in 39 digest groups: 38 groups spanned `GroundTruth-CombinedRange` and `GroundTruth-HigherRange`, and one repeated within `GroundTruth-FatRange`. Duplicate files were reported only; none were removed or changed.

No unique exact filename-stem match was found between DICOM files and any BMP category. All categories have 512×512 images, but shared dimensions do not establish correspondence. DICOM/BMP slice mapping remains `UNKNOWN`.

These findings describe file encoding and technical metadata only. They do not verify dataset provenance, license, patient count, cardiac suitability, HU correctness, annotation meaning, or clinical validity. See `reports/phase2/` for the detailed aggregated reports.

---

## 15. Dataset Inspection Log

Use the following table to record completed inspection activities.

| Date | Dataset ID | Activity | Files or cases inspected | Findings | Status | Reviewer |
|---|---|---|---|---|---|---|
| TBD | DATASET_PUBLIC_001 | Initial inventory | TBD | Pending | PENDING | TBD |
| TBD | DATASET_INTERNAL_001 | DICOM inspection | TBD | Pending | PENDING | TBD |
| TBD | DATASET_UNLABELED_001 | DICOM inspection | TBD | Pending | PENDING | TBD |

Do not replace `TBD` or `Pending` with invented inspection results.

---

## 16. Open Questions

| ID | Question | Required evidence | Status |
|---|---|---|---|
| DS-01 | What is the exact number of independent patients? | File inventory and patient mapping | OPEN |
| DS-02 | How many CT series are available? | DICOM series inventory | OPEN |
| DS-03 | What is the meaning of each Ground Truth directory? | Original dataset documentation | OPEN |
| DS-04 | Are annotation files binary or multi-class? | Pixel-value inspection | OPEN |
| DS-05 | Are annotations mapped to DICOM slices? | Source references or verified mapping | OPEN |
| DS-06 | Are FatImages original HU images or transformed visual images? | Pixel-level comparison | OPEN |
| DS-07 | What are the image acquisition protocols? | DICOM metadata | OPEN |
| DS-08 | What is the dataset license? | Official license terms | OPEN |
| DS-09 | Are internal CT data authorized for research use? | Data governance approval | OPEN |
| DS-10 | Which cases are eligible for training and evaluation? | Quality assessment and split manifest | OPEN |

---

## 17. Implementation Requirements for Codex

When implementing dataset ingestion and inspection:

1. Read this document and `DATA_DICTIONARY.md` first.
2. Never modify original data.
3. Generate file inventories and checksums.
4. Inspect DICOM metadata without exposing patient identifiers.
5. Reconstruct CT volumes using verified physical geometry.
6. Check whether HU conversion has already been applied by the library.
7. Inspect masks using actual pixel values, not folder names.
8. Preserve image-mask provenance.
9. Keep uncertain label mappings explicitly marked as unknown.
10. Separate raw, interim, processed, and prediction data.
11. Create reproducible dataset manifests.
12. Enforce patient-level splitting.
13. Do not approve unverified data for supervised evaluation.
14. Add tests for DICOM loading, image geometry, mask alignment, and file integrity.
15. Report what has actually been inspected, what passed, and what remains unresolved.

Codex must not invent patient counts, label meanings, annotation protocols, or dataset quality results.

---

## 18. Document Status

| Area | Status |
|---|---|
| Dataset source inventory | Partially documented |
| Public dataset source | Identified |
| Internal dataset source | Reported; details pending |
| Directory structure | Reported; contents pending inspection |
| DICOM metadata | Pending inspection |
| Annotation semantics | Pending verification |
| Image-mask correspondence | Pending verification |
| Dataset license | Pending verification |
| Quality assessment | Pending |
| Patient-level split | Pending |
| Training approval | Not yet approved |
| Final evaluation approval | Not yet approved |

**Final principle:** A dataset is not ready for model training or evaluation simply because it contains CT images and files named Ground Truth. CardioFat AI must establish data provenance, annotation semantics, image-mask correspondence, physical geometry, and permitted usage before treating any annotation as a valid reference standard.

## Latest owner confirmation and training preparation

The project owner reports a physician confirmed all dataset annotations. This is recorded as USER_REPORTED_EXPERT_CONFIRMATION, not an independently inspected signed clinical protocol. Previous UNKNOWN findings remain historical observations; annotation anatomy now has owner-reported expert support. Technical DICOM/BMP correspondence and exact digital label decoding are still unresolved.

Nine BMPs sampled (three per GroundTruth-like category) contained mixed RGB colors. The strict pure-channel convention rejected all nine. Do not infer that the annotations are anatomically incorrect; obtain the original palette/export convention or a confirmed exact palette. Software now supports fail-closed exact-palette decoding and complete explicitly mapped slice assembly. No patient-derived labels were exported for training. See reports/full_audit/TRAINING_COLOR_ENCODING_SAMPLE.json and the training readiness guide.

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
