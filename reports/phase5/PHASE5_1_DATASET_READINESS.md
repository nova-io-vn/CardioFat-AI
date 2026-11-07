# Phase 5.1 — Dataset Readiness Assessment

**Status:** Assessment only. No model training, installation, download, or source-data modification was performed.  
**Evidence basis:** Phase 2 reports under `reports/phase2/`, the current dataset category directory names, and existing DICOM/dataset/ROI/segmentation code. This phase did not re-read DICOM pixel data or BMP files. Counts and pixel characteristics below are reported Phase 2 findings, not a new inventory.

## Executive conclusion

The current local dataset is **not ready for supervised EAT model training or a defensible validation/independent test**. The image-to-label mapping, label semantics, annotation protocol, patient-level linkage, and physical alignment are not established. The three GroundTruth-named folders must remain excluded from model targets and evaluation until those facts are verified. No CardioFat performance metrics were calculated.

## Inventory and eligibility

Eligibility is evaluated for supervised EAT segmentation. `CONDITIONALLY_ELIGIBLE` for unsupervised representation learning is noted separately and does not mean eligible for EAT labels.

| Category | Reported count and observed representation | Geometry / correspondence | Label semantics | Training | Validation | Independent test |
|---|---|---|---|---|---|---|
| `Dicom-Originals` | 878 readable, pixel-decodable DICOM CT files; 380 instances in 9 syntactically valid Study/Series UID groups; remaining 498 have malformed required UIDs | Valid groups passed Phase 1 geometry checks. No EAT reference masks or established BMP mapping. Direct identifiers were reported present; values are not reproduced here. | No EAT labels | **NOT_ELIGIBLE** for supervised EAT. **CONDITIONALLY_ELIGIBLE** for a separately approved self-supervised task after identity-safe patient grouping and series QC. | **NOT_ELIGIBLE** | **NOT_ELIGIBLE** |
| `FatImages` | 926 BMP; 512×512; 8-bit `L` grayscale; values 0–255 | No reliable physical geometry; no unique exact filename-stem match to DICOM | Whether these are CT displays, derived images, or another representation is not sufficiently established; BMP intensity is not verified HU | **NOT_ELIGIBLE** | **NOT_ELIGIBLE** | **NOT_ELIGIBLE** |
| `GroundTruth-CombinedRange` | 849 BMP; 512×512; RGB 24-bit; report found 38 grayscale-RGB and 811 color RGB appearances | No physical geometry; no reliable DICOM/BMP mapping | **UNKNOWN**; RGB appearance does not define class semantics | **NOT_ELIGIBLE** | **NOT_ELIGIBLE** | **NOT_ELIGIBLE** |
| `GroundTruth-HigherRange` | 849 BMP; 512×512; RGB 24-bit; report found 38 grayscale-RGB and 811 color RGB appearances | No physical geometry; no reliable DICOM/BMP mapping | **UNKNOWN** | **NOT_ELIGIBLE** | **NOT_ELIGIBLE** | **NOT_ELIGIBLE** |
| `GroundTruth-FatRange` | 844 BMP; 512×512; RGB 24-bit; report found 38 grayscale-RGB and 806 color RGB appearances | No physical geometry; no reliable DICOM/BMP mapping | **UNKNOWN** | **NOT_ELIGIBLE** | **NOT_ELIGIBLE** | **NOT_ELIGIBLE** |

The three GroundTruth-named categories are **UNKNOWN as to semantic meaning** and **NOT_ELIGIBLE for use as labels** on current evidence. These are compatible statements: uncertainty about what pixels mean prevents their use as targets. Likewise, the reported absence of unique exact stems does not prove that correspondence is impossible; it means a reliable mapping is not established.

The Phase 2 inspection reported all 3,468 BMP files readable and 39 duplicate-content copies/groups across BMP categories. These duplicates require provenance-aware handling before any split; they must not silently be counted as independent examples. No DICOM hashes were computed/reported. Similar dimensions, matching counts, folder names, or visual resemblance do not establish image-mask alignment or physical geometry.

The Phase 2 report describes 9 valid Study/Series UID groups, **not nine verified patients**. The patient count and repeat-study relationships remain unknown. Patient-level splits cannot yet be constructed safely.

## Verified image and DICOM characteristics

Phase 2 reported the 878 DICOM files as readable and pixel-decodable. Of those, only 380 had valid required UIDs and formed nine groups; the other 498 are not safely groupable by those UIDs. Valid groups were reported as 512×512 with one distinct orientation and passed the Phase 1 geometry validation. Reported in-plane spacing was approximately 0.26–0.39 mm and slice spacing approximately 3 mm (369 instances at 3.0 mm, with a few values near 3.0 mm). Rescale slope/intercept were reported as 1/−1024 across inspected instances. These are inventory findings, not a claim that all 878 form complete cardiac series or are clinically suitable.

The Phase 2 report found direct patient identifiers populated in DICOM metadata. This report does not expose values. Restrict access and use only under the applicable authorization and governance conditions.

## Readiness blockers and required evidence

1. Confirm dataset source, use authorization, license/terms, and whether the local BMP folders are indeed a specific published dataset release.
2. Establish safe mapping from each image/label to source DICOM series and physical slice. Preserve a local, access-controlled identity linkage where needed; do not put identifiers in manifests or logs.
3. Obtain an expert-approved EAT protocol: visceral pericardial boundary, superior/inferior extent, slice inclusion, contrast/scan protocol handling, label encoding, and uncertainty/adjudication rules. Any HU interval must have a supported source and explicit approval; none is adopted here.
4. Verify whether each label is manual, semi-automatic, or threshold-derived; who produced/reviewed it; and whether each category denotes the same anatomy or different display/threshold outputs.
5. Obtain expert review and resolve disagreement. Distinguish workflow acceptance from a research reference standard.
6. Validate that usable cases are complete, have consistent geometry, and can be grouped by patient before freezing patient-level splits.

## Category decisions

- **Can be used now for model training:** no category is eligible for supervised EAT training.
- **Can be used now for validation or independent testing:** no category.
- **Can be used for technical pipeline/UI checks:** synthetic data is preferred. BMP display handling may be tested only as non-clinical format QA under approved access and without claiming DICOM alignment.
- **Potential future unlabeled data:** DICOM may be conditionally considered for a separately scoped self-supervised/pretraining experiment after authorization, patient grouping, and secure handling; it cannot resolve EAT label validity by itself.

## Evidence limitations

This assessment relies on Phase 2 reports and current category names. It did not conduct a new raw-file scan. The external Visual Lab site description, if applicable, is not enough to identify local folders, establish local file correspondence, or prove the annotation protocol for these files. Source-specific verification is required. No clinical validation is claimed.
