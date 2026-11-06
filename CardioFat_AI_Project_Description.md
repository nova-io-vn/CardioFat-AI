# CardioFat AI
## Project Description & Dataset Documentation

**Document version:** 0.1  
**Date:** 2026-11-06  
**Project status:** Research prototype / MVP planning  
**Primary modality:** Cardiac CT  
**Primary task:** AI-assisted segmentation and quantification of epicardial adipose tissue (EAT)

---

## 1. Project overview

CardioFat AI is a research-oriented software prototype intended to assist with the visualization, segmentation, and quantitative assessment of **epicardial adipose tissue (EAT)** from cardiac CT images.

The initial system will process CT DICOM series, preserve the original image geometry and Hounsfield Unit (HU) information, generate or import segmentation masks, calculate EAT volume, and display the results for review by a qualified clinician or imaging specialist.

The first release is an **AI-assisted research tool**, not an autonomous diagnostic system. EAT volume is a quantitative imaging measure and must not be presented by itself as a diagnosis of coronary artery disease, myocardial infarction, or an individual patient's cardiovascular risk.

### 1.1 Problem being addressed

EAT is adipose tissue located between the myocardium and the visceral layer of the pericardium. Quantifying it requires both:
- identifying adipose voxels using CT intensity information; and
- restricting those voxels to the anatomically defined epicardial/pericardial compartment.

A simple HU threshold is not sufficient on its own: mediastinal fat can have similar attenuation values but lies outside the relevant anatomical boundary. Reliable quantification therefore depends on image geometry, anatomical localization, segmentation quality, and review.

### 1.2 Proposed value

CardioFat AI aims to provide:
- import and inspection of cardiac CT DICOM series;
- conversion to a geometry-preserving 3D image volume;
- EAT segmentation using a reproducible baseline and, later, a trained model;
- separate representation of EAT and adjacent structures where supported by the annotations;
- EAT volume calculation in millilitres (mL);
- overlay visualization and clinician review/correction;
- export of measurements and a traceable research report.

---

## 2. Scope and limitations

### In scope for the MVP
1. Read a selected CT DICOM series.
2. inspect essential DICOM metadata and image geometry;
3. convert stored pixel values to HU correctly;
4. import and inspect the Visual Lab annotation images;
5. establish correspondence between CT slices and annotation slices;
6. create geometry-consistent image and label volumes;
7. implement a baseline EAT candidate segmentation;
8. calculate volume when a valid 3D EAT mask is available;
9. visualize CT, mask overlay, and measurement results.

### Out of scope for the first MVP
- autonomous clinical diagnosis;
- predicting coronary events or patient-level cardiovascular risk;
- claiming clinical validation;
- deploying into a hospital information system without authorization;
- training a large model from scratch on approximately 20 cases;
- assuming all routine chest CT examinations are suitable for accurate cardiac EAT quantification.

### Important limitation
The Visual Lab database is a small research dataset. Its annotations are useful for prototyping and method development, but they do not establish that a model trained on this dataset will generalize to other scanners, protocols, reconstruction kernels, contrast phases, or patient populations.

---

## 3. Dataset source

### 3.1 Primary public dataset

**Dataset:** Cardiac Fat Database  
**Publisher:** Visual Lab, Universidade Federal Fluminense (UFF), Brazil  
**Official page:** https://visual.ic.uff.br/en/cardio/ctfat/

The project uses this dataset as an initial public research resource. The official page describes cardiac CT images and manually prepared reference segmentations. The downloaded folders visible in the user's local dataset include:

- `Dicom-Originals`
- `FatImages`
- `GroundTruth-FatRange`
- `GroundTruth-HigherRange`
- `GroundTruth-CombinedRange`

The dataset page should be treated as the authoritative source for the dataset description, download contents, annotation definitions, citation instructions, and usage terms.

**Full bibliographic reference:**

Rodrigues, É. O., Morais, F. F. C., Morais, N. A. O. S., Conci, L. S., Neto, L. V., & Conci, A. (2015). *A novel approach for the automated segmentation and volume quantification of cardiac fats on computed tomography*. **Computer Methods and Programs in Biomedicine, 123**, 109–128. https://doi.org/10.1016/j.cmpb.2015.09.017

