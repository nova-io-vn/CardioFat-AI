# Local application test guide

## Easy startup (2026-11-17)

Double-click `start_cardiofat.bat`, or from PowerShell in the project folder:

```powershell
.\start_cardiofat.bat
```

It selects the project's `.venv`, binds to `127.0.0.1:8879`, and opens the Web
viewer only after the backend is healthy. Keep its terminal open. Use Ctrl+C to
stop. Repeated launches reuse an existing healthy server. A busy port belonging
to another application is reported, without stopping that application; use
`.\start_cardiofat.bat --port 8880` if needed. `--no-browser` suppresses automatic
browser opening; `--check` checks application dependency discovery only.

In PyCharm use `.venv\Scripts\python.exe` and run root `run_cardiofat.py`.
Running `backend/app/main.py` as a standalone script does not establish its Python
package context and can fail on relative imports. Module-based Uvicorn remains
supported as shown below.

If `.venv` is missing, restore it using installed Python 3.12 (not Python 3.13):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt
```

The minimal runtime supports the viewer and image-processing backend. For the
existing authorized local nnU-Net checkpoint, install the optional runtime using
`requirements-gpu.txt` followed by `requirements-nnunet.txt`, as documented in
the GPU guide. Installation is a setup step, not performed by the launcher.
The research-wide `requirements.txt` is preserved. Model files and private model
configuration must still be present; a working viewer alone does not verify AI.

Updated 2026-11-08: the GPU instructions and manual checks are maintained in [GPU_USAGE_GUIDE.md](GPU_USAGE_GUIDE.md). This replaces the earlier CPU-only guide, whose Vietnamese text was damaged by shell encoding.

Fresh backend health and registration checks passed after model relocation. The real checkpoint has completed CPU and CUDA synthetic inference checks. Interactive Web/Desktop AI visual QA and independent-test/clinical validation remain pending.

Start from the repository root:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8879
```

Open http://127.0.0.1:8879, choose a permitted DICOM folder, import and select a geometry-valid series. Select the pilot model and CUDA when available, then Run AI segmentation. Review overlays slice by slice, inspect predicted-mask volume and export the result. Use synthetic fixtures first. Do not infer clinical accuracy from successful execution.

Manual acceptance must record PASS / FAIL / NOT_TESTED for import, slice navigation, W/L, HU probe, zoom/pan, AI status, overlay alignment and export read-back. Existing API and unit tests are separate evidence. Never tune on the independent test cases.
