# LITERATURE REVIEW — CardioFat AI

**Document path:** `docs/research/LITERATURE_REVIEW.md`  
**Project:** CardioFat AI  
**Document type:** Literature Review  
**Status:** Research synthesis — Further full-text review required  
**Version:** 1.0  
**Review date:** 2026-11-07

---

## 1. Purpose

This document reviews existing research on automated Epicardial Adipose Tissue (EAT) segmentation and quantification from Computed Tomography (CT).

The review focuses on:

1. Anatomical and imaging foundations of EAT.
2. Conventional CT-based EAT quantification.
3. Deep learning approaches for EAT segmentation.
4. Pericardium segmentation and anatomical ROI extraction.
5. Volume quantification and evaluation metrics.
6. Existing research systems and their limitations.
7. Technical implications for CardioFat AI.
8. Research gaps and proposed development direction.

This document is a focused technical literature review, not a systematic review. The cited publications provide an initial evidence base. Their full methods, supplementary materials, datasets, and implementation details must be reviewed before making definitive comparisons.

---

## 2. Research Background

### 2.1 What is Epicardial Adipose Tissue?

Epicardial Adipose Tissue is a fat depot located within the visceral pericardial boundary and in direct anatomical association with the myocardium.

EAT is studied in cardiovascular imaging because its volume and characteristics have been associated with cardiovascular disease and other cardiometabolic conditions.

CT provides information about:

- Anatomical location.
- Tissue attenuation.
- Spatial distribution.
- Three-dimensional volume.

However, measuring EAT is not simply a matter of detecting every voxel with fat-like HU values. The anatomical boundary separating EAT from adjacent fat compartments is essential.

### 2.2 EAT versus other fat compartments

| Structure | Anatomical location | Role in CardioFat AI |
|---|---|---|
| Epicardial adipose tissue | Within the visceral pericardial boundary | Target |
| Paracardial adipose tissue | Outside the visceral pericardial boundary | Exclude |
| Mediastinal adipose tissue | Outside the EAT compartment | Exclude |
| Myocardium | Heart muscle | Exclude |
| Blood pool | Cardiac chambers | Exclude |

**Research implication:** A segmentation model must identify the correct anatomical compartment, not merely classify adipose tissue based on intensity.

### 2.3 Why automate EAT quantification?

Manual EAT quantification can require anatomical delineation across multiple CT slices. This creates opportunities for:

- Time-consuming annotation.
- Inter-observer variation.
- Inconsistent boundary interpretation.
- Repetitive manual measurements.
- Difficulties scaling analysis to larger datasets.

Research has therefore explored automated anatomical segmentation, intensity thresholding, and deep learning to support reproducible EAT quantification.

These motivations are documented in the EAT and pericardial fat literature. They should not be interpreted as proof that a particular hospital or clinical department currently has these problems.

---

## 3. CT Imaging and EAT Quantification

### 3.1 Hounsfield Units

CT image intensity is commonly represented in Hounsfield Units (HU).

A typical conversion from stored pixel values is:

\[
HU = PixelValue \times RescaleSlope + RescaleIntercept
\]

The exact conversion must follow the DICOM metadata and the behavior of the image-reading library.

Fat is commonly identified using a negative HU range. Several EAT studies have used a range around:

\[
-190 \leq HU \leq -30
\]

This range appears in published EAT quantification pipelines, including DeepFat and related work.

However, it must not be treated as a universal clinical definition.

The appropriate range depends on:

- CT acquisition protocol.
- Contrast enhancement.
- Scanner and reconstruction characteristics.
- Image noise.
- Dataset annotation protocol.
- The intended fat compartment and anatomical ROI.

### 3.2 Why HU thresholding is insufficient

HU thresholding can identify candidate adipose tissue but cannot reliably distinguish EAT from adjacent paracardial fat.

A practical segmentation pipeline therefore needs an anatomical constraint.

A common strategy is:

1. Identify the heart or pericardial boundary.
2. Create an anatomical ROI.
3. Apply a fat HU threshold within that ROI.
4. Remove or review unwanted regions.
5. Calculate the physical volume.

This approach separates the anatomical segmentation problem from the intensity-based tissue classification problem.

### 3.3 Physical volume calculation

For a regular voxel grid:

