# CardioFat AI

**AI-assisted Epicardial Adipose Tissue (EAT) Segmentation and Quantification from Cardiac CT**

> Research prototype / MVP — not a standalone diagnostic system.

## 1. Overview

CardioFat AI is a medical-imaging AI project that aims to support the segmentation and quantitative assessment of **epicardial adipose tissue (EAT)** from cardiac CT scans.

The system is designed to:
- import and inspect CT DICOM series;
- preserve image geometry and Hounsfield Unit (HU) information;
- identify the anatomical region relevant to EAT;
- generate EAT segmentation masks using image-processing baselines and, in later phases, deep-learning models;
- calculate EAT volume in millilitres (mL);
- display CT images with segmentation overlays for expert review;
- export measurements and experiment results.

The initial MVP focuses on a reproducible data-processing and segmentation workflow. It does not attempt to diagnose coronary artery disease, predict cardiac events, or replace clinical judgment.

## 2. Why this project?

EAT is adipose tissue located between the myocardium and the visceral layer of the pericardium. Quantifying EAT requires more than selecting all pixels within a fat-like HU range: mediastinal fat can have similar attenuation but is outside the epicardial compartment.

CardioFat AI therefore treats EAT quantification as a combination of:
1. CT image processing and HU calibration;
2. anatomical localization / pericardial boundary identification;
3. fat candidate segmentation;
4. mask review and quality control;
5. physical-volume calculation.

## 3. Project objectives

### MVP objectives
- Read one valid CT DICOM series at a time.
- Inspect series metadata, dimensions, orientation, and voxel spacing.
- Convert pixel values to HU correctly.
- Load and inspect the public reference annotations.
- Verify alignment between DICOM slices and annotation images.
- Produce an initial EAT candidate mask.
- Calculate EAT volume when a valid 3D mask and physical spacing are available.
- Visualize CT slices and segmentation overlays.
- Record limitations and failure cases.

### Later objectives
- Build an expert-reviewed training dataset.
- Fine-tune a segmentation model such as 2D/2.5D U-Net, 3D U-Net, or nnU-Net.
- Evaluate on patient-level splits and, when possible, an independent dataset.
- Improve robustness across scanners and CT acquisition protocols.

## 4. Dataset

### Primary public source

**Visual Lab – Cardiac Fat Database (Universidade Federal Fluminense, Brazil)**

- Official dataset page: https://visual.ic.uff.br/en/cardio/ctfat/
- Associated publication: Rodrigues et al. (2015), *A novel approach for the automated segmentation and volume quantification of cardiac fats on computed tomography*.
- DOI: https://doi.org/10.1016/j.cmpb.2015.09.017
- PubMed: https://pubmed.ncbi.nlm.nih.gov/26474835/

The official dataset page describes 20 cardiac CT scans and approximately 1,000 images. Consult the official page and the included dataset documentation for the exact data contents, annotation protocol, attribution, and usage conditions.

### Downloaded dataset folders

| Folder | Role in this project |
|---|---|
| `Dicom-Originals` | Original CT DICOM data; preferred source for HU values and physical geometry |
| `FatImages` | Derived fat-range images for visualization/reference; do not assume they preserve original HU |
| `GroundTruth-FatRange` | Reference annotation associated with the fat attenuation range |
| `GroundTruth-HigherRange` | Reference annotation associated with a higher/wider attenuation range |
| `GroundTruth-CombinedRange` | Combined reference annotation set |

The folder names describe related components of the same dataset, not five independent cohorts. Keep all data from one patient/case in the same train/validation/test partition.

### Annotation colors

The Visual Lab page describes the reference colors as:
- **Red:** epicardial fat (EAT).
- **Green:** mediastinal fat.
- **Blue:** the gap between epicardial and mediastinal fat, which can also be interpreted as the pericardium.
- **Black:** background; not a fat label.

The actual BMP encoding must still be inspected before implementing a label decoder. Confirm whether each file is RGB, indexed-color, or a display image with the CT image embedded. Do not assume exact RGB values based only on the appearance in File Explorer.

