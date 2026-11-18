# CardioFat AI

## Quick start (Windows)

### Local measurement report drafts

After a completed inference, click **Soạn báo cáo đo lường từ AI**. The viewer
opens an editable copy and generates a local, deterministic report from backend
measurements. Add observations under **Checklist & ghi chú báo cáo**, preview
again, then explicitly acknowledge before saving a new immutable revision.
Use **Báo cáo đã lưu · theo revision** to reopen a saved report read-only.
Reports include physical volume, source/original-AI comparisons when traceable,
HU statistics, geometry and limitations. These are descriptive draft reports,
not cardiac diagnoses or risk scores. No API key, external AI call, dependency
installation or patient-data upload is involved. Checklist entries are
unauthenticated operator observations and do not confer expert verification.
Restart the backend after updating Python code and refresh the browser with Ctrl+F5.

Double-click **`start_cardiofat.bat`** in the project folder, or run:

```powershell
.\start_cardiofat.bat
```

The launcher uses `.venv`, starts the local backend at `http://127.0.0.1:8879`,
and opens the Web viewer after its health check succeeds. Keep the terminal open;
Ctrl+C stops the server. It reuses an existing healthy instance without starting
another server. If another application occupies the port, use
`.\start_cardiofat.bat --port 8880`.

For PyCharm, select `.venv\Scripts\python.exe` as the project interpreter and
run the root **`run_cardiofat.py`** file, rather than `backend/app/main.py`.
See [local setup and troubleshooting](docs/training/LOCAL_APPLICATION_TEST_GUIDE.md).

The Web viewer now opens synchronized **original CT / CT + AI mask** panes.
Slice, W/L, zoom and pan are shared; the original pane is read-only and has no
mask layers. The single-pane mode retains ROI/baseline editing. The 3D preview
adds mask/CT camera fitting, LPS view presets and separate CT opacity. Imported
studies appear as short internal case codes with readable series entries and
import times. Refresh with Ctrl+F5 to load these frontend changes.
See [comparison and 3D verification scope](reports/training_preparation/COMPARISON_VIEWER_UX_20261117.md).

The default import resource budget now permits up to 67,108,864 voxels per
validated series, including the checked 188-slice 512×512 case. Oversized-series
errors report the actual voxel count and budget instead of implying invalid
DICOM. `CARDIOFAT_MAX_VOLUME_VOXELS` can override the positive budget before
backend startup; byte/file-count limits and geometry validation still apply.
See [import-fix evidence](reports/training_preparation/DIASTOLIC1_IMPORT_FIX_20261117.md).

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

### Current annotation and model preparation status

The owner reports physician confirmation of the existing annotations. Technical label decoding and image-to-DICOM mapping remain pending: sampled BMPs contain mixed colors, so the pipeline refuses automatic pure-channel decoding. This updates the historical UNKNOWN findings above without asserting that training is ready.

Offline nnU-Net export tooling is available in `cardiofat.training.preparation` and `scripts/prepare_training_dataset.py`. It requires approved HU/mask pairs, mapping/protocol evidence and explicit patient partitions; writes outside the repository and does not train or upload. See [training and Colab readiness](docs/training/TRAINING_READINESS_AND_COLAB.md). No local dependency installation or pretrained weight acquisition occurred.

Additional checks: `node tests/test_web_rendering.cjs` exercises edited-overlay compositing and edit-target state. Desktop now supports wheel/keyboard slice navigation, middle-button pan, Ctrl-wheel zoom and right-drag display W/L; these additions require visual acceptance testing. Web/Desktop prevent slice changes while mask edits remain unsaved.

### Verified-mapping partial-label Visual Lab pilot

Four cases / 166 slices have a private derived research export with exact intensity-verified integer translations. Mixed-color red-bearing pixels are ignored in training, not forced to EAT/background. Five valid-UID series remain excluded for correspondence problems and 498 invalid-UID instances were not repaired. No medical images were added to Git. See [pilot QA and split report](reports/training_preparation/VISUAL_LAB_PILOT_REPORT.md). The 2/1/1 patient split is a small feasibility pilot, not a clinical benchmark. No model has been trained.

Reproduction tools: `scripts/build_visual_lab_pilot.py` requires `--allow-verified-integer-translation`; `scripts/finalize_visual_lab_research.py` requires `--accept-research-ignore-policy-v1`. Both write a new dataset outside the repository. Use reviewed source data only; flags acknowledge the recorded research policy, not clinical validation.

## Current full-data recovery status (2026-11-07)

This update supersedes the four-case training pilot above. All 878 original DICOM instances now have separate technical copies with internal UIDs and 20 validated HU volumes; originals retain their original metadata, including malformed UIDs. Ten cases / 419 CT slices have partial masks with 391 technically verified annotation planes; 28 entire slices, mixed red-bearing boundaries and uncovered translated bitmap margins are ignore=2. Ten other cases / 459 slices await reliable correspondence. GroundTruth-FatRange and HigherRange were inventoried, not accepted as independent reference labels by this recovery.

The old Dataset501 four-case export is superseded for training because translated footprint margins were not explicitly ignored. No training used that export. Source PatientID grouping is recorded privately, not independently adjudicated patient identity. The owner reports physician acceptance; transformed-overlay and complete anatomical coverage review remain pending. No clinical validation or dense full-volume benchmark eligibility is claimed.

The owner chose to recover more data before choosing a split: no new split, training or upload was performed. See [full normalization report](reports/training_preparation/FULL_DATA_NORMALIZATION_REPORT.md) and its redacted QA JSON. Private HU/mask derivatives and source maps remain outside Git.