PubMed record: https://pubmed.ncbi.nlm.nih.gov/26474835/

### 3.2 Dataset size and annotation provenance

The official dataset page reports 20 scans and approximately 1,000 images. It states that the images are non-contrast cardiac CT scans and that the reference images were manually segmented by a physicist and a computer scientist. The associated 2015 paper is the required attribution named by the dataset page.

### 3.3 Dataset components and intended use

| Local folder | Description | Intended role in CardioFat AI |
|---|---|---|
| `Dicom-Originals` | Original CT DICOM files | Preferred source for HU values, spacing, orientation, slice positions, and 3D reconstruction |
| `FatImages` | 8-bit images derived from a restricted fat attenuation range | Visual/reference images; not the source for quantitative HU measurements |
| `GroundTruth-FatRange` | Reference segmentation associated with the fat attenuation range (reported as -200 to -30 HU) | Primary annotation candidate for EAT-related segmentation, after verifying label encoding and slice correspondence |
| `GroundTruth-HigherRange` | Reference segmentation associated with a wider attenuation range (reported as -200 to 500 HU) | Supplementary anatomical/segmentation reference; not automatically an EAT-only mask |
| `GroundTruth-CombinedRange` | Combined reference segmentation derived from the two range-specific annotation sets | Useful for studying combined labels and anatomical context; must be decoded before selecting a training target |

**Do not treat these folders as five independent datasets.** They are related representations/annotation products for the same underlying cases. Do not put corresponding images from different folders into separate train and test partitions.

### 3.4 Color labels: verification required

The downloaded BMP previews visibly contain red, green, and blue/cyan overlays. The working interpretation for the project is:

- **Red:** epicardial fat (EAT);
- **Green:** mediastinal fat;
- **Blue:** the gap between epicardial and mediastinal fat, which the dataset authors state can also be interpreted as the pericardium;
- **Absolute black (pixel value 0):** background; the official page says it must not be counted as a fat pixel.

These meanings are explicitly stated on the official dataset page. However, the actual BMP encoding still needs to be inspected: determine whether files are RGB overlays, indexed-color label maps, or display images with the CT baked into them. Do not assume a displayed color maps to one exact RGB triplet until the pixel values/palette have been examined.

A colorized BMP may contain both the grayscale CT and colored annotations. It must not automatically be treated as a binary mask. Build a decoder only after confirming exact color values and checking several slices against the original DICOM.

### 3.5 Data licensing and permitted use

The dataset's exact license and conditions must be read from the official download page and any included `README`, license, or publication. Do not assume that public download automatically permits commercial use, redistribution, or modification. Record the license text/version and required attribution in the project repository before using the data beyond research prototyping.

Official source: https://visual.ic.uff.br/en/cardio/ctfat/

---

## 4. Data processing principles

### 4.1 Preserve original data

- Keep the downloaded DICOM and annotation files unchanged in a read-only `raw/` directory.
- Work on copies or derived files.
- Use pseudonymous case identifiers such as `case_001`; do not use patient names in filenames or logs.
- Do not upload identifiable medical images or DICOM metadata to external services without appropriate authorization.

### 4.2 DICOM handling

For each case:
1. identify the correct DICOM Series UID;
2. exclude localizer/scout images and unrelated series;
3. order slices using physical image position/orientation, not filename order alone;
4. inspect `PixelSpacing`, `ImageOrientationPatient`, `ImagePositionPatient`, `RescaleSlope`, `RescaleIntercept`, and relevant CT acquisition/reconstruction metadata;
5. convert stored pixel values to HU exactly once;
6. check for irregular slice spacing, missing slices, and mixed series;
7. preserve origin, spacing, and direction when exporting NIfTI.

For conventional single-frame CT, the HU conversion is generally:

`HU = stored_pixel_value × RescaleSlope + RescaleIntercept`

The implementation must check the actual DICOM metadata and avoid applying the rescale transformation twice. Enhanced multi-frame CT requires separate handling and may be excluded from the first MVP if not supported.

### 4.3 Annotation alignment