### Data-use note

Public availability does not automatically grant commercial-use or redistribution rights. Check the current license and terms on the official dataset page and in the downloaded files before redistribution, publication, or commercial use.

## 5. Technical approach

### 5.1 DICOM preprocessing

For each case:
1. Identify the intended CT Series UID.
2. Exclude localizer/scout images and unrelated series.
3. Order slices using physical image position and orientation, not filename order alone.
4. Inspect pixel spacing, image orientation, image position, rescale slope, and rescale intercept.
5. Convert stored pixel values to HU exactly once.
6. Check for missing slices and non-uniform slice spacing.
7. Export a geometry-preserving volume, for example NIfTI.

For conventional CT images:

```text
HU = stored_pixel_value * RescaleSlope + RescaleIntercept
```

Do not apply this transformation twice. Enhanced multi-frame CT may require additional handling and can be excluded from the first MVP if unsupported.

### 5.2 Segmentation baseline

The initial baseline may combine:
- a documented HU threshold to identify fat candidates;
- an anatomical region of interest around the heart;
- a pericardial boundary or reference mask;
- connected-component and morphological cleanup where appropriate;
- expert review and correction.

A HU threshold alone cannot reliably distinguish EAT from mediastinal fat.

### 5.3 EAT volume

When a valid 3D binary EAT mask is available:

```text
EAT volume (mL) =
    EAT voxel count
    * voxel spacing X (mm)
    * voxel spacing Y (mm)
    * voxel spacing Z (mm)
    / 1000
```

Use physical inter-slice spacing where appropriate. Do not blindly substitute `SliceThickness` for the distance between slice positions.

## 6. Planned workflow

```text
CT DICOM
   |
   v
DICOM series selection and quality checks
   |
   v
HU conversion + 3D volume reconstruction
   |
   v
Annotation decoding and DICOM/label alignment
   |
   v
Anatomical ROI / pericardial boundary
   |
   v
EAT candidate segmentation
   |
   v
Expert review and correction
   |
   v
EAT volume calculation
   |
   v
Visualization + research report
```

## 7. Four-day MVP plan

| Day | Main task | Expected deliverable |
|---|---|---|
| Day 1 | Inventory dataset, inspect DICOM metadata and series geometry | Dataset manifest and DICOM quality report |
| Day 2 | Decode annotations and verify slice alignment | One verified CT volume with aligned labels |
| Day 3 | Implement baseline segmentation, overlay visualization, and volume calculation | Single-case end-to-end prototype |
| Day 4 | Test more cases, record failures, prepare demo | MVP v0.1 and preliminary experiment log |

**Priority:** data integrity and correct image/label alignment come before model training. If the labels cannot be aligned reliably, do not train on them.

## 8. Planned technology stack

The exact stack may evolve during implementation.

| Area | Candidate tools |
|---|---|
| Language | Python 3.11 or 3.12 |
| DICOM reading | SimpleITK, pydicom |
| Numerical processing | NumPy, SciPy |
| Image processing | scikit-image |
| Medical-image formats | NIfTI via SimpleITK / nibabel |
| Annotation review | 3D Slicer |
| Deep learning | PyTorch, MONAI |
| Segmentation framework | U-Net / nnU-Net |
| Visualization | 3D Slicer, VTK or PyVista |
| Rapid MVP interface | Streamlit |
| Reports | JSON / CSV / PDF |

## 9. Suggested repository structure

```text
CardioFat-AI/
├── README.md
├── requirements.txt
├── app.py
├── data/
│   ├── raw/                 # Original data; do not modify
│   ├── interim/             # Inspection and intermediate outputs
│   ├── processed/           # Verified images and masks
│   └── metadata/             # Pseudonymous manifests and QC reports
├── src/
│   ├── dicom/
│   ├── preprocessing/
│   ├── annotations/
│   ├── segmentation/
│   ├── quantification/
│   └── visualization/
├── experiments/
├── models/
├── outputs/
└── docs/
    ├── PROJECT_DESCRIPTION.md
    ├── annotation_protocol.md
    └── experiment_log.md
```

