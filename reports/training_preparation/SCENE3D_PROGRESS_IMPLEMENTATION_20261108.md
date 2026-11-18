# 3D fat preview and AI progress implementation report

Date: 2026-11-08. Scope approved by owner: predicted fat 3D plus CT reference, without a whole-heart mask.

## Delivered

- Geometry-validated fat surface and three CT reference planes in source LPS millimetres.
- Local WebGL preview, orbit/zoom/reset, independent layer visibility and fat opacity.
- Persisted stage/patch progress, percentage and actual completed/total patch counts. This is weighted workflow completion, not time remaining.
- Result panel with original-mask volume, voxel count, voxel volume, dimensions, spacing, model/version, device and pending-review status.
- Scene requests scoped to the selected completed inference and source series. Stale scene requests are discarded after source/result changes.

## Evidence

VERIFIED: `pytest -q`: 154 passed, 0 failed, 0 skipped; 54 upstream deprecation warnings (SWIG and scikit-image with NumPy 2.5), 23.15 seconds. These are software tests, not patient accuracy measurements.

VERIFIED: real experimental pilot checkpoint on CUDA, synthetic 3x512x512 CT only. Polling observed patch counts 0/3, 1/3, 2/3, 3/3, percentages 10, 36, 63, 90, then geometry restoration 92, quantification 95, persisted completion 100. The scene contained 94,192 mesh triangles and three CT planes. Original-grid measurement was preserved. See `SCENE3D_PROGRESS_GPU_QA_20261108.json`. A short job may finish some stages between polls.

VERIFIED by native Chrome interaction at isolated loopback port 8883: synthetic scene visible, drag orbit, wheel zoom, CT planes off, and reset. These checks used synthetic data; no patient image was captured for this report.

NOT_TESTED interactively: opacity slider, fat-visibility toggle, mobile/touch, WebGL context loss, very large patient CT performance, Desktop 3D. Unit/Node tests do not substitute for these checks.

## Files

Created: cardiofat/inference/progress.py; cardiofat/visualization/__init__.py; cardiofat/visualization/scene3d.py; clients/web/assets/scene3d.js; tests/test_scene3d_progress.py; tests/test_scene3d.cjs; docs/architecture/SCENE3D_AND_PROGRESS.md; this report; synthetic GPU QA JSON.

Modified: backend/app/main.py, inference_manager.py, repository.py; cardiofat/inference/nnunet.py, pipeline.py; clients/web/index.html, assets/app.js, assets/app.css; tests/test_web_workflow.cjs; README.md; API, viewer and data dictionary documentation; Web/GPU usage guides; VAMIM Markdown abstract. Existing uncommitted Word abstract and its temporary lock file are preserved.

## Limits and data safety

No whole-heart mask or heart reconstruction. Coarse preview can omit small components; inspect original 2D masks. CT planes are sampled display references. Quantification does not use surface volume. Model remains EXPERIMENTAL / PENDING REVIEW / NOT_VALIDATED. No training, weights download, package installation, original-data changes, commit or push. Medical correctness of predicted anatomical boundaries still requires expert review and independent evaluation.

Restart the user's backend to load the new Python endpoint and refresh Chrome. The isolated synthetic QA server does not update an already running user backend.

## Final verification commands

- `.venv\Scripts\python.exe -m pytest -q`: 154 passed, 0 failed, 0 skipped; 54 upstream warnings.
- `.venv\Scripts\python.exe -m ruff check .`: passed.
- `.venv\Scripts\python.exe -m compileall -q cardiofat backend clients/desktop scripts tests`: passed.
- `node --check` for every `clients/web/assets/*.js`: passed.
- `node tests/test_scene3d.cjs`: passed.
- `node tests/test_web_rendering.cjs`: passed (five reported checks).
- `node tests/test_web_workflow.cjs`: passed, including percentage display and pending-scene invalidation.
- `git diff --check`: passed; Git only reported existing LF-to-CRLF normalization notices.

Acceptance: software implementation and synthetic verification complete within Web fat-3D/CT-reference scope. Clinical validity, whole-heart reconstruction and Desktop 3D are not claimed. Original medical data, annotations, weights and dataset split were unchanged. No external patient-data service was used.
