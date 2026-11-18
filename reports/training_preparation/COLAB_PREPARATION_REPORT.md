# Approved split and Colab training preparation

Date: 2026-11-07. Experiment: EXP-NNUNET2D-20261107-001.

Status: LOCAL_DATASET_EXPORTED_AND_CHECKED. COLAB_EXECUTION_NOT_RUN. MODEL_TRAINING_NOT_RUN.

## Owner decisions and scope

The owner reconfirmed dataset acceptance and explicitly approved a 6 training / 2 validation / 2 independent-test patient-group split. This supersedes the preceding split deferral. Anatomical acceptance is recorded as USER_REPORTED_EXPERT_CONFIRMATION; no signed protocol, clinical validation or new digital mapping is invented.

Only the ten technically mapped cases enter this experiment: 419 CT slices, of which 391 have verified annotation planes and 28 are entirely ignored. The ten other CT cases remain outside supervised training. No new registration, label interpolation, HU threshold or anatomical rule was introduced.

## Frozen local artifacts

- Full local export: application derived storage `nnUNet_raw/Dataset502_CardioFatPartialV2`.
- Development-only bundle: application derived storage `colab-development-v2-20261107/nnUNet_raw/Dataset502_CardioFatPartialV2`.
- All medical images and private input paths remain outside this repository.
- Label policy: 0 background, 1 pure-red EAT, 2 ignore. Mixed red-bearing pixels, unmatched planes and uncovered translated bitmap margins stay unknown. The export explicitly records `complete_annotation=false`; partial labels are permitted only with explicit ignore-label configuration and owner-reported expert/usage confirmation.
- Fixed seed 20261107 determines case-group assignment before model execution. Source-derived patient groups are distinct across all three partitions; this is not independent identity adjudication.
- Full dataset contains separate `imagesTs` and `referenceTs`. Neither directory, neither held-out case nor original DICOM/BMP is included in the Colab development bundle. Only eight development images/masks, dataset configuration, fold-0 split and a checksum manifest are copied.
- NIfTI read-back verified identical voxel values and physical grid within serialization tolerance. No HU rescale is applied on export. All selected inputs and outputs have recorded hashes.

Assignments and frozen manifest digests: [COLAB_PREPARATION_QA.json](COLAB_PREPARATION_QA.json). Private input/source maps are intentionally not copied into the bundle. Do not reuse the superseded four-case Dataset501 split.

## Software changes

1. `cardiofat/training/preparation.py`: explicitly support incomplete annotations with ignore=2 rather than claiming complete annotation. Preserve prior permission/review, HU, grid, label and leakage gates. Export completeness status in provenance.
2. `cardiofat/training/handoff.py`: development-only allowlisted local copy; validate case/group partitions, fold membership, file hashes, size and ignore configuration; reject overwrites, stale inputs, extra transferred files, path escapes and mismatched manifest digests. No network calls.
3. `notebooks/CARDIOFAT_COLAB_HANDOFF.ipynb`: replace stale four-case instructions with the frozen ten-case experiment and eight-case development bundle. Include GPU/runtime checks, guarded Colab-only package installation, installed ignore-label/intensity-statistics regression, bundle/geometry verification, planning, fixed split placement and guarded fold-0 training.
4. `tests/test_training_preparation.py`: regress partial annotation, holdout exclusion, patient leakage, checksum tampering, accidental extra files, immutable destinations, notebook syntax and inclusion of the tested verifier.
5. `experiments/configs/EXP-NNUNET2D-20261107-001.json`: planned experiment, inputs/split/checksum references, model/configuration, seed, local environment, dirty source revision and unmeasured result fields. Source file snapshot is in the companion `.sources.json` file. Training environment/GPU/budget/results remain unset.
6. README, training guide, data/geometry/model documents, experiment log and VAMIN abstract updated. Earlier reports retain their historical findings with a superseding handoff notice.

## Proposed GPU execution

Use nnU-Net 2D, standard nnUNetTrainer, fold 0, candidate nnunetv2 2.8.1, no pretrained weights. This is a feasibility baseline; no qualified direct-EAT checkpoint was integrated. Comparing 3D or pretrained transfer remains later work after a measured baseline and GPU planning.

