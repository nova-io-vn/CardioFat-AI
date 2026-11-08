# Training readiness and Colab handoff

Status: preparation tooling implemented; no training run. This is the next step toward automatic DICOM to EAT mask to physical volume.

## Current evidence and blockers

The project owner reports that a physician confirmed all current annotations. Record that as USER_REPORTED_EXPERT_CONFIRMATION; no physician identity, written protocol or case-by-case approval record has been invented. This supersedes the prior statement that no physician confirmation had been reported, but does not establish clinical validation.

Local runtime verified: Python 3.12.5, torch 2.15.0+cpu, CUDA unavailable, MONAI 1.6.1; nnunetv2 not installed. No local packages installed and no checkpoint downloaded in this work.

DICOM to BMP correspondence still needs technical evidence. Nine sampled color BMPs (three per GroundTruth category) contain mixed channel colors, and the pure-channel decoder refuses them. This is an encoding issue, not a rejection of the physician's anatomical assessment. Use the original annotation tool's documented color/export convention or an explicitly confirmed exact palette. Do not guess a red-channel threshold or set ambiguous pixels to background. Do not treat absent annotated slices as negative labels.

## Implemented preparation API

- cardiofat.dataset.color_labels.decode_channel_tints: optional, explicitly selected pure-channel convention; grayscale/black background, red EAT, green mediastinal, blue boundary. Not compatible with the nine real samples tested.
- decode_explicit_palette: exact externally confirmed RGB-to-label mapping; rejects unmapped colors.
- assemble_eat_mask: requires explicit correspondence evidence and labels for every physical source slice; no resize, registration, slice-order guessing or HU filtering.
- cardiofat.training.preparation.TrainingCase and export_nnunet_dataset: require internal opaque case/patient/protocol/mapping references, explicit partition, permission, expert-review, complete labels, validated HU provenance, binary masks and matching geometry. Reject patient-level leakage before writing.
- Export writes fresh NIfTI images without copying DICOM tag metadata, checks voxel/geometry read-back, keeps independent-test labels in referenceTs, writes checksums/provenance and an explicit development fold when a validation partition is supplied. It never applies HU rescale.
- scripts/prepare_training_dataset.py exports approved HU/mask pairs from a private local manifest to a new directory outside this repository. Never commit that manifest or exported images. No automatic patient-token generation or split ratio selection.

Private manifest schema: object with cases list. Each entry contains case_id, patient_group, partition (training/validation/test), hu_image (local HU volume path), mask (aligned binary mask path), protocol_version, mapping_evidence (opaque evidence record ID), permission_confirmed, expert_review_confirmed, complete_annotation (JSON booleans), hu_status RESCALE_APPLIED_ONCE_BY_PHASE1. Paths are local private inputs, not API parameters or public reports. Verify no burned-in identifiers and confirm anonymization policy before any external transfer; stripped headers alone do not make images anonymous.

Local command: .venv\Scripts\python.exe scripts/prepare_training_dataset.py PRIVATE_MANIFEST.json NEW_EXTERNAL_DIRECTORY/Dataset501_CardioFat

Export is immutable: existing directory is refused. A filesystem interruption can leave an incomplete directory; do not train unless both manifests exist and read-back completed. Preserve failed exports for investigation or remove them only under an authorized storage workflow.

## Model experiments to prepare

1. nnU-Net 2D and 3D full-resolution are baseline candidates; final planning depends on the verified dataset geometry and GPU memory. Not an EAT pretrained checkpoint.
2. TotalSegmentator trunk_cavities pericardium can be evaluated as an auxiliary ROI proposal, subject to exact task-weight license and geometry checks. Never call its mask EAT.
3. MedicalNet ResNet18 is a candidate pretrained encoder for a separate compatible 3D architecture, not a drop-in nnU-Net checkpoint. It requires an explicit architecture adapter and audited key/shape/preprocessing compatibility. No claim of improvement until measured.