\[
V_{voxel} = S_x \times S_y \times S_z
\]

\[
V_{EAT} = N_{EAT} \times V_{voxel}
\]

\[
V_{EAT,mL} = \frac{V_{EAT,mm^3}}{1000}
\]

Where:

- \(N_{EAT}\) is the number of voxels classified as EAT.
- \(S_x\), \(S_y\), and \(S_z\) are physical voxel spacings in millimeters.

This calculation requires correct physical geometry. Image dimensions alone are insufficient.

For irregular slice spacing, the calculation must account for the actual physical distance between slices or use a validated regularized volume.

---

## 4. Existing Research Approaches

### 4.1 Conventional threshold-based methods

Traditional EAT quantification typically combines:

- Manual or semi-automatic anatomical delineation.
- CT intensity thresholding.
- Slice-wise or volumetric region selection.
- Voxel counting and volume calculation.

**Strengths:**

- Relatively easy to understand.
- Does not necessarily require model training.
- Can be implemented as a baseline.
- Offers transparent intensity-based decisions.
- Can support manual correction.

**Limitations:**

- Anatomical boundary identification may require expert input.
- Thresholding alone can include adjacent fat.
- Results depend on acquisition and reconstruction conditions.
- Manual delineation can be labor-intensive.
- Reproducibility depends on the annotation protocol.

**Implication for CardioFat AI:** A threshold-based method is suitable as a transparent baseline, but not as a complete solution unless anatomical ROI definition and validation are addressed.

### 4.2 Two-stage anatomical segmentation and thresholding

A widely used research direction separates the task into two stages:

**Stage 1 — Anatomical segmentation**

Identify the pericardium or the region enclosed by the pericardial sac.

**Stage 2 — Fat extraction**

Apply an intensity threshold inside the anatomical ROI to identify candidate EAT voxels.

Advantages include:

- The deep learning model focuses on anatomical boundaries.
- Fat extraction can remain interpretable.
- The final volume calculation is straightforward.
- The pipeline separates anatomy from intensity classification.

This approach is particularly relevant to CardioFat AI because the project needs to distinguish EAT from surrounding fat.

### 4.3 Direct deep learning segmentation

Another approach trains a neural network to predict EAT directly from CT images.

Potential architectures include:

- 2D U-Net.
- 2.5D U-Net.
- 3D U-Net.
- 3D U-Net++.
- Residual U-Net.
- DeepLab-based segmentation models.

**Strengths:**

- Can learn complex image patterns.
- Can incorporate contextual information.
- May reduce the need for manual anatomical ROI construction during inference.

**Limitations:**

- Requires reliable reference annotations.
- May require substantial training data.
- Can be sensitive to scanner and protocol differences.
- May produce anatomically implausible masks.
- Can be difficult to interpret.
- Performance can be misleading when data splitting or Ground Truth quality is inadequate.

The best architecture depends on dataset size, annotation quality, imaging protocol, and hardware.

---

## 5. Important Published Studies

### 5.1 Deep Learning for Quantification of Epicardial and Thoracic Adipose Tissue From Non-Contrast CT

**Publication:** 2018  
**Source:** PubMed  
**Link:** https://pubmed.ncbi.nlm.nih.gov/29994362/

This study proposed an automated deep learning framework for quantifying EAT and thoracic adipose tissue from non-contrast coronary calcium CT.

The framework used:

- A first convolutional neural network to identify heart limits and segment relevant tissues.
- A second network combined with a statistical shape model for pericardium detection.
- Anatomical segmentation to derive EAT and thoracic adipose tissue.

The study evaluated data from 250 asymptomatic individuals.

Reported median Dice scores were:

| Structure | Median Dice |
|---|---:|
| EAT | 0.823 |
| Thoracic adipose tissue | 0.905 |

The reported correlation between automated and manual EAT volume was 0.924.

**Relevance to CardioFat AI:**

- Demonstrates the value of combining anatomical localization and deep learning.
- Supports pericardium detection as an important component of EAT quantification.
- Shows that EAT and other fat compartments should be treated as distinct targets.

**Limitations for direct reuse:**

- The paper's implementation and data availability must be investigated.
- The reported performance does not establish expected performance on CardioFat AI's dataset.
- The acquisition protocol must be compared with the project's CT data.

