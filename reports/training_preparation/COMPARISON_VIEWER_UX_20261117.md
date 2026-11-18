# CT comparison, 3D display and case navigation — 2026-11-17

Status: IMPLEMENTED / SYNTHETICALLY TESTED. Interactive visual QA: BLOCKED.
Clinical status remains NOT_VALIDATED.

## Scope

Web frontend improvements requested by the user. Existing backend, DICOM/HU
pipeline, trained checkpoint, inference settings, masks, volume calculation,
annotation protocols and patient splits were retained. No framework, dependency
or model was added. Native Desktop is unchanged.

## Delivered

- **Original CT / CT + AI comparison:** two canvases use exactly the same cached
  CT PNG and render token. The left pane never receives a mask. The right pane
  shows only the selected completed AI mask in comparison mode, with visibility
  and opacity controls. No manual ROI/baseline layers are mixed into that mode.
- **Synchronized controls:** one slice/WL/zoom/pan state, physical in-plane aspect
  ratio, common fit scale, cursor-anchored Ctrl-wheel zoom, and navigation/probe
  gestures on either pane. Reference gestures cannot edit masks. Narrow layouts
  stack the two panes. 100% means fit-to-pane, not a calibrated native-pixel scale.
- **Manual editing preserved:** drawing tools open the explicit single-pane
  overlay/editor mode. Unsaved edits prevent switching back to comparison until
  saved. Original AI results are not overwritten.
- **Failure handling:** late old frames cannot replace the current view; failed
  PNG promises are evicted for retry. Mask failures display an explicit warning
  while retaining usable CT. Source CT failures clear old frames and flag the
  current slice as failed rather than leaving an older slice displayed.
  Right-drag W/L now preserves a valid starting level of zero instead of replacing
  it with the display default; this has a regression assertion.
- **3D presentation:** gradient background, directional light and highlight,
  separate CT-plane opacity, independent CT/mask visibility, physical mask-bound
  or full-CT camera fit, and orthographic LPS XY/XZ/YZ/oblique presets. Mesh
  coordinates and face budget are unchanged. No smoothing or anatomical repair
  was introduced. Static L/P/S text defines positive axes, not patient-orientation
  markers. This is predicted fat plus CT planes, not whole-heart segmentation.
- **Explicit reference-plane snapshot:** show the slice/WL used for 3D CT planes;
  changing 2D slice/WL shows a refresh notice. The refresh button rebuilds the
  preview without inference. It does not rebuild on every wheel event.
- **Case/series labels:** short opaque case code, local import timestamp, series
  count, `Bộ ảnh N`, slice count, dimensions and spacing; active case/series above
  the viewer; full opaque internal code in a tooltip. No raw DICOM description,
  filename, folder name or patient identifier is used. A case card represents an
  imported Study group, not a verified unique patient. Reimports can have new
  codes. Short codes are display labels; full IDs remain authoritative.

## Verification executed

| Check | Evidence / result |
|---|---|
| `.venv\Scripts\python.exe -m pytest -q` | 169 passed, 0 failed, 0 skipped; 24.83 s |
| Ruff: backend/cardiofat/tests/scripts/run_cardiofat.py | Passed |
| compileall: same Python scope | Passed |
| `node --check` app.js and scene3d.js | Passed |
| `node tests/test_comparison_viewer.cjs` | Passed; actual shipped app executed in synthetic DOM/API harness |
| `node tests/test_scene3d.cjs` | Passed; camera fitting/presets and immutable LPS mesh |
| `node tests/test_web_rendering.cjs` | Passed; existing editing/workflow/rendering regression groups |
| `node tests/test_web_workflow.cjs` | Passed; complete script startup and inference workflow doubles |
| Local API on isolated synthetic storage | 2 Study groups / 3 series; aligned 160×160 CT and mask PNGs; known HU probe 35; LPS scene with 3 planes |
| Geometry and original-grid volume | Same source grid and original-grid volume in scene/result metadata |
| Synthetic source MHA SHA-256 before/after API checks | Unchanged |
| Served HTML structure | Balanced tags verified |
| `git diff --check` | Passed; existing line-ending notices only |
| Native Web appearance and mouse gestures | BLOCKED by Computer Use URL-policy detection |
| Real-patient use and clinical accuracy | NOT_TESTED |
| Desktop | NOT_TESTED / unchanged |

Python emitted 51 third-party NumPy/scikit-image deprecation warnings. No warnings
were suppressed. The Node harness verifies logic and event wiring, not browser
layout, GPU shader compilation, visual quality or physical mouse behavior.

The new comparison harness checks shared source frames, no mask on the original
pane, exclusion of manual layers in AI comparison, in-plane aspect ratio, wheel
and keyboard navigation, cursor-anchored zoom, synchronized pan/WL, equivalent
backend voxel probes, read-only reference behavior, dirty-edit safeguards,
comparison toggle, stale-frame rejection, retry after PNG failures, stale 3D
reference notices, 3D control wiring and private display labels.

Browser inventory reported the browser host unavailable. Selecting the existing
Edge viewer then stopped Computer Use because the current URL could not be
determined confidently enough to enforce policy. No alternate browser/desktop
automation method was used to bypass that stop. Consequently new shader
appearance, controls under native input and responsive layouts need direct
visual review; none is marked PASS from source inspection alone.

The API fixture is explicitly SYNTHETIC: a geometric test mask, not a trained
prediction or reference EAT annotation. No segmentation accuracy was measured.
Technical API evidence: COMPARISON_VIEWER_API_QA_20261117.json. Synthetic images
and masks remain outside Git in private local QA storage.

## Files

Modified in this task:

- clients/web/index.html
- clients/web/assets/app.js
- clients/web/assets/app.css
- clients/web/assets/scene3d.js
- tests/test_scene3d.cjs
- README.md
- docs/architecture/VIEWER_ARCHITECTURE.md
- docs/architecture/SCENE3D_AND_PROGRESS.md
- docs/training/WEB_BUTTONS_QUICK_GUIDE.md

Added:

- tests/test_comparison_viewer.cjs
- reports/training_preparation/COMPARISON_VIEWER_API_QA_20261117.json
- this report

Pre-existing modifications, including untracked 3D files, were preserved and
extended. No commit or push. No original DICOM/BMP, Ground Truth, weights or
dataset split was modified. No patient data were read or sent externally.

## Manual acceptance still required

1. Ctrl+F5 on the existing local application; open an authorized series with a
   completed result. Confirm left CT is clean, right AI mask aligns, and both
   panes show the same anatomy while scrolling, zooming and panning.
2. Probe the same source voxel in both panes and verify identical HU/coordinates.
3. Check visibility/opacity and the one-pane editor without losing saved results.
4. Open 3D: test light/contrast, CT opacity, mask/CT fit, four views, rotation,
   zoom and reset. Change slice/WL, confirm the snapshot notice, then refresh.
5. Check case selection and responsive layout at the workstation's actual display
   scale. A qualified reviewer must assess anatomical correctness and whether
   these presentation settings are suitable for expert review. Visual usability
   approval does not establish model accuracy or clinical validation.