## Approved 6/2/2 handoff (2026-11-07)

After additional recovery diagnostics, the owner explicitly approved 6 training / 2 validation / 2 independent test cases. This supersedes the earlier split deferral. A fresh private Dataset502_CardioFatPartialV2 export contains 10 cases / 419 CT slices / 391 matched annotation planes with explicit ignore=2. Ten unresolved cases remain excluded; no unknown voxel became a negative label. All NIfTI voxel/grid read-backs passed. The independent test has only partial references; it is not a dense full-volume EAT benchmark.

An allowlisted Colab development bundle contains only the 8 training/validation cases, dataset.json, fixed fold-0 splits and a checksum manifest. No original DICOM/BMP, holdout images/labels or private source mapping is included. Local creation of this bundle does not authorize cloud transfer. The notebook checks the frozen manifest, files, geometry, GPU and installed ignore-label behavior before planning. Installation, preprocessing and training have separate explicit start controls. No package was installed locally and no training/upload occurred.

Experiment: EXP-NNUNET2D-20261107-001, PLANNED. The local PyTorch build is CPU-only. Colab GPU connection, exact cloud-destination authorization, runtime dependency checks and training budget remain pending. See [Colab preparation report](reports/training_preparation/COLAB_PREPARATION_REPORT.md). Clinical validation remains NOT_VALIDATED.


### Completed Colab pilot and local experimental inference

The authorized 20-epoch T4 pilot completed. Partial-reference validation (2 development cases): Dice 0.82448, IoU 0.70426; independent test NOT_RUN, clinical status NOT_VALIDATED. Artifact checksums and both checkpoints were verified.

The existing Windows environment now includes the pinned optional dependencies in `requirements-nnunet.txt`; PyTorch remains CPU-only. The operator-owned `%LOCALAPPDATA%/CardioFatAI/model_config.json` registers the private checkpoint without putting weights into Git. Alternatively set `CARDIOFAT_MODEL_CONFIG` to an explicit local registration JSON. Missing registration leaves the registry empty; no download occurs.

Run `.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8879`, open `http://127.0.0.1:8879`, select a valid imported series, then the EXPERIMENTAL model and CPU under Run AI. Inference runs in the background. Output requires human review. Native Tkinter AI controls have not been added or verified; the Web viewer is the tested integration surface.

See [training and integration evidence](reports/training_preparation/PILOT20_TRAINING_AND_INTEGRATION_REPORT.md). Earlier preparation sections describe historical checkpoints and are superseded by this completion update.

### Local testing guide (2026-11-08)

After model relocation, fresh backend checks returned health 200 and registered the CPU pilot model. See [local startup and manual test checklist](docs/training/LOCAL_APPLICATION_TEST_GUIDE.md). Backend/CPU technical verification does not establish interactive Web/Desktop QA or clinical accuracy. Updated [VAMIN abstract](docs/VAMIM/CARDIOFAT_AI_ABSTRACT_DRAFT.md): 39-word summary and 255-word abstract; development partial-reference metrics are clearly distinguished from held-out/clinical validation.

### Local CUDA inference (2026-11-08)

For the viewer buttons and import-to-AI steps, see [Web buttons quick guide](docs/training/WEB_BUTTONS_QUICK_GUIDE.md). The series-opening gate now permits runnable EXPERIMENTAL models consistently; Ctrl+F5 loads the corrected frontend.

The local GTX 1650 Ti (4 GB) is now supported with torch 2.14.1+cu130 and torchvision 0.29.1+cu130 from the official CUDA 13.0 wheel index. The previous CPU-only environment description is historical. `requirements-gpu.txt` records the optional runtime. The registry advertises CUDA only when PyTorch detects it; the viewer prefers CUDA when available. Restart the backend and refresh the browser after this change.

See [Vietnamese GPU usage guide](docs/training/GPU_USAGE_GUIDE.md) and [measured verification report](reports/training_preparation/GPU_ENABLEMENT_REPORT_20261108.md). GPU inference remains EXPERIMENTAL. Timing is measured per job, with import/queue/render excluded. No model training or weights change occurred.

### Web workflow refresh (2026-11-08)

The Web workspace follows Import CT → Open series → Run AI → Review/export. ROI/baseline tools are retained under the advanced disclosure. Buttons now share workflow guards for loading/importing, active AI jobs, dirty masks and save operations. See [updated button guide](docs/training/WEB_BUTTONS_QUICK_GUIDE.md) and [verification scope](reports/training_preparation/WEB_UX_REDESIGN_20261108.md). Ctrl+F5 loads the updated HTML/CSS/JavaScript; no dependency installation or model retraining is needed.

## M? 3D v? ti?n ?? AI (2026-11-08)

Kh?i ??ng l?i backend v? nh?n Ctrl+F5 tr?n Chrome. Sau khi AI ho?n t?t, ch?n **Xem m? 3D + CT tham chi?u**: k?o ?? xoay, wheel ?? zoom, b?t/t?t m?t c?t CT v? reset g?c nh?n. ??y l? b? m?t mask d? ?o?n k?m ba m?t c?t CT, ch?a ph?i mask to?n b? tim. Th? t?ch v?n ???c ?o t? mask g?c v? physical geometry. Thanh % ph?n ?nh c?c b??c x? l? v? patch th?c s? ho?n t?t, kh?ng ph?i th?i gian c?n l?i. Xem [ki?n tr?c](docs/architecture/SCENE3D_AND_PROGRESS.md) v? [h??ng d?n n?t](docs/training/WEB_BUTTONS_QUICK_GUIDE.md).
