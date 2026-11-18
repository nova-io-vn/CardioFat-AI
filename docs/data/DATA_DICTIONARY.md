# DATA DICTIONARY — CardioFat AI

## Import resource diagnostics (2026-11-17)

The following non-identifying fields apply to import rejection details:

| Field | Type | Meaning |
|---|---|---|
| `series_results[].volume_voxel_count` | integer | Rows × Columns × instance count for a series rejected by the volume budget |
| `series_results[].max_volume_voxels` | positive integer | Effective configured per-series resource budget |
| `details.max_volume_voxels` | positive integer | Effective budget when no series could be imported |

These are resource diagnostics, not clinical measurements or data-quality labels.
They contain no source DICOM UIDs, file names or patient tags.

**Document path:** `docs/data/DATA_DICTIONARY.md`  
**Project:** CardioFat AI  
**Document type:** Data Dictionary  
**Status:** Draft — Requires dataset and clinical protocol verification  
**Version:** 1.0

---

## 1. Purpose

This document defines the data fields, naming conventions, units, types, validation rules, and relationships used throughout CardioFat AI.

The data dictionary covers:

1. Patient and study identification.
2. DICOM image metadata.
3. CT image intensity and Hounsfield Units (HU).
4. 3D image geometry.
5. Ground Truth and segmentation masks.
6. AI prediction outputs.
7. EAT volume quantification.
8. Model configuration and experiment records.
9. Benchmark and clinical review records.

The objective is to ensure that image processing, segmentation, quantification, evaluation, and result export use consistent and traceable data.

**Important:** This dictionary defines the intended data structure. It does not establish the clinical meaning of existing dataset labels. Label semantics, HU ranges, ROI definitions, and annotation conventions must be verified against the original dataset documentation.

---

## 2. General Naming Conventions

### 2.1 Field naming

Use `snake_case` for Python variables, JSON keys, database fields, and exported metadata.

Examples:

- `patient_id`
- `study_instance_uid`
- `pixel_spacing`
- `eat_volume_ml`
- `model_version`

### 2.2 Data types

| Type | Description | Example |
|---|---|---|
| `string` | Text | `"CT"` |
| `integer` | Whole number | `512` |
| `float` | Decimal number | `0.625` |
| `boolean` | True/false | `true` |
| `datetime` | Date and time | ISO 8601 |
| `array` | Ordered collection | `[0.7, 0.7, 1.0]` |
| `object` | Structured data | `{...}` |
| `null` | Unknown or unavailable | `null` |

### 2.3 Missing and unknown values

Use the following conventions:

- `null`: Value is unavailable or has not been provided.
- `UNKNOWN`: Meaning or semantics have not been verified.
- `NOT_APPLICABLE`: Field does not apply to the current record.
- `PENDING_VERIFICATION`: Value exists but has not been validated.

Do not replace unknown values with arbitrary defaults.

### 2.4 Units

All physical measurements must explicitly declare their units.

| Measurement | Standard unit |
|---|---|
| Pixel spacing | mm |
| Slice spacing | mm |
| Voxel volume | mm³ |
| EAT volume | mL |
| Image intensity | HU |
| Processing time | seconds |
| Segmentation metrics | 0–1 |
| Volume error | mL |

---

## 3. Patient and Study Identification

### 3.1 Patient record

The system must not use directly identifiable patient information in application logs, benchmark exports, or public experiment reports.

| Field | Type | Required | Description |
|---|---|---|---|
| `patient_id` | string | Yes | Internal pseudonymous patient identifier |
| `source_patient_id_hash` | string/null | No | Optional irreversible or controlled pseudonymous mapping reference |
| `dataset_id` | string | Yes | Dataset identifier |
| `data_source` | string | Yes | Source dataset or approved internal source |
| `consent_status` | string/null | No | Data-use authorization status, if applicable |
| `created_at` | datetime | Yes | Record creation time |

Example:

```json
{
  "patient_id": "PATIENT_0001",
  "dataset_id": "CARDIOFAT_DATASET_001",
  "data_source": "Visual Lab Cardiac Fat Database",
  "consent_status": null,
  "created_at": "2026-01-01T10:00:00Z"
}
```

The example is illustrative only.

### 3.2 Study and series record