Sources checked: [nnU-Net input format](https://github.com/MIC-DKFZ/nnUNet/blob/master/documentation/dataset_format.md), [fine-tuning compatibility](https://github.com/MIC-DKFZ/nnUNet/blob/master/documentation/pretraining_and_finetuning.md), [MedicalNet source and weights description](https://github.com/Tencent/MedicalNet), [MedicalNet MIT license](https://github.com/Tencent/MedicalNet/blob/master/LICENSE), [TotalSegmentator](https://github.com/wasserth/TotalSegmentator).

## Colab gate

Do not connect or upload data yet solely to bypass unresolved correspondence. First freeze the mapped dataset version, protocol, patient-group split, source/label checksums, independent holdout and intended acquisition domain. Then request a GPU runtime from the user. A Colab connection does not authorize uploading patient data: confirm the exact derived dataset, cloud destination/account and data-use permission before transfer. This implementation has not uploaded data.

The notebook notebooks/CARDIOFAT_COLAB_HANDOFF.ipynb now includes guarded cells for Colab-only installation, bundle/geometry verification, planning and fold-0 training. It does not mount Drive, upload files, download pretrained weights or execute installation/training automatically. No notebook GPU cell has been executed locally. Official nnU-Net source currently declares 2.8.1, Python >=3.10 and excludes torch 2.9.*. Resolve a tested Colab version set and capture pip freeze before experiments; the repository requirements remain unchanged. GPU VRAM and worker count must be checked against actual nnU-Net plans. The upstream guide recommends GPU training and lists 10 GB GPU memory for its training setup; this is not a measured CardioFat requirement.

After export and GPU verification: set nnUNet_raw, nnUNet_preprocessed and nnUNet_results to approved directories. Run planning with integrity verification. Copy the reviewed splits_final.json from the raw export into the corresponding preprocessed dataset directory before any training. If there is no reviewed split file, STOP rather than allowing automatic splitting by case. For a fixed development split, only fold 0 is defined; do not run folds 1-4. Keep referenceTs out of training, preprocessing statistics and checkpoint selection. Start 2D fold 0 first; compare 3D only after memory planning. Training commands must be executed interactively after handoff, not by the local preparation script.

Evaluation: per-patient Dice/IoU, precision/recall, false-positive/negative regions, physical surface distances with defined empty-mask policy, absolute/relative volume error and runtime. Tune only development data; independent test remains frozen. No acceptance threshold or performance claim is invented.

## Verified Visual Lab pilot update

A later authorized read-only reconstruction established four complete-mapping cases/166 slices after exact intensity-verified integer translations and independent pure-red annotation checks. Five of nine valid-UID series were excluded; 498 malformed-UID instances remain excluded. The earlier case-001 preview is superseded by stricter QA; use case-004. Research policy vl-mixed-ignore-v1 labels pure red as EAT and mixed red-bearing pixels as ignore=2. No ambiguous voxel was forced into EAT/background. Partial-label nnU-Net export and a fixed 2 train / 1 validation / 1 held-out internal test split were written outside Git. This enables feasibility training only, not a dense-reference full-volume benchmark. See reports/training_preparation/VISUAL_LAB_PILOT_REPORT.md for evidence, sources and limitations. Prior statements that no real export exists describe the earlier preparation stage. No training or cloud upload has run.

## Current full-data recovery status (2026-11-07)

This update supersedes the four-case training pilot above. All 878 original DICOM instances now have separate technical copies with internal UIDs and 20 validated HU volumes; originals retain their original metadata, including malformed UIDs. Ten cases / 419 CT slices have partial masks with 391 technically verified annotation planes; 28 entire slices, mixed red-bearing boundaries and uncovered translated bitmap margins are ignore=2. Ten other cases / 459 slices await reliable correspondence. GroundTruth-FatRange and HigherRange were inventoried, not accepted as independent reference labels by this recovery.

The old Dataset501 four-case export is superseded for training because translated footprint margins were not explicitly ignored. No training used that export. Source PatientID grouping is recorded privately, not independently adjudicated patient identity. The owner reports physician acceptance; transformed-overlay and complete anatomical coverage review remain pending. No clinical validation or dense full-volume benchmark eligibility is claimed.

The owner chose to recover more data before choosing a split: no new split, training or upload was performed. See [full normalization report](../../reports/training_preparation/FULL_DATA_NORMALIZATION_REPORT.md) and its redacted QA JSON. Private HU/mask derivatives and source maps remain outside Git.

## Approved 6/2/2 handoff (2026-11-07)

After additional recovery diagnostics, the owner explicitly approved 6 training / 2 validation / 2 independent test cases. This supersedes the earlier split deferral. A fresh private Dataset502_CardioFatPartialV2 export contains 10 cases / 419 CT slices / 391 matched annotation planes with explicit ignore=2. Ten unresolved cases remain excluded; no unknown voxel became a negative label. All NIfTI voxel/grid read-backs passed. The independent test has only partial references; it is not a dense full-volume EAT benchmark.

An allowlisted Colab development bundle contains only the 8 training/validation cases, dataset.json, fixed fold-0 splits and a checksum manifest. No original DICOM/BMP, holdout images/labels or private source mapping is included. Local creation of this bundle does not authorize cloud transfer. The notebook checks the frozen manifest, files, geometry, GPU and installed ignore-label behavior before planning. Installation, preprocessing and training have separate explicit start controls. No package was installed locally and no training/upload occurred.

Experiment: EXP-NNUNET2D-20261107-001, PLANNED. The local PyTorch build is CPU-only. Colab GPU connection, exact cloud-destination authorization, runtime dependency checks and training budget remain pending. See [Colab preparation report](../../reports/training_preparation/COLAB_PREPARATION_REPORT.md). Clinical validation remains NOT_VALIDATED.


## Authorized Colab execution update (2026-11-07)

Owner-authorized transfer of the 8-case development bundle completed; ZIP/manifest/file hashes and all 8 physical image/mask grids passed on Colab T4. PyPI nnunetv2 2.8.1 failed the ignore/HU fingerprint regression. The owner approved official source commit `4d545737e61fffe3399bcca83501e853b8cdec1a`; the fresh-interpreter regression passed after installation. Planning/preprocessing completed with the fixed fold-0 split.

The owner selected a 20-epoch pilot, experiment EXP-NNUNET2DPILOT-20261107-001, using official nnUNetTrainer_20epochs, no pretrained weights. Training is RUNNING; first epoch took 194.7 seconds and checkpoint_best.pth appeared. No final evaluation or clinical accuracy is claimed. GPU: Tesla T4 (14.56 GiB), Python 3.13.16, torch 2.14.1+cu130. Ten unmapped cases and both independent-test cases remain outside training. See reports/training_preparation/COLAB_RUNTIME_SESSION.json and the runtime report for current status.


## Completed pilot / local inference update (2026-11-07)

Supersedes earlier NOT_RUN/RUNNING preparation states: EXP-NNUNET2DPILOT-20261107-001 completed 20 epochs. Validation on two partially labeled development cases: Dice 0.8244795, IoU 0.7042611. Holdout evaluation NOT_RUN. No complete-reference volume accuracy or clinical validation is established.

The local nnU-Net adapter consumes HU ZYX once, passes backend-derived ZYX spacing to the official predictor, and uses its crop/resample/normalize/inverse transforms. Outer normalization and patching are rejected for this adapter. Output probabilities must match the original array dimensions; the validated mask receives the original LPS physical grid before volume measurement. Full manifest and checkpoint hashes are verified before trusted checkpoint deserialization. No weight download occurs.

Windows uses the pinned official nnU-Net revision in requirements-nnunet.txt. PyTorch 2.15.0+cpu was preserved; timm changed from 1.0.31 to 1.0.22 to satisfy dynamic-network-architectures. pip check passed. Checkpoint and registration remain outside Git. The backend reads CARDIOFAT_MODEL_CONFIG or its local storage model_config.json. Web allows explicitly runnable EXPERIMENTAL entries while retaining review warnings. Original data and prior predictions are preserved.

Evidence: reports/training_preparation/PILOT20_TRAINING_AND_INTEGRATION_REPORT.md. Clinical status remains NOT_VALIDATED.