For every annotation case:
- establish a reliable mapping between annotation slice and DICOM slice;
- compare image dimensions and slice counts;
- check whether the annotation image is cropped, resized, windowed, or shifted;
- confirm orientation and slice spacing;
- create an overlay on the original CT for visual quality control;
- reject or flag uncertain mappings rather than forcing a match based only on similar filenames.

If the annotation BMP does not preserve the full original image geometry, the project must document the registration or mapping method used. Do not assign physical 3D volume to a 2D label stack until slice spacing and geometry are established.

### 4.4 EAT volume calculation

Given a valid binary EAT mask and physical voxel spacing:

`EAT volume (mL) = number_of_EAT_voxels × voxel_spacing_x × voxel_spacing_y × voxel_spacing_z / 1000`

Spacing is in millimetres, so the division by 1000 converts mm³ to mL. Use the actual physical distance between slices where necessary; do not blindly substitute `SliceThickness` for inter-slice spacing.

---

## 5. Proposed dataset organization

```text
CardioFat-AI/
├── data/
│   ├── raw/
│   │   ├── dicom/
│   │   │   ├── case_001/
│   │   │   └── ...
│   │   ├── fat_images/
│   │   ├── gt_fat_range/
│   │   ├── gt_higher_range/
│   │   └── gt_combined_range/
│   ├── interim/
│   │   ├── dicom_inspection/
│   │   └── annotation_decoding/
│   ├── processed/
│   │   ├── images/
│   │   ├── eat_masks/
│   │   ├── mediastinal_masks/
│   │   └── boundary_masks/
│   └── metadata/
│       ├── dataset_manifest.csv
│       └── quality_report.csv
├── src/
│   ├── dicom/
│   ├── preprocessing/
│   ├── annotations/
│   ├── segmentation/
│   ├── quantification/
│   └── visualization/
├── models/
├── experiments/
├── outputs/
├── docs/
│   ├── annotation_protocol.md
│   └── experiment_log.md
├── requirements.txt
└── README.md
```

### Suggested manifest fields

`case_id, dicom_series_uid_hash, dicom_file_count, rows, columns, slice_count, pixel_spacing_x, pixel_spacing_y, slice_spacing, orientation, rescale_slope, rescale_intercept, annotation_folder, annotation_slice_count, annotation_encoding, alignment_status, quality_flags, split`

Do not store direct patient identifiers in the manifest.

---

## 6. Model development plan

### Phase A — Reproducible baseline
- Convert DICOM to a geometry-preserving 3D volume.
- Apply a documented HU range as an initial fat candidate filter.
- Restrict candidates to an anatomically defined pericardial/EAT region.
- Use connected-component and morphological operations only where justified.
- Allow expert review and correction.
- Compare the resulting mask with the available reference annotations.

A HU threshold alone cannot distinguish EAT from mediastinal fat. Anatomical localization is essential.

### Phase B — Deep-learning experiments
Once annotation decoding and alignment have been verified:
- establish a patient-level data split or patient-level cross-validation;
- start with a suitable 2D/2.5D U-Net baseline if the dataset is too small for stable 3D training;
- evaluate 3D U-Net or nnU-Net only after geometry and labels are reliable;
- use augmentation carefully and document all transformations;
- keep slices from one patient within the same fold;
- never use slices from the same patient in both training and test partitions.

The 20-case dataset is small. Results should be described as exploratory and should not be presented as evidence of clinical generalization.

### Phase C — Evaluation

Recommended measures, where reference masks are valid:
- Dice Similarity Coefficient (DSC);
- Intersection over Union (IoU);
- sensitivity and precision;
- EAT volume difference (mL);
- absolute and relative volume error;
- Bland–Altman analysis and/or intraclass correlation when the study design and reference measurements support them;
- processing time and failure-case analysis.

Report the number of patients, not just the number of slices. Include confidence intervals where feasible and describe annotation uncertainty.

---

## 7. Four-day MVP work plan

| Day | Work | Deliverable |
|---|---|---|
| 1 | Inventory files, inspect DICOM series, count slices, inspect metadata, identify annotation encoding | Dataset manifest and data-quality report |
| 2 | Convert one verified case to 3D NIfTI; decode and align its annotations | One geometry-consistent CT + label volume |
| 3 | Implement baseline EAT candidate segmentation, overlay viewer, and volume calculation | End-to-end single-case prototype |
| 4 | Test on additional cases, document failures, prepare a reproducible demo | MVP v0.1 and preliminary experiment log |