| Field | Type | Required | Description |
|---|---|---|---|
| `study_id` | string | Yes | Internal study identifier |
| `series_id` | string | Yes | Internal series identifier |
| `study_instance_uid` | string | Preferred | DICOM Study Instance UID |
| `series_instance_uid` | string | Preferred | DICOM Series Instance UID |
| `modality` | string | Yes | Expected CT for the current project |
| `study_date` | string/null | No | Study date; minimize or remove where unnecessary |
| `series_description` | string/null | No | DICOM Series Description |
| `manufacturer` | string/null | No | Scanner manufacturer |
| `model_name` | string/null | No | Scanner model |
| `body_part_examined` | string/null | No | Body part description |
| `contrast_status` | string/null | No | Contrast status, only when verified |
| `number_of_instances` | integer | Yes | Number of images in the series |

**Rules:**

- One processing volume must represent one validated image series.
- Do not combine slices from different series into one volume.
- DICOM UIDs may be retained internally for traceability under appropriate access controls.
- Do not expose patient names, patient IDs, birth dates, or other direct identifiers in logs or public reports.
- `contrast_status` must not be inferred from a folder name.

---

## 4. DICOM Metadata Dictionary

The following fields are relevant to reading CT images and reconstructing their spatial geometry.

| Field | DICOM attribute | Type | Description |
|---|---|---|---|
| `patient_id` | Patient ID `(0010,0020)` | string | Patient identifier; must be pseudonymized in application outputs |
| `study_instance_uid` | `(0020,000D)` | string | Unique study identifier |
| `series_instance_uid` | `(0020,000E)` | string | Unique series identifier |
| `sop_instance_uid` | `(0008,0018)` | string | Unique image instance identifier |
| `modality` | `(0008,0060)` | string | Imaging modality |
| `rows` | `(0028,0010)` | integer | Image height |
| `columns` | `(0028,0011)` | integer | Image width |
| `pixel_spacing` | `(0028,0030)` | float array | Row and column spacing in mm |
| `image_position_patient` | `(0020,0032)` | float array | Image position in patient coordinates |
| `image_orientation_patient` | `(0020,0037)` | float array | Row and column direction cosines |
| `slice_thickness` | `(0018,0050)` | float/null | Nominal slice thickness in mm |
| `rescale_slope` | `(0028,1053)` | float | Intensity rescale slope |
| `rescale_intercept` | `(0028,1052)` | float | Intensity rescale intercept |
| `pixel_representation` | `(0028,0103)` | integer | Signed or unsigned pixel representation |
| `bits_stored` | `(0028,0101)` | integer | Number of stored bits |
| `transfer_syntax_uid` | `(0002,0010)` | string | Transfer syntax |
| `photometric_interpretation` | `(0028,0004)` | string | Pixel interpretation |

### 4.1 Image dimensions

Expected representation:

```json
{
  "rows": 512,
  "columns": 512,
  "number_of_slices": 120
}
```

These values are examples, not fixed requirements. Actual dimensions must be read from the DICOM series.

### 4.2 Hounsfield Unit conversion

For original stored pixel value `pixel_value`, the standard rescale relationship is:

\[
HU = pixel\_value \times RescaleSlope + RescaleIntercept
\]

Fields:

| Field | Type | Unit | Description |
|---|---|---|---|
| `pixel_value` | integer/float | Raw stored value | Original pixel value |
| `rescale_slope` | float | None | DICOM rescale slope |
| `rescale_intercept` | float | None | DICOM rescale intercept |
| `hu_volume` | float array | HU | Converted image intensity |

**Critical implementation rules:**

1. Read slope and intercept from the appropriate image metadata.
2. Check whether the selected DICOM library has already applied rescale conversion.
3. Never apply slope and intercept twice.
4. Do not assume every CT series has identical rescale parameters.
5. Validate converted values against the original image and known metadata.
6. Preserve the original pixel data separately when practical.

The system must record whether the loaded image is in raw stored values or HU.

Suggested field:

```json
{
  "intensity_unit": "HU",
  "rescale_applied": true,
  "rescale_method": "DICOM_RESCALE"
}
```

---

## 5. 3D Image Geometry

Correct geometry is essential for spatial visualization, mask alignment, and physical volume calculation.

### 5.1 Geometry fields

