# ruff: noqa: F821
# Notebook-cell template: named inputs come from preceding authorized cells, not a standalone CLI.
# Owner-approved 20-epoch pilot; no default 1000-epoch job or holdout training.
import json
import os
import subprocess
import sys

verify_development_bundle(raw_target,EXPECTED_MANIFEST_SHA256)
assert sha256_file(preprocessed/"splits_final.json")==sha256_file(split_source)
assert torch.cuda.is_available()
job_root=RUN_ROOT/"experiments"/"EXP-NNUNET2DPILOT-20261107-001"
if job_root.exists():
    raise FileExistsError("Pilot run already exists; inspect status rather than starting a duplicate")
job_root.mkdir(parents=True)
experiment_config={'experiment_id': 'EXP-NNUNET2DPILOT-20261107-001', 'status': 'PLANNED', 'owner': 'PROJECT_OWNER', 'owner_decision': '20_EPOCHS_MONITOR_AND_SAVE_CHECKPOINT', 'dataset_version': 'visual-lab-full-partial-v2', 'ground_truth_version': 'vl-mixed-and-missing-ignore-v2', 'split_version': 'vl-partial-patient-split-v2', 'seed': 20261107, 'dataset_name': 'Dataset502_CardioFatPartialV2', 'trainer': 'nnUNetTrainer_20epochs', 'epochs': 20, 'fold': 0, 'configuration': '2d', 'nnunet_source_commit': '4d545737e61fffe3399bcca83501e853b8cdec1a', 'pretrained_weights': None, 'torch_compile': False, 'augmentation_workers': 2, 'clinical_status': 'NOT_VALIDATED', 'full_volume_reference_eligible': False, 'split_sha256': '805b068feb0755952e87ef1dcc3baea685014bc03a11616ca879aa38b068e251', 'bundle_manifest_sha256': '05b1c51df9e837e372abbe9485ac034a3273cf164671057daaf8c906c11eaca0', 'measured_results': None, 'training_environment': {'python': '3.13.16', 'torch': '2.14.1+cu130', 'gpu': 'Tesla T4', 'vram_gib': 14.56317138671875}}
(job_root/"experiment.json").write_text(json.dumps(experiment_config,indent=2))
runner_source='import os, sys, json, time, random, hashlib, traceback\nfrom pathlib import Path\nfrom datetime import datetime, timezone\nimport numpy as np\nimport torch\nROOT=Path(__file__).resolve().parent\nSTATE=ROOT/"training_status.json"\ndef now(): return datetime.now(timezone.utc).isoformat()\ndef record(payload):\n    temporary=STATE.with_suffix(".tmp")\n    temporary.write_text(json.dumps(payload,indent=2))\n    temporary.replace(STATE)\ndef main():\n    state=json.loads((ROOT/"experiment.json").read_text())\n    state.update(status="RUNNING",started_at=now(),pid=os.getpid())\n    record(state)\n    start=time.monotonic()\n    try:\n        assert torch.cuda.is_available()\n        random.seed(20261107);np.random.seed(20261107)\n        torch.manual_seed(20261107);torch.cuda.manual_seed_all(20261107)\n        torch.set_num_threads(2)\n        print("AUTHORIZED_20_EPOCH_PILOT_STARTED",flush=True)\n        sys.argv=["nnUNetv2_train","502","2d","0","-tr","nnUNetTrainer_20epochs","-device","cuda"]\n        from nnunetv2.run.run_training import run_training_entry\n        run_training_entry()\n        finals=list(Path(os.environ["nnUNet_results"]).rglob("checkpoint_final.*"))\n        if not finals: raise RuntimeError("Training returned without final checkpoint")\n        import SimpleITK as sitk\n        split=json.loads((Path(os.environ["nnUNet_preprocessed"])/"Dataset502_CardioFatPartialV2/splits_final.json").read_text())\n        validation=finals[0].parent/"validation"\n        checked=0\n        for case in split[0]["val"]:\n            original=sitk.ReadImage(str(Path(os.environ["nnUNet_raw"])/"Dataset502_CardioFatPartialV2/imagesTr"/(case+"_0000.nii.gz")))\n            prediction=sitk.ReadImage(str(validation/(case+".nii.gz")))\n            assert original.GetSize()==prediction.GetSize()\n            for getter in ("GetSpacing","GetOrigin","GetDirection"):\n                assert np.allclose(getattr(original,getter)(),getattr(prediction,getter)(),atol=1e-4,rtol=0)\n            assert np.isin(sitk.GetArrayViewFromImage(prediction),[0,1]).all()\n            checked+=1\n        state.update(status="COMPLETED",validation_prediction_grids_checked=checked,\n            checkpoint_sha256={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in finals})\n    except BaseException as exc:\n        state.update(status="FAILED",error_type=type(exc).__name__)\n        traceback.print_exc()\n        raise\n    finally:\n        state.update(updated_at=now(),elapsed_seconds=time.monotonic()-start)\n        record(state)\nif __name__=="__main__":main()\n'
(job_root/"train_pilot.py").write_text(runner_source)
job_env=os.environ.copy()
job_env.update(nnUNet_results=str(job_root/"nnUNet_results"),nnUNet_compile="false",nnUNet_n_proc_DA="2",OMP_NUM_THREADS="2",PYTHONHASHSEED="20261107")
(job_root/"nnUNet_results").mkdir()
with (job_root/"training.log").open("xb") as log:
    job_process=subprocess.Popen([sys.executable,"-u",str(job_root/"train_pilot.py")],stdout=log,stderr=subprocess.STDOUT,env=job_env,start_new_session=True)
(job_root/"job_pid.json").write_text(json.dumps({"pid":job_process.pid}))
print("20_EPOCH_PILOT_LAUNCHED",job_process.pid)
print("Status file:",str(job_root/"training_status.json"))
print("The job is not complete yet. Inspect training.log and checkpoints; no clinical metric is implied.")
