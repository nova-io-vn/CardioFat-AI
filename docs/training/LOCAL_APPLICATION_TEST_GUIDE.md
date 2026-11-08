# Local application test guide

Updated 2026-11-08: the GPU instructions and manual checks are maintained in [GPU_USAGE_GUIDE.md](GPU_USAGE_GUIDE.md). This replaces the earlier CPU-only guide, whose Vietnamese text was damaged by shell encoding.

Fresh backend health and registration checks passed after model relocation. The real checkpoint has completed CPU and CUDA synthetic inference checks. Interactive Web/Desktop AI visual QA and independent-test/clinical validation remain pending.

Start from the repository root:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8879
```

Open http://127.0.0.1:8879, choose a permitted DICOM folder, import and select a geometry-valid series. Select the pilot model and CUDA when available, then Run AI segmentation. Review overlays slice by slice, inspect predicted-mask volume and export the result. Use synthetic fixtures first. Do not infer clinical accuracy from successful execution.

Manual acceptance must record PASS / FAIL / NOT_TESTED for import, slice navigation, W/L, HU probe, zoom/pan, AI status, overlay alignment and export read-back. Existing API and unit tests are separate evidence. Never tune on the independent test cases.
