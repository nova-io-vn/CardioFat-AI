# ruff: noqa: F821
# Notebook-cell template: named inputs come from preceding authorized cells, not a standalone CLI.
# Finalize only a successfully trained and geometry-checked run. No raw images are packaged.
import json
import time
import zipfile

for completion_poll in range(120):
    final_state=json.loads((job_root/"training_status.json").read_text())
    if final_state["status"] in {"COMPLETED","FAILED"}:
        break
    time.sleep(30)
else:
    raise RuntimeError("Training is still running; no completed artifact is claimed")
if final_state["status"]!="COMPLETED" or final_state.get("validation_prediction_grids_checked")!=2:
    raise RuntimeError("Training or output geometry QA did not pass; inspect logs before export")
selected={}
for path in (job_root/"nnUNet_results").rglob("*"):
    if path.is_file() and (path.suffix in {".pth",".safetensors",".json",".txt",".csv"} or path.name=="progress.png"):
        selected[path.relative_to(job_root).as_posix()]=path
for name in ("experiment.json","training_status.json","training.log","train_pilot.py"):
    selected[name]=job_root/name
for name in ("nnUNetPlans.json","dataset_fingerprint.json","dataset.json","splits_final.json"):
    selected["preprocessing/"+name]=preprocessed/name
selected["environment.txt"]=RUN_ROOT/"environment-sourcefix.txt"
selected["training_bundle_manifest.json"]=SOURCE_BUNDLE/"training_bundle_manifest.json"
assert not any(name.endswith((".nii.gz",".dcm",".bmp",".npz")) for name in selected)
artifact_manifest={"experiment_id":final_state["experiment_id"],"status":"COMPLETED_TECHNICAL_RUN",
    "clinical_status":"NOT_VALIDATED","full_volume_benchmark_eligible":False,
    "files_sha256":{name:sha256_file(path) for name,path in selected.items()}}
manifest_path=job_root/"MODEL_ARTIFACT_MANIFEST.json"
manifest_path.write_text(json.dumps(artifact_manifest,indent=2))
selected[manifest_path.name]=manifest_path
archive_path=job_root/"CardioFatAI_Pilot20_20261107.zip"
if archive_path.exists():
    raise FileExistsError("Artifact archive already exists; verify and reuse it without overwriting")
with zipfile.ZipFile(archive_path,"x",compression=zipfile.ZIP_STORED) as archive:
    for name,path in sorted(selected.items()):
        archive.write(path,name)
with zipfile.ZipFile(archive_path) as archive:
    assert archive.testzip() is None
receipt={"archive":archive_path.name,"sha256":sha256_file(archive_path),"bytes":archive_path.stat().st_size,
    "experiment_id":final_state["experiment_id"],"validation_prediction_grids_checked":2,
    "contains_original_medical_images":False,"elapsed_seconds":final_state["elapsed_seconds"]}
(job_root/"ARTIFACT_TRANSFER_RECEIPT.json").write_text(json.dumps(receipt,indent=2))
print("ARTIFACT_READY",json.dumps(receipt))
from google.colab import files

files.download(str(archive_path))
