# Run AI disabled after series opening

Status: FIXED / functional JavaScript regression VERIFIED; GUI visual verification NOT_TESTED.

Root cause: refreshModels and the model selector accepted runnable EXPERIMENTAL models, but loadSeries retained an AVAILABLE-only condition. Auto-opening a newly imported series therefore disabled Run AI for the registered experimental pilot. This was a frontend state defect, not evidence that the selected DICOM series was unsuitable.

Fix: loadSeries now uses the existing modelCanRun predicate consistently. Missing/unrunnable/disabled models remain blocked. Status text explains whether a CT series or model selection is required. Import panel now shows the four-step sequence; dropping a folder only selects files, the user must click Import folder.

Live read-only checks: backend health OK; one registered EXPERIMENTAL runnable model with CPU/CUDA, one imported study/series. The specifically requested source folder contained 41 DICOM files in one UID-valid series; existing header/geometry validation returned no issues. No pixel decoding or clinical suitability assessment was performed for this source inspection. No original file was written or uploaded externally. No source folder name, UID or patient identity is included here.

Verification: node --check passed. node tests/test_web_rendering.cjs passed all four functional groups, including actual loadSeries execution against synthetic API/DOM doubles for EXPERIMENTAL runnable, AVAILABLE runnable, EXPERIMENTAL unavailable and DISABLED models. Ruff and git diff --check passed. The live server serves the patched app.js. Python tests were not rerun for this JavaScript-only fix; the prior full run was 144 passed. No real-patient AI inference or browser visual verification is claimed.

Files: clients/web/assets/app.js, clients/web/index.html, tests/test_web_rendering.cjs, docs/training/WEB_BUTTONS_QUICK_GUIDE.md and this report. Existing worktree/staged changes preserved. No commit or push.
