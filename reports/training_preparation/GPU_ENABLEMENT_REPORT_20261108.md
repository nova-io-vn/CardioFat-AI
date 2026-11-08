# Local GPU enablement and timing verification

Status: IMPLEMENTED / SYNTHETICALLY VERIFIED; EXPERIMENTAL / NOT_VALIDATED. No training, model weights, data or patient split changed.

## Environment and installation

NVIDIA GeForce GTX 1650 Ti, 4 GB VRAM, driver 581.57; CUDA driver reports 13.0. Previous torch 2.15.0+cpu had no CUDA runtime. The official cu130 Windows index had no matching 2.15.0 wheel at inspection time, so the installation used torch 2.14.1+cu130 and matching torchvision 0.29.1+cu130, matching the torch version of the Colab training run. Existing Python 3.12 environment retained; only these two runtime packages were replaced. pip check passed. No driver/toolkit installation or weight download occurred.

CUDA availability, sm_75 binary support, GPU name and a real matrix multiplication kernel all passed. Sources checked directly: https://github.com/pytorch/pytorch/blob/main/RELEASE.md and https://download.pytorch.org/whl/cu130/torch/ . Requirements are recorded separately in requirements-gpu.txt; requirements.txt unchanged.

## Implementation

- cardiofat/inference/local_model.py: runtime device discovery, advertise CUDA only when torch.cuda.is_available(). CPU remains available.
- cardiofat/inference/nnunet.py: CUDA network patches with host-RAM accumulation to reduce VRAM demand; official preprocessing/restoration unchanged. No silent GPU-to-CPU inference success substitution.
- backend/app/inference_manager.py: measured model load, inference/quantification and worker processing durations persisted in result metadata.
- clients/web/index.html and assets/app.js: prefer CUDA where supported; display result device and processing duration. Old browser tabs/backend processes need refresh/restart.
- scripts/benchmark_local_inference.py: repeatable real-model benchmark that constructs synthetic CT only; refuses existing report overwrite and checks output grid.
- tests/test_nnunet_adapter.py, tests/test_inference.py and tests/test_web_rendering.cjs: device gating, host accumulation, finite output rejection and timing metadata/display regressions.
- docs/training/GPU_USAGE_GUIDE.md, local test guide, README, DATA_FLOW, DATA_DICTIONARY and the abstract under docs/VAMIM updated. The observed user relocation from VAMIN to VAMIM was preserved; unrelated staged/uncommitted work was not reset.

## Real GPU timings (synthetic data only)

48 slices, 512 by 512, spacing XYZ 0.3515625/0.3515625/3 mm, known synthetic intensities; frozen final checkpoint, original mirroring/Gaussian behavior preserved. GPU benchmark:

| Stage | Measured seconds |
| --- | ---: |
| Registry integrity checks + model loading | 36.6424 |
| First inference + quantification | 44.3324 |
| Reused-model inference + quantification | 39.5304 |
| Load + first inference combined | 80.9748 |

Peak CUDA allocated tensor memory: 1394.0 MiB; this is not total GPU memory including driver/context. Both output grids passed size/spacing/origin/direction checks. The two synthetic predictions had equal voxel-derived volumes; this is not an anatomical or clinical accuracy test. Evidence: GPU_SYNTHETIC_48_QA_20261108.json.

These timings exclude DICOM import, process startup, queue wait, persistence and browser rendering. Real CT spacing can produce different resampled dimensions and patch counts. No real-patient turnaround measurement was performed. Do not advertise 40 seconds for every new CT. Volume measurement follows prediction in the same validated pipeline; there is no second AI model required for volume.

## Integration and failure coverage

A real checkpoint CUDA job on synthetic 3 by 512 by 512 DICOM completed through FastAPI; its PNG overlay and export ZIP/mask geometry read-back checks are recorded in GPU_API_QA_20261108.json. The verification harness initially requested an export id key that the create endpoint does not return; it was corrected to use download_url and reused the existing completed job. This was a harness error, not a repaired application export defect.

A separate constant-intensity 3 by 32 by 32 synthetic fixture with anisotropic resampling produced nonfinite model output under CUDA. Output validation rejected it and persisted FAILED with sanitized metadata; it was not repaired or reported as a valid segmentation. Numerical root cause remains UNRESOLVED. A synthetic adapter regression verifies rejection of nonfinite restored probabilities. This degenerate fixture failure limits robustness claims; no claim is made that all arbitrary volumes are supported.

No interactive Web/Desktop visual verification was performed in this change. Native Desktop AI controls remain absent; Web is the integration surface. Clinical anatomy, full-reference volume error, external generalization and independent-test evaluation remain pending.

## Executed checks

- pytest -q: 144 passed, 0 failed, 0 skipped; 3 existing SimpleITK SWIG DeprecationWarnings, 24.65 seconds.
- pip check: no broken requirements.
- Ruff: all checks passed.
- compileall: exit 0.
- node --check and three Web functional regression groups: passed.
- git diff --check: exit 0, existing LF/CRLF notices only.

Original medical images were not read for this verification and were not modified. Only synthetic images were created in ignored derived storage. No commit or push.
