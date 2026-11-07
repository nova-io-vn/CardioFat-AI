# Phase 5.4B — Recommendation

## Decision

**No pretrained model is currently qualified for direct EAT inference in CardioFat AI.** Do not register a checkpoint or enable the AI action for real data from the candidates identified here.

There is relevant published EAT research, and public code exists for several workflows, but the review did not find a public direct-EAT checkpoint with both clear weight rights and a documented input/output/physical-grid contract that can safely use the current pipeline. The direct 3D papers most relevant to whole-volume work do not expose a public checkpoint in the sources reviewed. The EAT Assessment project makes research weights request-only and predicts a selected AV-level 2D slice. DeepHeartSeg exposes a model artifact archive but is heart/pericardium workflow support with historical Python 2.7 requirements and unresolved checkpoint rights/target semantics. Neither is ready for integration.

## Priority and fallback

- **Priority research direction:** seek author access and full model card/artifact details for a direct 3D EAT model (e.g. the 3D attention U-Net class in He et al.) or for a direct-EAT checkpoint from the U-Net Family LDCT work. No checkpoint is selected until provenance and license are confirmed and CardioFat's annotation protocol/reference data are ready.
- **Auxiliary fallback only:** evaluate TotalSegmentator's trunk_cavities pericardium output as a possible manually reviewed ROI proposal, subject to exact task-weight license/version review and technical evaluation. It is explicitly not an EAT segmentation. Before an EAT mask can be derived, an expert-approved protocol must specify the anatomical compartment, slice limits, HU handling, ambiguity policy and postprocessing. None is set here.
- **Training framework fallback:** nnU-Net v2 or MONAI 3D U-Net may be compared later after annotation readiness, but neither provides a pretrained EAT checkpoint.

## What is usable now?

- Phase 5.4A mock adapter is usable for software-path tests only.
- No discovered external checkpoint is approved for local use now.
- Public code may be studied under its actual source license, but source availability does not grant rights to weights, images, or datasets. HARTA is a non-AI/non-commercial comparator; unverified BMP labels remain excluded.
- The existing local registry remains empty by design.

## Required before model integration

1. Expert-approved EAT annotation protocol and case-level reference masks with verified DICOM correspondence/geometry.
2. Authorized patient-level dataset and frozen train/validation/test governance; no use of current unverified BMP GroundTruth.
3. Candidate checkpoint files with written artifact license/permission, SHA-256, source/version, model card and output label definitions.
4. A comparison of candidate preprocessing against the CardioFat Phase 1 HU and geometry pipeline. Any resampling must include explicit, reversible physical transforms and tests.
5. A typed task/output contract that distinguishes direct EAT from pericardium, heart, and general fat; current viewer labels should not imply every output is EAT.
6. Runtime evaluation. This host has an NVIDIA GTX 1650 Ti reported by Windows, but installed PyTorch is CPU-only (2.15.0+cpu; CUDA unavailable). System memory is 21.94 GiB total, about 4.71 GiB available at inspection; D: has about 24.18 GiB free. Large 3D models may require tiling or a different inference machine, but no performance estimate was run.
7. Re-check code, checkpoint, dataset and deployment licenses before adopting any candidate. This technical report is not legal advice.

## Next step

Resolve annotation/protocol readiness and request exact model artifacts/rights from the authors of the best direct 3D candidates. Then bring one candidate's paper, checkpoint, license and input/output specification back for a separate compatibility decision. Only after explicit approval should an adapter be implemented or any weights acquired. No training, installation, download, or patient-data processing occurred in Phase 5.4B.