| Field | Type | Unit | Description |
|---|---|---|---|
| `volume_shape` | integer array | voxels | 3D array dimensions |
| `spacing_x` | float | mm | Physical spacing along X |
| `spacing_y` | float | mm | Physical spacing along Y |
| `spacing_z` | float | mm | Physical spacing between reconstructed slices |
| `origin` | float array | mm | Physical coordinate of volume origin |
| `direction_matrix` | float matrix | None | Orientation matrix |
| `coordinate_system` | string | None | Coordinate convention used |
| `slice_order` | string | None | Verified slice ordering |
| `geometry_validated` | boolean | None | Whether geometry passed validation |

### 5.2 Axis order

The implementation must define one canonical array order and use it consistently.

Recommended internal convention:

```text
volume[z, y, x]
```

Where:

- `z`: slice index.
- `y`: row index.
- `x`: column index.

The system must explicitly document any conversion performed when reading, displaying, exporting, or passing arrays to a model.

Do not assume that every library uses the same axis convention.

### 5.3 Slice spacing

`SliceThickness` and actual distance between adjacent slice positions are not necessarily identical.

Prefer calculating inter-slice distance from validated DICOM image positions and orientation.

For a consistently oriented series, the physical displacement between adjacent slices can be derived from their positions projected onto the slice normal.

If slice positions are missing, inconsistent, or irregular:

- Mark geometry as requiring verification.
- Do not silently substitute `SliceThickness`.
- Do not report a validated physical volume until the spacing has been established.

### 5.4 Geometry example

```json
{
  "volume_shape": [120, 512, 512],
  "spacing_x": 0.7,
  "spacing_y": 0.7,
  "spacing_z": 1.0,
  "origin": [0.0, 0.0, 0.0],
  "direction_matrix": [
    [1.0, 0.0, 0.0],
    [0.0, 1.0, 0.0],
    [0.0, 0.0, 1.0]
  ],
  "coordinate_system": "LPS",
  "geometry_validated": false
}
```

This is a structural example only. Actual values must come from DICOM metadata.

---

## 6. Segmentation and Label Dictionary

### 6.1 Semantic labels

The following concepts must be distinguished:

| Label | Meaning | Verification status |
|---|---|---|
| `EAT` | Epicardial adipose tissue | Clinical definition required |
| `PERICARDIUM` | Pericardial boundary or structure | Annotation definition required |
| `PAT` | Paracardial adipose tissue | Annotation definition required |
| `BACKGROUND` | Non-target region | Must follow dataset convention |
| `UNKNOWN` | Unverified or unmapped label | Must remain explicit |

EAT is the target of CardioFat AI.

The anatomical distinction between EAT and fat outside the visceral pericardial boundary must be respected. A simple HU threshold cannot establish this boundary by itself.

### 6.2 Mask fields

| Field | Type | Description |
|---|---|---|
| `mask_id` | string | Unique mask identifier |
| `patient_id` | string | Pseudonymous patient identifier |
| `series_id` | string | Associated image series |
| `mask_type` | string | Ground Truth, AI prediction, or reviewed mask |
| `label_mapping_version` | string | Version of verified label mapping |
| `mask_format` | string | NIfTI, NRRD, DICOM SEG, or another format |
| `mask_shape` | integer array | Mask dimensions |
| `mask_spacing` | float array | Physical spacing |
| `mask_origin` | float array | Physical origin |
| `mask_direction` | float matrix | Orientation |
| `annotation_source` | string/null | Annotation source |
| `annotation_status` | string | Verification status |
| `created_at` | datetime | Creation time |

### 6.3 Mask categories

Use these values for `mask_type`:

```text
GROUND_TRUTH
AI_PREDICTION
PHYSICIAN_REVIEWED
MANUAL_ANNOTATION
```

Do not use `GROUND_TRUTH` for a mask simply because it is stored in a folder named `GroundTruth`.

The dataset's label definitions and mapping must first be verified.

### 6.4 Label encoding

Use an explicit mapping configuration.

Example:

```json
{
  "label_mapping_version": "1.0",
  "labels": {
    "0": "BACKGROUND",
    "1": "EAT",
    "2": "UNKNOWN"
  },
  "mapping_status": "PENDING_VERIFICATION"
}
```

The values above are examples only. They must not be applied to real dataset masks without inspecting their actual values and original documentation.

### 6.5 Mask alignment validation

Before comparing a prediction against Ground Truth, verify:

- Same patient and study.
- Same image series.
- Same dimensions or a documented resampling procedure.
- Same physical coordinate system.
- Same origin.
- Same spacing.
- Same direction matrix.
- Correct label mapping.
- No unintended crop, resize, or orientation change.

If alignment cannot be established, the comparison must be rejected or explicitly marked invalid.

---

## 7. ROI and Algorithm Configuration

CardioFat AI may use an HU range and anatomical ROI as part of its segmentation pipeline.

The values must be configurable and versioned rather than hard-coded throughout the application.

### 7.1 Configuration fields

| Field | Type | Unit | Description |
|---|---|---|---|
| `config_id` | string | None | Configuration identifier |
| `config_version` | string | None | Configuration version |
| `hu_min` | float/null | HU | Lower intensity threshold |
| `hu_max` | float/null | HU | Upper intensity threshold |
| `roi_definition` | string | None | ROI definition method |
| `roi_definition_version` | string | None | ROI protocol version |
| `include_boundary` | boolean/null | None | Boundary inclusion rule |
| `postprocessing_enabled` | boolean | None | Whether postprocessing is enabled |
| `postprocessing_method` | string/null | None | Postprocessing method |
| `minimum_component_size` | integer/null | voxels | Optional component filter |
| `resampling_enabled` | boolean | None | Whether resampling is applied |
| `target_spacing` | float array/null | mm | Target spacing, if resampling is used |

### 7.2 Configuration example

```json
{
  "config_id": "EAT_CONFIG_001",
  "config_version": "1.0",
  "hu_min": null,
  "hu_max": null,
  "roi_definition": "PENDING_VERIFICATION",
  "roi_definition_version": null,
  "postprocessing_enabled": false,
  "postprocessing_method": null,
  "minimum_component_size": null,
  "resampling_enabled": false,
  "target_spacing": null
}
```

Do not use a universal HU threshold or ROI definition before confirming the dataset protocol and intended clinical definition.

---

## 8. EAT Volume Quantification

### 8.1 Required fields

| Field | Type | Unit | Description |
|---|---|---|---|
| `quantification_id` | string | None | Unique calculation ID |
| `patient_id` | string | None | Pseudonymous patient ID |
| `series_id` | string | None | Associated image series |
| `mask_id` | string | None | Mask used for calculation |
| `voxel_count` | integer | voxels | Number of target voxels |
| `voxel_volume_mm3` | float | mm³ | Physical volume of one voxel |
| `eat_volume_mm3` | float | mm³ | Total EAT volume |
| `eat_volume_ml` | float | mL | Total EAT volume in mL |
| `quantification_status` | string | None | Calculation status |
| `geometry_validated` | boolean | None | Whether physical geometry is validated |
| `label_mapping_version` | string | None | Label mapping used |
| `calculated_at` | datetime | None | Calculation timestamp |

### 8.2 Volume calculation

For a regular voxel grid:

\[
V_{voxel} = spacing_x \times spacing_y \times spacing_z
\]

\[
V_{EAT,mm^3} = N_{EAT} \times V_{voxel}
\]

\[
V_{EAT,mL} = \frac{V_{EAT,mm^3}}{1000}
\]

Where:

- \(N_{EAT}\): Number of voxels classified as EAT.
- `spacing_x`: Voxel spacing along X.
- `spacing_y`: Voxel spacing along Y.
- `spacing_z`: Voxel spacing along Z.

This formula assumes a regular grid with validated spacing.

For irregular slice spacing, the implementation must use an appropriate per-slice physical-volume calculation or resample to a validated regular grid before applying the regular-grid formula.

### 8.3 Example

```json
{
  "quantification_id": "QUANT_0001",
  "patient_id": "PATIENT_0001",
  "series_id": "SERIES_0001",
  "mask_id": "MASK_0001",
  "voxel_count": 100000,
  "voxel_volume_mm3": 0.49,
  "eat_volume_mm3": 49000.0,
  "eat_volume_ml": 49.0,
  "quantification_status": "EXAMPLE_ONLY",
  "geometry_validated": false,
  "label_mapping_version": null
}
```

The example demonstrates the calculation only. It is not a clinical result.

### 8.4 Quantification status

Allowed values:

```text
SUCCESS
FAILED
INVALID_GEOMETRY
INVALID_MASK
UNKNOWN_LABEL_MAPPING
PENDING_REVIEW
```

A calculation must not be marked `SUCCESS` if geometry or label mapping is invalid.