Do not commit patient-identifiable DICOM files, private clinical data, model secrets, or large datasets to a public Git repository.

## 10. Evaluation plan

When verified reference masks are available, consider:
- Dice Similarity Coefficient (DSC);
- Intersection over Union (IoU);
- sensitivity and precision;
- EAT volume absolute error (mL);
- relative volume error;
- Bland–Altman analysis or intraclass correlation when appropriate;
- processing time;
- qualitative failure-case review.

Split data by **patient/case**, not by individual slice. Slices from one patient must not appear in both training and test sets.

With a small dataset, results are exploratory. External validation is needed before making claims about generalization.

## 11. Privacy, safety, and research integrity

- Use pseudonymous case identifiers.
- Keep original data read-only.
- Do not expose patient names, IDs, dates of birth, or other identifying DICOM metadata in logs or screenshots.
- Use clinical data only with the required institutional authorization and safeguards.
- Do not upload identifiable scans to external services without authorization.
- Do not invent Dice scores, volume errors, clinician approval, or clinical outcomes.
- Clearly distinguish reference annotations, model predictions, and expert-corrected masks.

**Intended use:** CardioFat AI is a research prototype for AI-assisted EAT segmentation and quantification. It is not a standalone diagnostic device and does not replace qualified clinical interpretation.

## 12. References

1. Visual Lab, Universidade Federal Fluminense. *Cardiac Fat Database – Computed Tomography.* https://visual.ic.uff.br/en/cardio/ctfat/
2. Rodrigues, É. O., Morais, F. F. C., Morais, N. A. O. S., Conci, L. S., Neto, L. V., & Conci, A. (2015). *A novel approach for the automated segmentation and volume quantification of cardiac fats on computed tomography*. **Computer Methods and Programs in Biomedicine, 123**, 109–128. https://doi.org/10.1016/j.cmpb.2015.09.017
3. SimpleITK documentation: https://simpleitk.org/
4. pydicom documentation: https://pydicom.github.io/pydicom/stable/
5. 3D Slicer documentation: https://slicer.readthedocs.io/
6. MONAI documentation: https://docs.monai.io/
7. nnU-Net repository: https://github.com/MIC-DKFZ/nnUNet

## Phase 4 implementation status (2026-11-07)

Phase 4 adds a local-only FastAPI backend, a same-origin browser client, and a
Tkinter desktop client. Both clients use the same API and backend processing
services. They support synthetic-tested DICOM import and axial viewing, HU
probe, manual ROI editing, experimental baseline review/editing, revision
history, workflow review actions, and a geometry-preserving mask export.

Run the backend from the repository root with the existing environment:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Then open `http://127.0.0.1:8000/` (API documentation:
`http://127.0.0.1:8000/api/docs`). Run the desktop client with:

```powershell
.\.venv\Scripts\python.exe -m clients.desktop.app
```

The desktop client can start the same local backend. `CARDIOFAT_STORAGE_DIR`
can point to a local storage location outside the repository; derived HU
volumes, masks, SQLite metadata and exports are stored there. Bind the
unauthenticated development API to loopback only.

### Verified dataset status

The folder descriptions and annotation-color notes above are historical
dataset-source descriptions, **not verification of the local BMP labels or
their correspondence to DICOM**. Phase 2 inspection found no unique
filename-stem correspondence and could not establish the semantics of
`GroundTruth-CombinedRange`, `GroundTruth-HigherRange`, or
`GroundTruth-FatRange`. Treat all three as `UNKNOWN — NEEDS VERIFICATION`;
they are not eligible as training labels or independent evaluation references
until their source, semantics, geometry, and alignment are verified.

Phase 4 has only been tested using synthetic data. It has not been checked on
real DICOM in this phase, reviewed by a clinician, or clinically validated.
The workflow's `ACCEPT` action means acceptance for workflow use only; expert
verification remains `UNVERIFIED` and clinical status remains
`NOT_VALIDATED`. The prototype does not support DICOM SEG export.