### 5.2 Fully Automated CT Quantification of Epicardial Adipose Tissue by Deep Learning: A Multicenter Study

**Publication:** 2020  
**Source:** PubMed  
**Link:** https://pubmed.ncbi.nlm.nih.gov/32090206/

This multicenter study investigated deep learning for automated EAT quantification using cardiac CT data from multiple cohorts, scanners, and protocols.

The study included 850 scans and compared automated results with expert readers.

Reported findings included:

- Mean automated processing time of approximately 1.57 seconds.
- Approximately 15 minutes for expert measurements.
- Correlation with expert quantification of \(R = 0.974\).
- Mean bias of approximately 0.53 cm³.

**Relevance to CardioFat AI:**

- Demonstrates the feasibility of automated EAT quantification across multiple datasets.
- Highlights the importance of multicenter evaluation.
- Provides evidence that runtime and agreement with expert measurements are relevant evaluation dimensions.

**Important limitation:**

The reported processing time belongs to that specific research system and hardware environment. It must not be used as a performance target or assumed runtime for CardioFat AI.

### 5.3 Automatic Deep Learning Segmentation and Quantification of Epicardial Adipose Tissue in Non-Contrast Cardiac CT Scans

**Publication:** 2021  
**Conference:** IEEE EMBC  
**DOI:** https://doi.org/10.1109/EMBC46164.2021.9630953  
**Source:** https://pubmed.ncbi.nlm.nih.gov/34892093/

This study proposed an automated semantic segmentation approach using DeepLab-v3+.

The workflow included:

1. Pericardial sac segmentation.
2. A three-slice input strategy.
3. Image enhancement using an HU attention window.
4. Fat extraction using a threshold between approximately -190 and -30 HU.
5. Median filtering to reduce noise.

The study reported:

- 70 CT scans.
- 50 training scans.
- 20 testing scans.
- Average Dice of approximately 89.31%.
- Correlation of approximately 97.15%.

**Relevance to CardioFat AI:**

- Shows the potential of 2.5D or multi-slice contextual input.
- Supports anatomical ROI segmentation before HU-based EAT extraction.
- Provides a reference for a possible lightweight baseline.

**Limitations:**

- Its data and annotation protocol may differ from the current project.
- Its reported performance cannot be transferred directly.
- Model weights and implementation availability must be checked separately.

### 5.4 Deep Learning Segmentation and Quantification Method for Assessing Epicardial Adipose Tissue in CT Calcium Score Scans — DeepFat

**Publication:** 2022  
**Journal:** Scientific Reports  
**DOI:** https://doi.org/10.1038/s41598-022-06351-z  
**Full text:** https://www.nature.com/articles/s41598-022-06351-z

DeepFat is a relevant research approach for automated EAT quantification on non-contrast low-dose CT calcium score images.

Its pipeline includes:

- A HU attention window.
- A look-ahead sequence of slices.
- A bisection strategy for presenting the heart in a consistent sequence.
- Segmentation of the region enclosed by the pericardial sac.
- Fat extraction using a threshold within the anatomical region.

Reported results included:

| Metric | Reported result |
|---|---:|
| Volume Dice | 88.52% ± 3.3 |
| Slice Dice | 87.70% ± 7.5 |
| EAT volume error | 0.5% ± 8.1 |
| Volume correlation | 98.52% |

**Relevance to CardioFat AI:**

- Demonstrates that slice ordering and anatomical context can influence segmentation.
- Provides an example of a hybrid deep learning and HU-thresholding pipeline.
- Suggests that the project should evaluate 2D, 2.5D, and 3D approaches rather than assuming a single architecture is best.

**Limitations:**

- The method was developed for a specific CT acquisition context.
- The reported performance depends on its own dataset and reference annotations.
- The full implementation and availability of pretrained weights must be independently verified.

### 5.5 Epicardial and Pericardial Fat Analysis on CT Images and Artificial Intelligence: A Literature Review

**Publication:** 2022  
**Journal:** Quantitative Imaging in Medicine and Surgery  
**DOI:** https://doi.org/10.21037/qims-21-945  
**Full text:** https://pmc.ncbi.nlm.nih.gov/articles/PMC8899943/