---

## 9. Model and Prediction Metadata

### 9.1 Model record

| Field | Type | Description |
|---|---|---|
| `model_id` | string | Unique model identifier |
| `model_name` | string | Model name |
| `model_version` | string | Model version |
| `architecture` | string | Model architecture |
| `framework` | string | Implementation framework |
| `checkpoint_path` | string/null | Model weight location |
| `checkpoint_hash` | string/null | Checkpoint checksum |
| `input_shape` | array/null | Expected input shape |
| `input_spacing` | array/null | Expected input spacing |
| `preprocessing_version` | string | Preprocessing version |
| `training_dataset_version` | string/null | Training dataset version |
| `created_at` | datetime | Model creation time |

### 9.2 Prediction record

| Field | Type | Description |
|---|---|---|
| `prediction_id` | string | Unique prediction identifier |
| `patient_id` | string | Pseudonymous patient ID |
| `series_id` | string | Associated series |
| `model_id` | string | Model identifier |
| `model_version` | string | Model version |
| `config_version` | string | Configuration version |
| `prediction_mask_id` | string | Predicted mask identifier |
| `inference_time_seconds` | float | Model inference duration |
| `end_to_end_time_seconds` | float | Total processing duration |
| `prediction_status` | string | Prediction status |
| `error_code` | string/null | Error code if failed |
| `created_at` | datetime | Prediction timestamp |

Inference time and end-to-end time must be measured separately.

---

## 10. Benchmark and Evaluation Data

### 10.1 Dataset split

Allowed values:

```text
TRAIN
VALIDATION
TEST
NOT_ASSIGNED
```

Splitting must happen at patient level, not slice level.

All studies belonging to the same patient must be kept within the same split unless a documented study design explicitly requires otherwise.

### 10.2 Segmentation metrics

| Field | Type | Range/Unit | Description |
|---|---|---|---|
| `dice_score` | float/null | 0–1 | Dice similarity coefficient |
| `iou_score` | float/null | 0–1 | Intersection over Union |
| `precision` | float/null | 0–1 | Positive predictive value |
| `recall` | float/null | 0–1 | Sensitivity |
| `hd95_mm` | float/null | mm | 95th percentile Hausdorff distance |

Metric definitions, empty-mask handling, and aggregation method must be documented in the benchmark protocol.

### 10.3 Volume evaluation metrics

| Field | Type | Unit | Description |
|---|---|---|---|
| `predicted_eat_volume_ml` | float/null | mL | AI predicted volume |
| `reference_eat_volume_ml` | float/null | mL | Reference volume |
| `absolute_volume_error_ml` | float/null | mL | Absolute volume difference |
| `relative_volume_error` | float/null | Ratio or % | Relative volume difference |

Definitions:

\[
AbsoluteError = |V_{prediction} - V_{reference}|
\]

\[
RelativeError = \frac{|V_{prediction} - V_{reference}|}{V_{reference}}
\]

If the reference volume is zero, relative error must be marked undefined or handled according to a predefined evaluation protocol. Do not divide by zero.

### 10.4 Benchmark record

```json
{
  "benchmark_id": "BENCH_0001",
  "patient_id": "PATIENT_0001",
  "dataset_version": "DATASET_V1",
  "split": "TEST",
  "model_id": "MODEL_001",
  "model_version": "1.0",
  "dice_score": null,
  "iou_score": null,
  "precision": null,
  "recall": null,
  "hd95_mm": null,
  "predicted_eat_volume_ml": null,
  "reference_eat_volume_ml": null,
  "absolute_volume_error_ml": null,
  "relative_volume_error": null,
  "inference_time_seconds": null,
  "end_to_end_time_seconds": null,
  "hardware": null,
  "evaluation_status": "PENDING"
}
```

No benchmark metric may be filled with fabricated or estimated values.

---

## 11. Physician Review Data

The application must distinguish AI output from physician-reviewed results.

### 11.1 Review record

| Field | Type | Description |
|---|---|---|
| `review_id` | string | Unique review identifier |
| `prediction_id` | string | Associated prediction |
| `reviewer_id` | string/null | Pseudonymous reviewer identifier |
| `review_status` | string | Review state |
| `reviewed_mask_id` | string/null | Corrected or approved mask |
| `correction_applied` | boolean | Whether a correction was made |
| `review_comment` | string/null | Review note |
| `reviewed_at` | datetime/null | Review timestamp |

