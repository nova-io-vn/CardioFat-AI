# Phase 4.1 Web and Desktop visual QA

**Date:** 2026-11-07  
**Scope:** Synthetic data only; no real DICOM/BMP dataset was opened.  
**Conclusion:** The Web landing page and study/series browser were visually
rendered in Microsoft Edge headless at 1600 × 1200. Interactive Web viewer
and Desktop visual behavior remain unverified because native UI automation
was unavailable. No client UI criterion is promoted to PASS based only on API
tests or compilation.

## Web client

| Criterion | Result | Evidence / limitation |
|---|---|---|
| Dashboard / landing layout | PASS | Edge headless screenshot showed the rendered application shell, toolbar, review panel, and connected local API indicator. Evidence: [synthetic screenshot](PHASE4_1_dashboard_synthetic.png). |
| Study/Series browser | PASS | Screenshot showed one synthetic study and one 3-slice 2×2×3 CT series returned by the local API. |
| Web static assets / local API health | PASS | Screenshot rendered `http://127.0.0.1:8765/`; synthetic study data loaded. |
| CT slice rendering | NOT_TESTED | Screenshot remained on the initial page; no UI click automation was available to select the series. |
| Slice navigation | NOT_TESTED | Requires interactive browser input. |
| Window/Level | NOT_TESTED | Requires interactive browser input and selected series. |
| HU probe and physical coordinates | NOT_TESTED | API probe is covered separately; mouse-to-voxel interaction was not performed in the Web UI. |
| Zoom/Pan | NOT_TESTED | Requires interactive browser input. |
| ROI / baseline overlays | NOT_TESTED | API mask persistence was tested, but overlay rendering was not viewed on a loaded slice. |
| Brush/Eraser/Polygon | NOT_TESTED | Requires interactive canvas input. |
| Undo/Redo and revision controls | NOT_TESTED | Requires interactive canvas input. |
| Review workflow and export controls | NOT_TESTED | API workflow/export was exercised, but the controls were not operated in-browser. |

The Windows Computer Use integration failed on `sky.list_apps()` with
`Computer Use native pipe is unavailable: failed to connect native pipe: The
system cannot find the file specified (os error 2)`. The prescribed recovery
(retry, reset runtime, reinitialize, retry) produced the same error. The
headless Edge screenshot verifies rendering of the landing view only; it does
not verify interactive behavior. No automated browser driver was installed.

## Desktop client

| Criterion | Result | Evidence / limitation |
|---|---|---|
| Desktop startup | BLOCKED | Cannot inspect or operate the Tk window because the native UI automation pipe is unavailable. Python compilation is not treated as UI evidence. |
| Backend startup from Desktop | BLOCKED | The desktop Start Local API button was not operated. Backend was started separately for Web visual rendering. |
| API connection indicator | BLOCKED | Desktop window could not be visually inspected. |
| Viewer rendering / slice navigation | BLOCKED | No Desktop window interaction was possible. |
| Window/Level / Zoom/Pan | BLOCKED | No Desktop window interaction was possible. |
| Mouse-to-voxel conversion | NOT_TESTED (UI) | Pure coordinate unit tests pass, but no real Tk pointer interaction was observed. |
| Brush/Eraser/Polygon / Undo/Redo | BLOCKED | No Desktop window interaction was possible. |
| Save/reload / review / export | BLOCKED | API contract tests pass; no Desktop controls were operated. |

## Manual follow-up checklist

Use only a disposable synthetic CT series. Start the API on loopback and
import the synthetic DICOM fixture. Then, in Web and Desktop:

1. Select the series; verify the expected axial slice, dimensions, spacing,
   origin/direction status, and ordered slice index.
2. Change Window Level/Width; probe a known pixel and compare HU and physical
   LPS coordinates to the synthetic fixture.
3. Zoom and pan, then draw, erase, and polygon-edit a mask; verify voxel
   locations against the image grid.
4. Undo/redo, save, reload, and inspect revision history.
5. Toggle ROI/baseline overlays; create an explicit-parameter experimental
   baseline and verify the original remains accessible after edits.
6. Accept/reject/request revision, export, and reopen the exported `.mha`
   with a geometry-aware reader; confirm `NOT_VALIDATED` remains visible.

Record the browser/OS/display scale and attach screenshots with synthetic
content only. Do not use patient data for this checklist.