This review summarizes AI approaches for analyzing epicardial and pericardial fat on CT images.

It provides useful background on:

- EAT and pericardial fat anatomy.
- Manual quantification methods.
- Automated segmentation.
- Image-based body composition analysis.
- AI approaches and their potential applications.

**Relevance to CardioFat AI:**

This is a useful foundational reference for understanding why anatomical definitions and consistent measurement protocols matter.

It should be read before finalizing the project's target structure and evaluation protocol.

### 5.6 Quantification of Epicardial Adipose Tissue Volume and Attenuation for Cardiac CT Scans Using Deep Learning in a Single Multi-Task Framework

**Publication:** 2022  
**Journal:** Reviews in Cardiovascular Medicine  
**DOI:** https://doi.org/10.31083/j.rcm2312412  
**Source:** https://pubmed.ncbi.nlm.nih.gov/39076659/

This study proposed a multi-task framework for EAT quantification.

The approach used:

- Image classification to select relevant CT slices.
- Segmentation to identify EAT.
- Quantification of EAT volume.
- Quantification of EAT attenuation.

The study used two datasets of 150 patients each, with a reported segmentation mean Dice of approximately 0.844.

The reported correlation between predicted and reference EAT volume was approximately 0.971.

**Relevance to CardioFat AI:**

- Shows that EAT analysis can include both volume and attenuation.
- Suggests a possible future extension beyond volume-only quantification.
- Highlights the importance of identifying relevant slices before segmentation.

**MVP decision:** CardioFat AI should prioritize reliable EAT segmentation and volume calculation first. Attenuation analysis can be considered after the core pipeline is validated.

### 5.7 Deep Learning-Based Quantification of Epicardial Adipose Tissue Volume From Non-Contrast CT Images: A Multi-Centre Study

**Publication:** 2025  
**Journal:** European Heart Journal — Digital Health  
**DOI:** https://doi.org/10.1093/ehjdh/ztaf116  
**Full text:** https://pmc.ncbi.nlm.nih.gov/articles/PMC12629654/

This study is particularly relevant to CardioFat AI because it uses a two-stage pipeline:

1. 3D U-Net++ segmentation of the pericardium.
2. Intensity thresholding within the segmented region to derive EAT volume.

The study included:

- 1,243 non-contrast CT scans from three centers for training and internal validation.
- An external testing cohort of 160 patients.
- 90 non-Asian individuals in the external cohort.

Reported findings included:

| Metric | Reported result |
|---|---:|
| Approximate processing time | 30 seconds per scan |
| External-test volume correlation | 0.975 |
| Mean Bland–Altman bias | -5.2 cm³ |
| 95% limits of agreement | -25.1 to 14.7 cm³ |

**Relevance to CardioFat AI:**

This is a strong architectural reference for a hybrid approach combining:

- 3D anatomical segmentation.
- HU-based fat extraction.
- Physical volume quantification.
- External evaluation.

It also demonstrates that high correlation does not eliminate volume differences. Agreement analysis is necessary alongside correlation.

**Limitations:**

- The study used a much larger dataset than the current project.
- It focused on non-contrast CT.
- Its model weights and training data availability must be checked before considering reuse.
- Its reported results are not a benchmark for CardioFat AI.

### 5.8 Accuracy of Deep Learning in Quantifying Epicardial Adipose Tissue: A Systematic Review and Meta-Analysis

**Publication:** 2026  
**Source:** PubMed  
**Link:** https://pubmed.ncbi.nlm.nih.gov/42925460/

This systematic review and meta-analysis evaluated deep learning approaches for EAT segmentation and quantification.

The review reported:

- 30 eligible studies.
- Pooled Dice of 0.888 for non-contrast CT.
- Pooled Dice of 0.910 for contrast-enhanced CT.
- Pooled correlation of 0.973 for non-contrast CT.
- A need for stronger multicenter external validation.

**Relevance to CardioFat AI:**

- Provides a broader view of the reported performance of deep learning methods.
- Supports evaluating both non-contrast and contrast-enhanced CT as separate conditions.
- Reinforces the importance of external validation.

**Important interpretation:** Pooled results from different studies do not represent a guaranteed performance level for a new model. Differences in anatomy definitions, annotation protocols, CT protocols, and evaluation methods can affect comparability.