The notebook does not mount Drive, upload data or execute installation/training automatically. An explicit account/destination authorization is needed before transferring the exact development bundle. Header stripping is not proof that all images lack burned-in identifiers; confirm the permitted transfer/privacy assessment. Only after an authorized Colab GPU is connected can its actual VRAM, package resolution and training-time budget be verified.

Planning uses eight development cases, including validation, as in the standard nnU-Net workflow; independent test is absent. The fixed split is installed before training, and only fold 0 is defined. No automatic five-fold split, fold-all training, independent-test tuning, model selection or morphological postprocessing is enabled.

Inspect generated CT intensity statistics and plans before training. The CT normalizer's learned foreground clipping may narrow to the EAT intensity range and reduce non-fat anatomical contrast. This is an experiment-design limitation, not authorization to set a clinical HU threshold. The installed fingerprint extractor is checked with a synthetic example to ensure ignore=2 does not enter foreground HU statistics. This dependency check is prepared but NOT_RUN locally because nnU-Net is not installed here.

The seed wrapper initializes Python, NumPy and Torch before entering training and records its seed; CUDA/augmentation determinism is not guaranteed. Preserve plans, fixed split, environment, input hashes, logs and checkpoint hashes. No runtime estimate, segmentation metric or measured volume accuracy exists yet.

## Verification evidence

| Criterion | Result |
|---|---|
| Existing environment | Python 3.12.5, torch 2.15.0+cpu, CUDA false, nnunetv2 absent |
| Ten-case local export / read-back | VERIFIED |
| Split 6/2/2 and source-derived patient leakage checks | VERIFIED |
| Eight-case development bundle and holdout exclusion | VERIFIED |
| Full pytest suite | 130 passed, 0 failed, 0 skipped; three SWIG deprecation warnings |
| Ruff, compileall, JS syntax, two JS functional checks, diff whitespace | VERIFIED |
| Notebook JSON/code-cell syntax and tested verifier inclusion | VERIFIED |
| Colab dependency installation and installed ignore-statistics test | NOT_RUN |
| Colab GPU training / memory / runtime | BLOCKED: no connected authorized GPU runtime |
| Cloud data transfer | NOT_PERFORMED |
| Model accuracy / dense-volume benchmark / clinical validation | NOT_RUN / NOT_VALIDATED |

Commands: `.venv\Scripts\python.exe -m pytest -q`; `.venv\Scripts\python.exe -m ruff check cardiofat backend clients scripts tests`; `.venv\Scripts\python.exe -m compileall -q cardiofat backend clients scripts tests`; `node --check clients/web/assets/app.js`; `node tests/test_web_rendering.cjs`; `git diff --check`. Notebook code cells were compiled without executing them. Local bundle manifest/file verification was executed on the actual development bundle.

No original DICOM/BMP or existing mask was modified. No local dependency installation, weight download, model training, external medical-data upload, commit or push occurred.

## Next handoff

Connect Colab GPU and identify the authorized destination for this exact eight-case development bundle. Then verify runtime compatibility and plans, agree the long-run budget, and start the prepared experiment interactively. The two held-out cases stay local until checkpoint selection and the evaluation protocol are frozen. Partial-reference overlap must exclude ignored voxels; total EAT volume error cannot be established against these incomplete references.

## Primary sources rechecked

- [nnU-Net usage and training](https://github.com/MIC-DKFZ/nnUNet/blob/master/documentation/how_to_use_nnunet.md).
- [Official partial-label support](https://github.com/MIC-DKFZ/nnUNet/blob/master/documentation/ignore_label.md).
- [Package metadata and dependencies](https://github.com/MIC-DKFZ/nnUNet/blob/master/pyproject.toml).
- [Fingerprint extractor excluding ignore voxels from intensity statistics](https://github.com/MIC-DKFZ/nnUNet/blob/master/nnunetv2/experiment_planning/dataset_fingerprint/fingerprint_extractor.py).

Source review does not substitute for actually running the pinned dependency in the assigned GPU runtime.