### 11.2 Review statuses

```text
NOT_REVIEWED
IN_REVIEW
APPROVED
CORRECTED
REJECTED
NEEDS_REPROCESSING
```

The system must never present an unreviewed AI result as a physician-approved result.

---

## 12. Data Validation Rules

### 12.1 DICOM validation

Before processing a series:

- Confirm modality is CT.
- Confirm image dimensions are readable.
- Confirm pixel data is available.
- Confirm required rescale metadata is available or that the image library provides a validated intensity representation.
- Confirm all slices belong to the intended series.
- Confirm slice ordering.
- Confirm physical geometry.
- Detect duplicate instances.
- Detect missing or inconsistent slices where possible.

### 12.2 Image geometry validation

Reject or flag a volume when:

- Pixel spacing is missing or invalid.
- Image orientation is inconsistent.
- Slice positions cannot be ordered reliably.
- Image dimensions differ unexpectedly.
- The series contains mixed geometry.
- The mask cannot be aligned with the source image.

### 12.3 Mask validation

Before calculating EAT volume:

- Verify mask dimensions.
- Verify physical geometry.
- Verify label mapping.
- Verify target label exists.
- Verify mask and image refer to the same series.
- Verify mask has not been unintentionally resized or cropped.

### 12.4 Quantification validation

- `voxel_count` must be a non-negative integer.
- Spacing values must be positive.
- Physical volume must be non-negative.
- `eat_volume_ml` must equal `eat_volume_mm3 / 1000`, within the chosen numeric tolerance.
- Do not report validated volume if geometry or label mapping is unverified.

---

## 13. Privacy and Data Governance

CardioFat AI must follow privacy-by-design principles.

1. Use pseudonymous patient identifiers in application records.
2. Avoid storing patient names and unnecessary demographics.
3. Keep DICOM originals in protected storage.
4. Do not upload medical images to external services without explicit authorization.
5. Do not include DICOM metadata containing patient identifiers in application logs.
6. Do not commit patient images, masks, or identifiers to public Git repositories.
7. Store credentials and secrets in environment variables.
8. Restrict access to raw images, annotations, and exported reports.
9. Record data provenance and transformations.
10. Ensure exported benchmark datasets are appropriately de-identified and authorized.

---

## 14. Data Versioning and Provenance

Every derived artifact should be traceable to its source.

Recommended metadata:

```json
{
  "artifact_id": "ARTIFACT_0001",
  "source_dataset_id": "CARDIOFAT_DATASET_001",
  "source_study_id": "STUDY_0001",
  "source_series_id": "SERIES_0001",
  "source_hash": null,
  "preprocessing_version": "1.0",
  "label_mapping_version": null,
  "config_version": "1.0",
  "model_version": null,
  "created_at": "2026-01-01T10:00:00Z"
}
```

Use checksums such as SHA-256 when appropriate to detect unintended file changes.

Do not overwrite original DICOM data or original dataset masks.

---

## 15. Open Questions Requiring Verification

The following items must be resolved before the data pipeline is considered validated:

| ID | Question | Required action | Status |
|---|---|---|---|
| DQ-01 | What is the exact EAT annotation definition? | Review source documentation and annotation protocol | OPEN |
| DQ-02 | What do `GroundTruth-CombinedRange`, `GroundTruth-HigherRange`, and `GroundTruth-FatRange` represent? | Inspect dataset documentation and mask values | OPEN |
| DQ-03 | Are the masks binary or multi-class? | Inspect unique pixel values and formats | OPEN |
| DQ-04 | How do mask slices map to original DICOM instances? | Verify slice correspondence | OPEN |
| DQ-05 | Are image files lossless representations of original CT values? | Compare with original DICOM | OPEN |
| DQ-06 | What HU range is used by the dataset annotation protocol? | Verify original protocol | OPEN |
| DQ-07 | Is the data contrast-enhanced or non-contrast CT? | Inspect DICOM metadata and source documentation | OPEN |
| DQ-08 | Is slice spacing regular? | Inspect image positions and orientations | OPEN |
| DQ-09 | What is the approved ROI definition? | Establish and document protocol | OPEN |
| DQ-10 | What is the permitted use and redistribution license? | Review dataset license | OPEN |