---

## 6. Comparison of Research Approaches

| Approach | Main idea | Strengths | Limitations | Relevance |
|---|---|---|---|---|
| Manual delineation + HU threshold | Expert defines anatomical ROI; threshold identifies fat | Transparent and controllable | Manual effort and reviewer variation | Baseline |
| 2D deep learning | Segment each CT slice independently | Lower memory requirement | Limited 3D context | Candidate |
| 2.5D deep learning | Use neighboring slices as input channels | Adds context without full 3D model | Context is limited to selected slices | Candidate |
| 3D U-Net | Process volumetric CT | Learns spatial context | Higher memory and data requirements | Candidate |
| 3D U-Net++ + HU threshold | Segment pericardium, then extract fat | Separates anatomy and fat classification | Requires reliable pericardium labels | Strong research direction |
| Direct 3D EAT segmentation | Predict EAT mask directly | End-to-end segmentation | Depends heavily on Ground Truth quality | Future comparison |

No architecture should be selected solely because it achieved the highest Dice score in a different dataset.

---

## 7. Evaluation Methods Used in Research

### 7.1 Dice Similarity Coefficient

Dice measures overlap between the predicted mask and reference mask.

\[
Dice = \frac{2|P \cap G|}{|P| + |G|}
\]

Where:

- \(P\): Predicted mask.
- \(G\): Ground Truth mask.

Dice ranges from 0 to 1.

A higher Dice indicates greater overlap.

### 7.2 Intersection over Union

\[
IoU = \frac{|P \cap G|}{|P \cup G|}
\]

IoU measures the proportion of overlap relative to the union of both masks.

### 7.3 Precision

\[
Precision = \frac{TP}{TP+FP}
\]

Precision measures the proportion of predicted positive voxels that are correct.

Low precision can indicate over-segmentation.

### 7.4 Recall

\[
Recall = \frac{TP}{TP+FN}
\]

Recall measures the proportion of reference positive voxels successfully identified.

Low recall can indicate missing EAT regions.

### 7.5 Hausdorff Distance 95

HD95 measures the 95th percentile of surface distances between prediction and reference masks.

It provides information about boundary differences that Dice alone may not reveal.

### 7.6 Volume error

\[
AbsoluteError = |V_{prediction} - V_{reference}|
\]

\[
RelativeError =
\frac{|V_{prediction} - V_{reference}|}{V_{reference}}
\]

Volume error is particularly important because the primary CardioFat AI output is EAT volume.

### 7.7 Bland–Altman analysis

Correlation alone is not sufficient to evaluate agreement between predicted and reference volumes.

Bland–Altman analysis examines:

- Mean difference (bias).
- Limits of agreement.
- Distribution of differences across the measurement range.

A model may have a high correlation while still producing clinically meaningful systematic or individual volume differences.

### 7.8 Recommended evaluation set

CardioFat AI should report at least:

| Evaluation dimension | Recommended metric |
|---|---|
| Mask overlap | Dice |
| Mask overlap | IoU |
| Over-segmentation | Precision |
| Under-segmentation | Recall |
| Boundary quality | HD95 |
| Volume accuracy | MAE in mL |
| Relative volume difference | Relative error |
| Agreement | Bland–Altman bias and limits |
| Efficiency | Inference time |
| Application performance | End-to-end processing time |

The benchmark protocol must define aggregation at patient level, empty-mask handling, and the treatment of failed cases.

---

## 8. Research Gaps and Challenges

### 8.1 Ground Truth consistency

Different datasets and research teams may use different:

- EAT anatomical definitions.
- Pericardial boundaries.
- HU ranges.
- Superior and inferior limits.
- Annotation procedures.

This creates a risk that models trained on different sources learn different target definitions.

**CardioFat AI implication:** Verify the actual semantics of the available Ground Truth folders before using them.

### 8.2 Limited training data

A small number of patients can make deep learning training unstable.

Potential problems include:

- Overfitting.
- Poor generalization.
- Sensitivity to acquisition protocols.
- High variance in test performance.

**CardioFat AI implication:** Begin with a transparent baseline and pretrained or externally developed models where their data compatibility and licensing permit. Do not train a large 3D model from scratch without sufficient verified data.

