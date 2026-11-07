# Phase 5.4B — Model Discovery

**Reviewed:** 2026-11-07  
**Scope:** Public research, repositories, checkpoints and compatibility evidence only. No weights were downloaded, no software was installed, and no patient data was accessed.

## Finding

There are published EAT quantification systems, but the public artifacts found do not provide a checkpoint that is simultaneously (a) directly applicable to CardioFat's intended 3D EAT output, (b) openly obtainable with clearly documented model-weight rights, and (c) compatible with the present adapter's exact input/output and physical-grid contract without model-specific preprocessing work. Therefore this review does **not** select a pretrained model for immediate registration.

The literature contains several different task types:

1. **Direct EAT segmentation:** the network predicts fat/EAT labels.
2. **Pericardium or intrapericardial-region segmentation:** a network predicts an anatomical boundary/compartment. A separate, protocol-defined operation is still needed to identify EAT within it.
3. **Heart or other cardiac-structure segmentation:** useful only as an auxiliary localization/ROI aid; it is not an EAT mask.
4. **Fat-tissue segmentation:** a general fat class does not distinguish EAT from paracardial, mediastinal, or other fat.

These outputs are not interchangeable. A pericardium mask alone must never be quantified or shown as EAT. A general fat mask also cannot establish the anatomical compartment.

## Relevant discoveries

### Direct EAT or EAT quantification

- **He et al., 2020 — 3D attention U-Net on CCTA.** The paper describes direct EAT segmentation on coronary CT angiography, 200 patients, and reports Dice, sensitivity, specificity and other surface/distance metrics. This is strong task-level research evidence, but this search did not identify an author-maintained source repository or openly downloadable checkpoint. It is not a usable pretrained artifact based on current evidence. [PubMed record](https://pubmed.ncbi.nlm.nih.gov/32182595/).
- **Hoori et al., 2021 — DeepLab v3+ with adjacent-slice context.** The model predicts the region enclosed by the pericardium on non-contrast cardiac CT; the paper then applies an HU interval to derive EAT. Reported study split: 70 scans (50 training/20 testing), with Dice and volume-agreement results. This is a hybrid ROI-plus-intensity pipeline rather than a network that independently labels all voxels as EAT. No public code/checkpoint was found in this search. Its HU operation is a study-specific protocol and is not adopted here. [PubMed record](https://pubmed.ncbi.nlm.nih.gov/34892093/).
- **Theis et al., 2024 — EAT Assessment.** Public source code implements RL-based single-slice (aortic-valve-level) extraction and a 2D U-Net tissue segmentation step. The authors state that trained model weights can be shared for research on request; these are not public downloads. It is not a whole-volume 3D EAT mask. The code repository has an Apache-2.0 license. [Repository](https://github.com/ukb-rad-cfqiai/EAT_Assessment), [paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC11659545/), [repository license](https://raw.githubusercontent.com/ukb-rad-cfqiai/EAT_Assessment/main/LICENSE.txt).
- **U-Net Family for EAT in low-dose CT, 2023.** The public repository provides experiment code/configurations for 3D U-Net, attention U-Net, DAU-Net and U-Net++ experiments on ROBINSCA low-dose CT. The paper reports both pericardium and EAT labels; its U-Net++ results are reported separately for each. The repository file listing shows code/configuration but no model checkpoint, and no license file is listed. This is useful reproducibility material, not a reusable pretrained model with established reuse rights. [Paper](https://www.mdpi.com/2227-7080/11/4/104), [repository](https://github.com/Nirvanall/U-net_family_EAT_segmentationin_LDCT).
- **2025 multicentre NCCT study.** The study reports a 3D U-Net++ pericardium segmentation followed by a separate intensity-based EAT extraction stage; it includes internal development and an external cohort. It is a pericardium-plus-postprocessing system, not evidence of a publicly available EAT checkpoint. Public source/weights were not identified in this review. The published pipeline's HU and ROI choices remain study-specific and are not imported into CardioFat. [Paper](https://academic.oup.com/ehjdh/article/6/6/1223/8284741).
- **HARTA.** This is a non-neural, semi-automatic NCCT tool using image-processing, heart localization, an editable pericardial ROI and thresholding. It has no trained weights and is explicitly a prototype; its CC BY-NC-SA 4.0 license is non-commercial. It is useful as a literature/software comparator only, not an AI model candidate. [Repository and license](https://github.com/aforebelo/HARTA), [paper](https://doi.org/10.1016/j.cmpbup.2022.100079).

### Pericardium, heart, and generic segmentation

- **DeepHeartSeg / DeepHeart.** The public release page lists a 331 MB archive and the repository README says it contains heart-segmentation source, sample subjects/masks and model weights. The repository was developed with Python 2.7.17 and the README states the code/data are for reproducible research, not clinical care or commercial use. The Zenodo record's license field is blank in the visible metadata. The available evidence describes heart/pericardial support within a larger EAT quantification workflow; it does not establish a standalone EAT-label checkpoint. Treat as research-only and rights-unclear until the authors clarify the archive weights and intended target. [Repository](https://github.com/AIM-Harvard/DeepHeartSeg), [Zenodo release](https://zenodo.org/records/10724420), [related paper](https://www.nature.com/articles/s43856-024-00475-1).
- **TotalSegmentator trunk_cavities.** The official task list includes a pericardium class together with thoracic/abdominal cavities and mediastinum. It is an anatomical structure model, not EAT. The software accepts CT volumes/DICOM folders and returns masks, but normal use downloads task weights; some tasks have separate license terms. The repository lists the main software as Apache-2.0 and describes CPU/GPU support, while explicitly saying it is not intended for clinical use. Use could at most be explored as an auxiliary pericardium proposal after verifying the exact task weights, license, anatomy performance, and output grid on authorized synthetic/approved data. It cannot provide an EAT result alone. [Official repository/task list](https://github.com/wasserth/TotalSegmentator).
- **nnU-Net v2.** A supervised 2D/3D segmentation framework, not an EAT pretrained model. It adapts training/inference configuration to supplied data and is an appropriate future training baseline only after eligible expert-reviewed labels and patient-level splits exist. The code is Apache-2.0; that does not grant rights to arbitrary third-party checkpoints/data. [Official repository](https://github.com/MIC-DKFZ/nnUNet).
- **MONAI 3D U-Net.** MONAI is a toolkit/component choice, not a named EAT checkpoint. The installed environment includes MONAI, but that fact supplies no EAT weights or task validation. [MONAI documentation](https://docs.monai.io/en/stable/).

## Evidence limits

- “No public weights found” means none were identified in the public paper/repository/artifact pages reviewed on the date above; it is not proof that authors cannot provide them privately.
- Paper metrics are reported in model-specific cohorts and annotation protocols. They are not comparable head-to-head and do not predict performance on CardioFat data.
- Repositories can change. Before any later acquisition, re-check the exact release, file hashes, weight provenance, dataset permissions, license scope, and model card.
- Public code availability does not imply public training-data access or checkpoint redistribution rights.

## Decision

No direct EAT pretrained checkpoint met the review's minimum conditions for immediate integration. A pericardium tool may be evaluated later as an auxiliary ROI candidate, but only after target semantics, weight licensing, pericardium performance requirements, and expert-approved EAT derivation are established.