The four-day target is a functioning research demo, not a clinically validated model. If annotation mapping is unresolved, prioritize data integrity over training.

---

## 8. Risks and controls

| Risk | Control |
|---|---|
| BMP previews are mistaken for raw CT or binary masks | Inspect pixel encoding and compare with original DICOM |
| Incorrect CT-to-mask slice mapping | Verify dimensions, orientation, positions, and overlays |
| HU transformation applied twice or omitted | Unit tests against DICOM rescale metadata |
| EAT confused with mediastinal fat | Use anatomical boundary and separate labels |
| Train/test leakage between slices from one patient | Split at patient level |
| Small dataset leads to overfitting | Cross-validation, augmentation, external validation later |
| CT protocols differ | Record acquisition metadata and test robustness |
| Patient privacy exposure | Pseudonymize cases, restrict access, follow institutional approval |
| Unclear dataset rights | Verify license and attribution before redistribution/commercial use |

---

## 9. Current status and immediate next actions

### Known from the local folder screenshots
- The user has downloaded the five dataset components listed in Section 3.3.
- Example case folder visible in screenshots: `VMar`.
- Ground Truth files are shown as BMP images.
- Original CT files are shown as `.dcm`.

### Not yet verified
- Exact number of DICOM files and BMP files per case.
- Whether all five folders contain the same cases and slice ranges.
- Exact pixel values / color encoding in the BMP annotations.
- Whether the annotations preserve full image dimensions and geometry.
- Exact mapping between BMP slices and DICOM slices.
- Exact license and complete bibliographic citation details.

### Immediate next actions
1. Inventory file counts and extensions for `VMar`.
2. Read metadata from a representative DICOM series.
3. inspect dimensions and pixel encoding of one BMP from each Ground Truth folder.
4. determine exact RGB/palette label values.
5. create a CT-to-annotation slice mapping report.
6. generate a single-case overlay and have the annotation interpretation reviewed.
7. only then convert the case into a training-ready 3D image/mask pair.

---

## 10. References and resources

1. **Visual Lab, Universidade Federal Fluminense (UFF).** *Cardiac Fat Database – Computed Tomography.* Official dataset page: https://visual.ic.uff.br/en/cardio/ctfat/  
   Source for the dataset contents, 20-scan / approximately 1,000-image description, annotation colors, HU conversion range, background convention, and required publication reference.

2. **Rodrigues, É. O., Morais, F. F. C., Morais, N. A. O. S., Conci, L. S., Neto, L. V., & Conci, A. (2015).** *A novel approach for the automated segmentation and volume quantification of cardiac fats on computed tomography*. **Computer Methods and Programs in Biomedicine, 123**, 109–128. https://doi.org/10.1016/j.cmpb.2015.09.017  
   PubMed: https://pubmed.ncbi.nlm.nih.gov/26474835/

3. **SimpleITK documentation.** https://simpleitk.org/  
   Suggested library for reading DICOM series and preserving image geometry.

4. **pydicom documentation.** https://pydicom.github.io/pydicom/stable/  
   Suggested library for inspecting DICOM metadata and pixel data.

5. **3D Slicer documentation.** https://slicer.readthedocs.io/  
   Suggested tool for visual inspection and expert annotation review.

6. **MONAI documentation.** https://docs.monai.io/  
   Suggested framework for medical-imaging deep-learning experiments.

7. **nnU-Net repository.** https://github.com/MIC-DKFZ/nnUNet  
   Candidate framework for later segmentation experiments, after data normalization and annotation verification.

---

## 11. Research integrity statement

All reported performance values must come from experiments actually run on documented data splits. Do not fabricate Dice scores, volume errors, clinician approval, or clinical outcomes. Clearly distinguish:
- public reference annotations;
- algorithm-generated predictions;
- expert-corrected masks;
- exploratory technical results; and
- clinically validated findings.

**CardioFat AI v0.1 is a research prototype for AI-assisted EAT segmentation and quantification. It is not intended to replace clinical judgment or serve as a standalone diagnostic device.**