### 8.3 Anatomical boundary complexity

EAT and paracardial fat may have similar HU characteristics.

The model must therefore handle the anatomical boundary, not just intensity classification.

**CardioFat AI implication:** Evaluate pericardium segmentation as a distinct task.

### 8.4 CT protocol variation

Differences between non-contrast and contrast-enhanced CT may affect intensity-based extraction.

Other sources of variation include:

- Slice thickness.
- Reconstruction kernel.
- Scanner manufacturer.
- Image noise.
- Contrast timing.

**CardioFat AI implication:** Document imaging protocols and evaluate different CT conditions separately.

### 8.5 Spatial geometry

Incorrect spacing, slice ordering, or orientation can produce inaccurate volume measurements even when the segmentation mask appears visually correct.

**CardioFat AI implication:** Treat DICOM geometry validation as a prerequisite for volume quantification.

### 8.6 External validation

A model can perform well on the same dataset distribution used during training but fail on data from another center or scanner.

**CardioFat AI implication:** Clearly distinguish internal testing from external validation. A small internal dataset cannot establish broad clinical generalizability.

---

## 9. Implications for CardioFat AI

Based on the reviewed research, the following design decisions are recommended.

### 9.1 Separate anatomical segmentation from fat extraction

Use a modular pipeline:

```text
DICOM CT
   |
   v
DICOM validation
   |
   v
HU conversion and geometry reconstruction
   |
   v
Heart / pericardium localization
   |
   v
Anatomical ROI
   |
   v
HU-based fat extraction
   |
   v
EAT candidate mask
   |
   v
Post-processing and review
   |
   v
3D EAT mask
   |
   v
Physical volume calculation
   |
   v
Visualization and export
```

The pipeline must retain intermediate outputs so each stage can be inspected.

### 9.2 Keep the baseline interpretable

A suitable initial baseline is:

1. Load and validate DICOM.
2. Convert intensities to HU.
3. Establish the anatomical ROI.
4. Apply a configurable fat threshold.
5. Generate a candidate EAT mask.
6. Allow manual correction.
7. Calculate volume using physical spacing.

The threshold and ROI protocol must be verified before clinical interpretation.

### 9.3 Evaluate multiple model families

After the baseline is established, compare:

- 2D U-Net.
- 2.5D U-Net.
- 3D U-Net.
- 3D U-Net++.
- A suitable pretrained anatomical segmentation model, if available.

The comparison should use the same patient-level split and verified Ground Truth.

### 9.4 Prioritize volume reliability

The main product output is not merely a visually attractive mask.

The application must demonstrate that:

- The mask represents the intended anatomical compartment.
- The physical volume calculation is correct.
- The result is traceable to its source image.
- The physician can inspect and correct the segmentation.
- Evaluation is performed against an appropriate reference standard.

---

## 10. Recommended Development Strategy

### Phase 1 — Data verification

- Inspect DICOM series.
- Verify HU conversion.
- Verify physical geometry.
- Inspect existing masks.
- Establish label semantics.
- Confirm image-mask correspondence.
- Record dataset licenses and permissions.

**Exit condition:** At least one usable image-mask pair has verified provenance, target semantics, and physical alignment before supervised training or evaluation begins.

### Phase 2 — Transparent baseline

- Build DICOM loading.
- Implement HU conversion.
- Implement ROI handling.
- Implement configurable thresholding.
- Generate candidate masks.
- Calculate physical volume.
- Add visualization and manual correction.

**Exit condition:** The pipeline produces reproducible candidate masks and volume calculations on verified test cases.

### Phase 3 — Model evaluation

- Select suitable model candidates.
- Verify model architecture and weight availability.
- Test inference on compatible CT data.
- Compare predictions with verified reference masks.
- Record metrics and failure cases.

**Exit condition:** A reproducible benchmark exists with patient-level separation and documented limitations.

### Phase 4 — Fine-tuning and improvement

- Fine-tune only when sufficient verified training data exists.
- Evaluate preprocessing strategies.
- Compare 2D, 2.5D, and 3D methods.
- Investigate domain differences.
- Review difficult cases with qualified specialists.

**Exit condition:** Improvements are demonstrated on held-out data and are not based on test-set tuning.

---

## 11. Research Decisions

