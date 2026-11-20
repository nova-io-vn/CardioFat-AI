# Local application test guide

## Start the application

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
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The requirements include the application and pinned inference adapter. Install
the optional CUDA wheels as documented in the GPU guide. The launcher expects
dependencies to be installed before startup. Register an authorized checkpoint
before running AI segmentation.

Use [the GPU guide](GPU_USAGE_GUIDE.md) for dependency setup and [the storage guide](../data/STORAGE_AND_BACKUP.md) to register a local model.

Start from the repository root:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8879
```

Open http://127.0.0.1:8879, choose a permitted DICOM folder, import and select a geometry-valid series. Select the registered model and CUDA when available, then run AI segmentation. Review overlays slice by slice, inspect predicted-mask volume and export the result. Use synthetic fixtures first. Validation against expert references is a separate evaluation.

Manual acceptance must record PASS / FAIL / NOT_TESTED for import, slice navigation, W/L, HU probe, zoom/pan, AI status, overlay alignment and export read-back. Existing API and unit tests are separate evidence. Never tune on the independent test cases.
