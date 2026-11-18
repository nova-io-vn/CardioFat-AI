# CardioFat AI abstract draft

Proposed competition track: Track 3 MedTech Innovation HealthTech Pitch. Confirm eligibility with the organizing committee.

Title: CardioFat AI: A Local Platform for Experimental Epicardial Adipose Tissue Segmentation and Geometry-Based Quantification on Cardiac CT

Authors: Quoc Bao Dinh. Presenting author: Quoc Bao Dinh .
Affiliation: Department of Diagnostic Imaging and Interventional Radiology, Vinmec International Hospital, Hanoi, Vietnam.

Position: Applied AI Intern, Vingroup Applied AI Talent Program.

- Corresponding Author:

- Name: Quoc Bao Dinh

- Email: dqbao.dev@gmail.com

- Phone: +84 345 591 223

ORCID: Not available (optional)
Keywords: Epicardial adipose tissue; Computed tomography; Medical image annotation; Physical geometry; Human review.

## Summary

CardioFat AI integrates local cardiac CT processing, experimental AI segmentation, geometry-based volume measurement and human review. A 20-epoch nnU-Net pilot achieved Dice 0.8245 on two partially annotated validation cases. Independent testing, complete-reference volume assessment and clinical validation remain pending.

## Abstract text

### Background

Reproducible epicardial adipose tissue quantification requires anatomical compartment identification, reliable reference masks and preservation of CT physical geometry. Automated segmentation must distinguish technical pipeline correctness from clinically meaningful accuracy.

### Innovation

CardioFat AI connects local DICOM ingestion, Hounsfield unit processing, manual mask editing, experimental AI inference, physical volume measurement and human review through a shared Python backend and Web/Desktop prototypes.

### Methods and product development

The pipeline validates series identity, physical slice ordering, orientation and spacing, and rejects incompatible mask geometry. Voxel counts are converted to millilitres using physical voxel volume. Mask revisions preserve prior outputs. Technical derivatives of the Visual Lab Cardiac Fat Database were prepared without changing original images. Uncertain colors, unmatched slices and uncovered bitmap margins were excluded from supervision using ignore labels. Ten partially annotated cases were allocated to six training, two validation and two held-out cases using source patient identifiers for grouping. A 2D nnU-Net was trained from scratch for 20 epochs on a Colab T4 and integrated locally as an experimental model.

### Results and validation

Technical preparation produced 20 geometry-validated HU volumes from 878 CT instances; ten cases provided 391 content-matched annotation planes. The pilot's two partially annotated development validation cases yielded foreground-mean Dice 0.8245 and IoU 0.7043. The software suite passed 144 synthetic tests. The actual checkpoint completed CPU inference and backend integration checks on synthetic CT while preserving geometry. On a GTX 1650 Ti, two synthetic 48-slice, 512-by-512 CUDA runs required 39.5 and 44.3 seconds for inference and quantification, excluding model loading. Interactive AI viewer verification, held-out evaluation and complete-reference volume accuracy remain pending.

### Impact and future application

The platform supports reproducible segmentation research and expert review. Additional verified annotations, independently confirmed patient grouping, usability testing and clinical validation are required before clinical deployment.

## Submission preparation notes

Software maintenance note (2026-11-08): corrected the Web series-opening condition that disabled runnable experimental models. Functional JavaScript regression checks passed; this does not add clinical evidence or constitute interactive visual verification. Scientific results above are unchanged.

DRAFT ONLY. Not submitted. Template reviewed: 260807_VMEC_ABSTRACT SUBMISSION TEMPLATE.docx. Title is below 25 words; summary is below 50 words; structured abstract is below 300 words. The template gives conflicting summary limits (300 words in the main table, 50 in author instructions); the stricter limit is used. No references or figure included in the abstract. Test count refers to the executed software suite (144 passed), not clinical validation. Metrics refer only to two partially annotated development validation cases; they do not establish accuracy on new patients or whole-volume measurement error.

Author approval, originality, ethics/consent applicability, conflicts, funding and copyright declarations require author confirmation. No declaration is checked on anyone's behalf. The original Word template is preserved. This editable Markdown draft can be transferred into the template after authorship and track confirmation.

Current handoff status: the owner approved the patient-level 6/2/2 research split and transfer of eight development cases to their Colab runtime. The 20-epoch pilot completed; all artifact hashes were checked. Ten additional cases remain excluded pending correspondence verification. The model is EXPERIMENTAL, NOT_VALIDATED. Partial-reference validation does not establish whole-volume accuracy. Web interactive AI controls and native Desktop AI use remain visually unverified. No submission has been made.

## Readiness update ? 2026-11-08

Fresh backend verification after relocating the model: health HTTP 200; cardiofat-eat-pilot20 registered and runnable on CPU. This check did not execute a new real-patient inference or visually validate the Web/Desktop AI controls. Storage cleanup changed no scientific result. See docs/training/LOCAL_APPLICATION_TEST_GUIDE.md for startup and manual acceptance checks. Author/contact information above is preserved as supplied; submission declarations remain unconfirmed.

UI maintenance update (2026-11-08): Web controls were regrouped into a four-step import-to-export workflow with optional ROI/baseline tools in an advanced section. Synthetic DOM/API interaction regressions passed. Only the initial empty workspace was visually checked in native Chrome; complete interactive visual QA and final responsive adjustment verification remain pending after Computer Use stopped on URL-policy detection. No scientific results, weights, dataset split or clinical claims changed.