| ID | Decision | Rationale | Status |
|---|---|---|---|
| LR-01 | Use CT as the target imaging modality | Consistent with project scope | ACCEPTED |
| LR-02 | Treat EAT as an anatomically constrained fat compartment | HU alone cannot define EAT | ACCEPTED |
| LR-03 | Build an interpretable threshold baseline | Supports early implementation and debugging | PROPOSED |
| LR-04 | Evaluate pericardium segmentation | Supported by existing research pipelines | PROPOSED |
| LR-05 | Compare 2D, 2.5D, and 3D models | Different data and hardware trade-offs | PROPOSED |
| LR-06 | Use physical volume as a core output | Main quantification objective | ACCEPTED |
| LR-07 | Include manual review and correction | Maintains human oversight | ACCEPTED |
| LR-08 | Require patient-level data splitting | Prevents data leakage | ACCEPTED |
| LR-09 | Require external validation before broad generalization claims | Internal performance is insufficient | ACCEPTED |

---

## 12. References

The following publications form the initial reference set.

1. *Deep Learning for Quantification of Epicardial and Thoracic Adipose Tissue From Non-Contrast CT.* 2018.  
   https://pubmed.ncbi.nlm.nih.gov/29994362/

2. *Fully Automated CT Quantification of Epicardial Adipose Tissue by Deep Learning: A Multicenter Study.* 2020.  
   https://pubmed.ncbi.nlm.nih.gov/32090206/

3. Hoori A, et al. *Automatic Deep Learning Segmentation and Quantification of Epicardial Adipose Tissue in Non-Contrast Cardiac CT Scans.* IEEE EMBC, 2021.  
   https://doi.org/10.1109/EMBC46164.2021.9630953

4. Hoori A, et al. *Deep Learning Segmentation and Quantification Method for Assessing Epicardial Adipose Tissue in CT Calcium Score Scans.* Scientific Reports, 2022.  
   https://doi.org/10.1038/s41598-022-06351-z

5. *Epicardial and Pericardial Fat Analysis on CT Images and Artificial Intelligence: A Literature Review.* Quantitative Imaging in Medicine and Surgery, 2022.  
   https://doi.org/10.21037/qims-21-945

6. Abdulkareem M, et al. *Quantification of Epicardial Adipose Tissue Volume and Attenuation for Cardiac CT Scans Using Deep Learning in a Single Multi-Task Framework.* Reviews in Cardiovascular Medicine, 2022.  
   https://doi.org/10.31083/j.rcm2312412

7. *Deep Learning-Based Quantification of Epicardial Adipose Tissue Volume From Non-Contrast Computed Tomography Images: A Multi-Centre Study.* European Heart Journal — Digital Health, 2025.  
   https://doi.org/10.1093/ehjdh/ztaf116

8. *Accuracy of Deep Learning in Quantifying Epicardial Adipose Tissue: A Systematic Review and Meta-Analysis.* 2026.  
   https://pubmed.ncbi.nlm.nih.gov/42925460/

---

## 13. Review Limitations

This literature review does not establish:

- That any cited model is compatible with the project's available data.
- That pretrained weights are publicly available.
- That the current dataset uses the same EAT definition as the cited studies.
- That reported performance can be reproduced with the current dataset.
- That a specific HU threshold is clinically appropriate for every CT protocol.
- That CardioFat AI has achieved any of the published results.

Before adopting a research method, review its complete methodology, training data, annotation protocol, code, model weights, and license.

---

## 14. Final Conclusion

Existing research demonstrates that automated EAT quantification from CT is technically feasible.

A recurring and particularly relevant strategy is to combine anatomical segmentation of the pericardial region with HU-based fat extraction and physical volume calculation.

For CardioFat AI, the recommended direction is therefore:

1. Establish reliable DICOM and geometry handling.
2. Verify the anatomical definition and Ground Truth.
3. Build an interpretable baseline.
4. Evaluate pericardium segmentation models.
5. Compare alternative architectures using verified patient-level splits.
6. Measure both segmentation quality and volume agreement.
7. Preserve physician review and correction.

**The project's main research challenge is not simply training a segmentation network. It is ensuring that the model identifies the correct anatomical compartment and produces a physically accurate, reproducible EAT volume.**