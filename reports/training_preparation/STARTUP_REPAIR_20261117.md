# Local startup and runtime repair — 2026-11-17

Status: IMPLEMENTED / SYNTHETICALLY TESTED. Clinical status: NOT_VALIDATED.

## Findings and fixes

1. **VERIFIED:** `.venv` was absent. PyCharm referenced that missing environment.
   Available global interpreters had CPU-only torch or lacked backend packages.
   Recreated `.venv` using installed Python 3.12.5. No global interpreter, driver,
   CUDA Toolkit, model weights or source medical files were changed.
2. **IMPLEMENTED:** `start_cardiofat.bat` selects `.venv`, works independently of
   the caller's directory and preserves startup errors. `run_cardiofat.py`
   starts Uvicorn using the backend's package name, avoiding direct-script
   relative-import errors. It binds only to 127.0.0.1, opens the browser after
   health succeeds, reuses a healthy instance and rejects a foreign occupied
   port. No installation, data import or inference happens automatically.
3. **FAILED then FIXED:** actual checkpoint CUDA inference with upstream autocast
   returned all-NaN probabilities on three synthetic inputs, including the
   previously successful 3×512×512 DICOM fixture. Validation rejected them. CPU
   returned valid output. Disabling autocast inside network forward and using
   float32 returned valid CUDA output. This isolates a precision-path issue;
   exact lower-level driver/kernel cause is **NOT DETERMINED**.
   The production adapter now explicitly uses float32 network patches, preserves
   upstream Gaussian accumulation, tiling and inverse transforms, and records
   precision in model configuration. No NaNs are repaired or silently accepted;
   no automatic device fallback occurs.

## Restored environment

- Python 3.12.5, torch 2.14.1+cu130, torchvision 0.29.1+cu130.
- NVIDIA GeForce GTX 1650 Ti, 4096 MiB; CUDA matrix multiplication passed.
- nnunetv2 2.8.1 from exact revision
  `4d545737e61fffe3399bcca83501e853b8cdec1a`; PEP 610 provenance checked.
- dynamic-network-architectures 0.4.4; timm 1.0.22.
- FastAPI 0.163.1, Uvicorn 0.54.0, SimpleITK 2.5.7, pydicom 3.0.2,
  NumPy 2.5.4, SciPy 1.18.1, scikit-image 0.26.0.
- pytest 9.2.0, Ruff 0.17.5; `pip check`: no broken requirements.
- Installed from requirements-gpu.txt, then minimal requirements-app.txt,
  requirements-nnunet.txt, pytest/Ruff/httpx. Research-wide requirements.txt is
  unchanged. nnU-Net pulls required transitive dependencies; no weights were
  downloaded and no training was run.

## Verification

| Check | Actual result |
|---|---|
| `.venv\Scripts\python.exe -m pytest -q` | 169 passed, 0 failed, 0 skipped; 21.70 s |
| Ruff: backend, cardiofat, tests, scripts, run_cardiofat.py | Passed |
| compileall: backend, cardiofat, tests, scripts, launcher | Passed |
| JavaScript syntax: app.js and scene3d.js | Passed |
| Node test_web_rendering.cjs, test_web_workflow.cjs, test_scene3d.cjs | Passed |
| `pip check` | Passed |
| `git diff --check` | Passed; existing line-ending conversion notices |
| `run_cardiofat.py --check` | Passed with project interpreter |
| Actual `start_cardiofat.bat --no-browser` | Passed; listening at 127.0.0.1:8879 |
| Live health / Web page | Expected local-only health; Web HTTP 200 |
| Live registry | EXPERIMENTAL pilot registered; CPU/CUDA available |
| Repeated batch launch | Reused healthy server; exit 0; default launch invoked browser |
| Actual repaired checkpoint, synthetic CT, CPU and CUDA | Completed; same voxel counts; HU and physical grid preserved |
| Interactive Web tools and Desktop | NOT_TESTED in this repair |
| Real-patient inference / clinical accuracy | NOT_TESTED |

51 warnings in the final pytest run are third-party scikit-image deprecations
for NumPy 2.5 shape assignment. They are not suppressed. Actual checkpoint
loading also emits a torch.jit deprecation warning.

The real CUDA production-adapter check used 3×512×512 synthetic DICOM-derived HU,
XYZ spacing 0.3515625/0.3515625/3 mm. Registration/loading plus inference and
quantification took 17.4176 s. It produced 63,924 voxels, 23.7022888 mL, with
finite probabilities. These are **synthetic software-test outputs, not EAT
accuracy evidence or a turnaround guarantee**. CPU took 29.4438 s and produced
the same voxel count. Full mask identity between CPU/CUDA was not asserted.
No new accuracy metrics were calculated. Private evidence/scripts are under
`%LOCALAPPDATA%\CardioFatAI\startup-qa-20261117`.

## Files in this repair

Added: run_cardiofat.py, start_cardiofat.bat, requirements-app.txt,
tests/test_launcher.py, this report.

Modified: cardiofat/inference/nnunet.py, cardiofat/inference/local_model.py,
tests/test_nnunet_adapter.py, README.md,
docs/training/LOCAL_APPLICATION_TEST_GUIDE.md,
docs/training/GPU_USAGE_GUIDE.md, docs/research/MODEL_CARD.md.

Pre-existing worktree changes were preserved. Original data and Ground Truth
were not modified; no patient data were processed. No checkpoint, dataset split,
abstract results, clinical rules or external data transfers changed.
No commit or push.

## Use

Double-click `start_cardiofat.bat`, or run `.\start_cardiofat.bat` from the root.
Keep its terminal open; Ctrl+C stops it. If a foreign service occupies the port,
run `.\start_cardiofat.bat --port 8880`. For PyCharm choose
`.venv\Scripts\python.exe` and run root `run_cardiofat.py`.