Do not close these questions based only on folder names or visual inspection.

---

## 16. Implementation Requirements for Codex

When implementing data models and processing functions:

1. Follow the field definitions in this document.
2. Keep original DICOM metadata available for traceability.
3. Preserve image geometry throughout processing.
4. Record intensity units and rescale status.
5. Use explicit label mappings.
6. Do not infer Ground Truth semantics.
7. Validate image-mask alignment before quantification.
8. Separate raw data, derived data, predictions, and reviewed outputs.
9. Record model and configuration versions.
10. Never fabricate missing metadata or evaluation results.
11. Add automated tests for HU conversion, geometry, mask alignment, and volume calculation.
12. Update this document when the data schema changes.

Any implementation decision that changes the meaning of a field must be documented and reviewed before use.

---

## 17. Document Status

| Area | Status |
|---|---|
| Naming conventions | Defined |
| DICOM metadata fields | Defined |
| HU conversion rules | Defined |
| 3D geometry fields | Defined |
| Mask schema | Defined |
| Label semantics | Pending dataset verification |
| EAT ROI definition | Pending protocol verification |
| Volume calculation | Defined, subject to geometry validation |
| Benchmark schema | Defined |
| Privacy requirements | Defined |
| Dataset-specific mappings | Pending |

**Final principle:** CardioFat AI must preserve the distinction between raw imaging data, verified Ground Truth, AI predictions, and physician-reviewed results. No clinical or quantitative result should be considered validated until its data provenance, label semantics, and physical geometry have been verified.

## Inference timing fields (2026-11-08)

### Local report drafting fields (2026-11-18)

| Field | Meaning |
|---|---|
| `report_review` | Operator checklist and bounded plain-text note; not expert verification |
| `hu_statistics` | `AVAILABLE`/`NOT_AVAILABLE`, selected voxel count, HU mean/population std/min/max; descriptive only |
| `original_ai_measurement` | Valid traced original-AI ID/count/mL, or null when not established |
| `coverage_status` | Always `NOT_INDEPENDENTLY_VERIFIED`; array size does not prove complete anatomical coverage |
| `narrative.engine` | `LOCAL_TEMPLATE`; no LLM or external request |
| `narrative.template_version` | `cardiofat-measurement-report-v1` |
| `narrative.sections` | Backend-generated technical scope, measurements, comparisons, HU, geometry and limitations |
| `narrative.relative_change_from_source_percent` | Signed percent difference vs immediate source; null if source volume is zero; not volume error |
| `narrative.status` | `DRAFT_PENDING_REVIEW` |
| `narrative.review_identity` | `NOT_AUTHENTICATED` |
| `narrative.patient_health_assessment` | `NOT_PERFORMED` |

HU statistics are computed only from Phase-1-validated HU voxels selected by
the binary mask, without any additional rescale. Empty masks have no HU
statistics. Backend measurement decimals are stored without display rounding.
Saved report JSON and MHA remain immutable per revision; reported workflow,
expert and clinical status do not change when a checklist says `CHECKED`.

All values are measured seconds, not ETAs. model_load_seconds covers model loading/checks when uncached; inference_and_quantification_seconds covers preprocessing, prediction, restoration, validation and measurement. job_processing_seconds covers worker execution through result construction before persistence. timing_scope: WORKER_START_TO_RESULT_BEFORE_PERSISTENCE_EXCLUDES_IMPORT_AND_QUEUE. Upload/import, queue time and rendering are excluded. Device remains explicit cpu/cuda. Clinical status remains NOT_VALIDATED.

## Inference progress and 3D preview (2026-11-08)

`metadata.progress`: `stage` workflow enum; `percent` integer 0..100; nullable `completed_units`/`total_units`; `unit` patch or null; `basis=WEIGHTED_WORKFLOW_STAGES_AND_COMPLETED_PATCHES`; `is_eta=false`. FAILED jobs retain their last progress, not 100. COMPLETED jobs persist 100 after saving results.

3D scene geometry uses XYZ LPS millimetres and row-major source direction. Positions/normals float32 and indices uint32 are base64 little-endian. Reference grayscale is uint8. `display_step_size` records surface approximation; `measurement_source=ORIGINAL_BINARY_VOXEL_GRID`. `heart_mask_available=false` explicitly distinguishes CT reference planes from a heart mask. Scene coordinates are display data, never reference annotations.
