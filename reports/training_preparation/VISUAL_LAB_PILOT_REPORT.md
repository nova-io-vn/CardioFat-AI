> HISTORICAL / SUPERSEDED FOR TRAINING. Use FULL_DATA_NORMALIZATION_REPORT.md. The v1 translated-footprint coverage limitation was corrected in v2; no model was trained on v1. Its four-case split is not the current approved split.

# Visual Lab derived pilot and research split

## Result and scope

Four cases (166 source slices) passed complete technical mapping. All nine valid-UID series (380 instances) were assessed; five series were excluded for missing correspondence or intensity mismatch. Another 498 malformed-UID instances remain excluded; no UID repairs or invented grouping were applied. Source files were read-only. Do not interpret those exclusions as a finding that the physician's annotations are anatomically wrong.

The initial case-001 preview from the first pass is SUPERSEDED: it verified FatImages-to-DICOM but two slices failed the subsequent independent pure-red annotation-to-FatImages intensity check. Use case-004 as the pilot example. The old derived directory was preserved and must not be used for training.

## Correspondence method and validation

Candidates are selected by source-folder context and filename normalization removing _an, not accepted on filename alone. FatImages rendering is compared to the DICOM HU plane using the source-documented conversion range [-200,-30]. Empirically floor((HU+200)*1.5), zero outside that range, reproduces every nonzero source FatImages intensity after accepted translations. This range is source-export reconstruction evidence, not an adopted clinical segmentation threshold.

Integer translation is proposed by support cross-correlation, but accepted only with a unique correlation maximum, preservation of every nonzero FatImages pixel, exact matching of every translated nonzero intensity to the DICOM-derived rendering, independent exact pure-red annotation intensity agreement with the matching FatImages, and no loss of red-bearing annotation support. Every available physical slice must pass before exporting volume bounds. No interpolation, resizing, rotation, flip or source modification is applied. LPS geometry and physical ordering come from the Phase 1 loader. Per-slice transforms/hashes are in private qa.json, not patient filenames in Git.

This is strong technical correspondence evidence for the accepted images. It does not independently confirm patient identity, anatomical completeness beyond available scan coverage or annotation correctness. Overlay HTML was generated locally; no patient overlay screenshot was sent externally or committed. Automated grid/pixel checks are VERIFIED; human visual review of the real overlays remains NOT_TESTED in this run.

## Label decision based on sources and owner authorization

The official source identifies red as EAT, green as mediastinal fat and blue as the intervening boundary. Research using this database describes boundary pixels with multiple class membership. Owner authorized a source-based technical decision. Policy vl-mixed-ignore-v1 keeps pure red as EAT, red-bearing mixed colors as ignore label 2, and the remainder as background. This is a conservative research encoding policy; it does not declare mixed pixels anatomically non-EAT or settle a clinical boundary.

nnU-Net supports partial losses with a highest-value ignore label, excluded from loss/validation scoring. It still predicts dense masks. Reference data with ignored regions cannot support a complete-reference EAT volume benchmark. Explicitly separate known-region overlap evaluation from full-volume assessment; acquire dense adjudicated references before making accuracy/volume-agreement claims.

Sources checked directly:
- [Visual Lab dataset and export conventions](https://visual.ic.uff.br/en/cardio/ctfat/).
- [Primary research describing multi-class boundary pixels](https://www.researchgate.net/publication/340304975_Automated_Segmentation_of_Cardiac_Fats_Based_on_Extraction_of_Textural_Features_from_Non-Contrast_CT_Images).
- [Official nnU-Net ignore-label behavior](https://github.com/MIC-DKFZ/nnUNet/blob/master/documentation/ignore_label.md).

## Pilot example case-004

41/41 slices matched. The documented BMP-to-DICOM translation is y +62, x -21 pixels on every slice. Stored CT/masks use the original CT size, spacing, origin and direction. Binary-mask MHA and nnU-Net NIfTI read-back preserved voxels and geometry.

Pure-red support: 88.697818 mL. Additional mixed-red support: 36.279066 mL. All red-bearing support: 124.976884 mL. These are source-annotation decoding sensitivity quantities, not a statistical confidence interval or a validated final EAT volume. No single clinical total is selected by forcing ambiguous pixels into foreground/background.

Private artifacts reside outside Git in the user's LocalAppData/CardioFatAI/derived directory. For the accepted revision use visual-lab-pilot-20261107-172654, case vl-case-004/LOCAL_REVIEW.html. HU and masks are MHA; overlays are local only. Derived training export is nnUNet_raw/Dataset501_CardioFatPilot. No cloud transfer occurred.

## Fixed pilot split

Split version vl-pilot-split-v1, seed 20261107. Only complete-mapping cases included. Grouping uses HMAC tokens of locally read source PatientID, with a private local key. Header checks found 20 single-ID folders and no ID shared across folders; this is source-derived grouping, not independent identity verification.

| Case | Partition | Slices |
|---|---|---|
| vl-case-004 | Training | 41 |
| vl-case-006 | Training | 43 |
| vl-case-005 | Validation | 41 |
| vl-case-008 | Held-out internal test | 41 |

No slices of a patient cross partitions. Private split manifest, checksums and provenance are stored beside exported images. Independent-test references are kept outside labelsTr. Copy the fixed development splits_final.json into nnU-Net preprocessed data before training. This four-patient split is for pipeline feasibility only; it is not an adequate external validation cohort, and it is not a final production benchmark split. Do not tune on the one held-out patient or claim generalizability from it.

## Colab handoff

The exported partial-label pilot is ready for a GPU environment/planning smoke test and a first 2D baseline feasibility run. Local CUDA is unavailable. Ask the owner to connect a Colab GPU runtime. Do not upload the private dataset until exact destination and permission for that derived medical data are confirmed. No weights, package installation, training or model-performance metrics occurred here. Larger eligible data and dense volume references are still needed for useful fine-tuning and quantitative validation.

## Executed software verification

Full suite: 125 passed, 0 failed, 0 skipped in 13.99 seconds; three SimpleITK SWIG deprecation warnings. Ruff, compileall, node syntax, two functional JavaScript regression checks and git diff --check passed. New synthetic end-to-end test builds four translated DICOM/BMP cases, checks source hashes and private overlay creation, exports ignore-label NIfTI and checks patient split. Real pilot export and NIfTI read-back executed successfully; nnU-Net preprocessing/training itself has NOT_RUN because the GPU handoff and cloud transfer gate remain pending. Abstract updated to 241 words, summary 47 words; no model metrics invented. No commit or push performed.
