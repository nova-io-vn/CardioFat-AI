# ruff: noqa: F821
# Notebook-cell template: named inputs come from preceding authorized cells, not a standalone CLI.
import os
import shutil

RUN_ROOT = Path("/content/cardiofat-EXP-NNUNET2D-20261107-001")
DATASET_NAME = "Dataset502_CardioFatPartialV2"
raw_target = RUN_ROOT / "nnUNet_raw" / DATASET_NAME
if raw_target.exists():
    verify_development_bundle(raw_target, EXPECTED_MANIFEST_SHA256)
else:
    shutil.copytree(SOURCE_BUNDLE, raw_target)
for name in ("nnUNet_raw", "nnUNet_preprocessed", "nnUNet_results"):
    folder = RUN_ROOT / name
    folder.mkdir(parents=True, exist_ok=True)
    os.environ[name] = str(folder)
freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, check=True)
(RUN_ROOT / "environment-sourcefix.txt").write_text(freeze.stdout)
run_metadata = {"experiment_id": "EXP-NNUNET2D-20261107-001", "status": "READY", "seed": 20261107,
    "dataset_version": "visual-lab-full-partial-v2", "split_version": "vl-partial-patient-split-v2",
    "model": "nnU-Net 2D / nnUNetTrainer / no pretrained weights", "configuration": "2d", "fold": 0,
    "torch": torch.__version__, "nnunetv2": metadata.version("nnunetv2"), "gpu": torch.cuda.get_device_name(0),
    "expected_bundle_manifest_sha256": EXPECTED_MANIFEST_SHA256, "cloud_destination_reference": CLOUD_DESTINATION_REFERENCE,
    "nnunet_source_commit": "4d545737e61fffe3399bcca83501e853b8cdec1a", "clinical_status": "NOT_VALIDATED", "determinism": "Best-effort seeding; CUDA/augmentation determinism not guaranteed"}
(RUN_ROOT / "run_metadata.json").write_text(json.dumps(run_metadata, indent=2))

print("EXPERIMENT_READY: 6 training / 2 validation; official source fix; environment recorded")
