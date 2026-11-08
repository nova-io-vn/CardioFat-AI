# Pilot20 training and local integration

Experiment: EXP-NNUNET2DPILOT-20261107-001. Status: COMPLETED technical run; EXPERIMENTAL; clinical NOT_VALIDATED.

## Training evidence

Owner-authorized Colab T4 run completed epochs 0?19 (20 epochs), official nnUNetTrainer_20epochs, seed 20261107, 6 training / 2 validation cases; no pretrained initialization. Total recorded training/validation QA elapsed time: 3749.13955 seconds. Official source revision: 4d545737e61fffe3399bcca83501e853b8cdec1a. The PyPI ignore/HU regression had failed; the pinned official correction passed before training.

Two partial-reference development validation cases: foreground-mean Dice 0.8244795474696424; IoU 0.7042611334593014. Ignore voxels are excluded. These are development validation results, not independent-test performance, dense reference validation, full-volume accuracy or clinical validation. Both held-out cases remain unevaluated. Ten unrecovered cases remain excluded.

Archive: 742101595 bytes, SHA-256 5b734821b5aa421b9d93db0479553a77d148cc94916a56dc5e215393052157fa. CRC and all 20 member hashes verified. No original DICOM/BMP images were packaged. Both checkpoint dictionaries passed restricted local read-back, epoch 20 and finite tensors. Serialized state element counts include aliases and must not be described as unique trainable parameter counts.

## Implementation

New: cardiofat/inference/nnunet.py (official predictor bridge and full artifact verification), cardiofat/inference/local_model.py (operator-owned registration), requirements-nnunet.txt, tests/test_nnunet_adapter.py. Modified: inference pipeline and registry; backend main/services/inference_manager; Web app.js; Web rendering regression checks; README, model card, experiment log, data flow, training guide and VAMIN abstract. Existing unrelated changes are preserved.

HU enters as ZYX with no second slope/intercept conversion. Only canonical spacing from the source image reaches model preprocessing. The official predictor performs its learned normalization, tiling and inverse transforms. Outer clipping/normalization/patching is refused. Output must be finite binary-class probabilities on the source array grid. Geometry validation precedes voxel-volume quantification. Clinical HU thresholds were not introduced. The learned normalization clipping values are model preprocessing statistics, not an approved EAT definition.

The final checkpoint is frozen for integration. Weights, medical derivatives and registration stay in private local storage outside Git. All artifact hashes are checked before upstream trusted pickle loading. This does not make arbitrary uploaded checkpoints safe. Experimental model checksums are enforced. Web model selection permits explicitly runnable experimental weights; changing series during inference cannot attach the completed mask to another series.

Dependencies: installed the pinned nnU-Net source and missing dependencies only, with existing PyTorch 2.15.0+cpu preserved. timm 1.0.31 ? 1.0.22 was required by dynamic-network-architectures; original requirements.txt unchanged. pip check: no broken requirements.

## Executed verification

- Real checkpoint on synthetic 3?32?32 HU CT: COMPLETED CPU, 35.75 seconds including load/verification; unchanged HU, dimensions/spacing/origin/direction preserved. Predicted empty mask is valid software output on a non-anatomical fixture, not evidence of EAT sensitivity.
- Real checkpoint through FastAPI: synthetic DICOM import ? background inference ? mask PNG ? export creation: VERIFIED. Health requests succeeded while inference ran; source hashes unchanged; output physical grid matched CT.
- pytest: 141 passed, 0 failed, 0 skipped; three existing SimpleITK SWIG deprecation warnings.
- Full static checks and JavaScript regression results are recorded in FINAL_LOCAL_CHECKS.txt.
- Browser interaction: BLOCKED. Computer Use stopped because it could not determine the Chrome URL confidently enough to enforce policy. No claim of visual verification of the AI controls is made.
- Native Desktop AI control integration/visual verification: NOT_TESTED / not implemented. Shared backend remains available; this delivery integrates the Web Run AI path.
- Full real-case Windows inference, independent test, complete-reference volume error and export archive read-back for this specific real checkpoint: NOT_RUN. Existing synthetic export tests remain separate evidence.

## Remaining conditions

Review real validation predictions locally with an authorized expert; resolve mixed colors and incomplete annotation coverage; verify patient identity grouping and protocol decisions. Freeze an evaluation policy for partially annotated holdouts before any test run. Twenty epochs and two partial validation cases are a pilot, not a production model or generalization study. Assess additional authorized labeled cases before longer training. No new training, weights download, clinical thresholds, data split changes, commit or push occurred in this integration step. Original DICOM/BMP data were not modified.
