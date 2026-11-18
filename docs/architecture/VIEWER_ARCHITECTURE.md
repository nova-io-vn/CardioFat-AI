# Viewer architecture

**Status:** Basic axial viewer implemented for Web and Desktop clients.  
**Verification:** API and synthetic geometry tests only; no real CT visual
review has been performed.

## Shared source of truth

Fullscreen update (2026-11-18): the explicit toolbar button uses the native
Fullscreen API on the document root so report dialogs remain accessible. The
entry button is inside the result CT viewport and stops pointer propagation to
avoid accidental painting/probing. An active-only CSS class isolates one CT
viewport, hides reference/3D/result/sidebar panels and keeps compact editing
tools above the image, with slice/HU readouts below. The previous view mode is
not mutated, so exit restores the original layout;
existing ResizeObservers recalculate canvas display sizes. CT values, masks,
zoom state and geometry are not modified. The fullscreenchange event restores
labels/styles after native Escape. Unsupported or denied requests show guidance.
Synthetic controller tests cover enter/exit/Escape events and API failures;
native browser fullscreen rendering remains NOT_TESTED for this update.

Both clients request a display PNG for a selected `z` index and Window
Level/Width from the local API. Slice order is the order returned by the
Phase 1 physical-position loader. The image dimensions and geometry come from
the API's stored SimpleITK volume. The frontend never receives DICOM metadata
or computes HU conversion or volume.

The backend maps probe indices `(x,y,z)` to HU and physical LPS coordinates.

Update 2026-11-18: the probe tool reads on pointer hover in both 2D canvases
as well as click. It reuses the source-HU endpoint and zoom/pan/aspect-aware
coordinate conversion. A 60 ms debounce, image bounds checks, pointer-leave
cancellation and generation/series/slice guards discard stale readings. It never
reads the windowed PNG or edits masks. Synthetic JavaScript integration checks
cover returned HU, debouncing, slice changes, bounds, leave cancellation and mask
preservation. Native hover interaction has not been visually verified in this update.
The web Canvas maps screen coordinates through its displayed bounding box to
voxel coordinates. The Tk Canvas accounts for scroll offset, zoom, and
in-plane pixel-spacing aspect ratio. Both send only voxel coordinates for HU
probe and mask editing; the backend validates bounds and geometry.

## Display processing

For display only:

User-selected display default (2026-11-18): Window Level **50 HU**, Window
Width **350 HU**, shared by Web startup/Reset W/L, Desktop startup and API/3D
display defaults. This is a viewing preset, not a fat segmentation threshold,
clinical protocol or modification of the stored HU or measurement mask.

```text
low  = window_level - window_width / 2
high = window_level + window_width / 2
display = clamp((HU - low) / (high - low), 0, 1) * 255
```

`MONOCHROME1` display is inverted. The stored HU volume remains unchanged.
This simple linear window is not a complete implementation of DICOM VOI LUT
or all modality presentation behavior.

ROI and segmentation masks are requested as independent transparent PNG
layers, so the clients can toggle them and control opacity. When editing, the
active slice is held in a client-side bitmask until saved. The saved geometry
is always taken from the backend series; screen coordinates are never treated
as physical coordinates.

## Viewer/editor interactions

- Axial slice navigation and ordered slice index.
- Window Level/Width controls and reset.
- Zoom with physical aspect ratio and pan using the scrollable canvas.
- HU probe returns HU, voxel index and physical LPS point from the backend.
- Brush and eraser operate on voxel coordinates; brush radius is in voxels.
- Polygon add/remove is evaluated in the slice's voxel plane.
- Undo/Redo operates on the current unsaved slice edit; saving creates a new
  server revision and resets workflow status to draft.
- CT image and volume geometry are immutable during annotation.

## Limitations

No oblique MPR, 3D rendering, DICOM VOI LUT, calibration measurement,
crosshair synchronization, contour smoothing preview, interpolated slice
editing, or clinical viewer qualification is included. Web rendering uses a
custom Canvas and Desktop uses Tk/Pillow; visual equivalence on all display
scales has not been established. A local UI smoke check could not be completed
because the environment's Windows Computer Use native pipe was unavailable;
API behavior, frontend syntax, and Desktop coordinate mapping were tested
separately.

## Web workflow layout update (2026-11-08)

The Web prototype now groups import, series selection, inference and result/export as four steps with a next-action hint. Axial CT is the main work area; AI controls and backend measurements form a separate result panel. ROI/baseline editing and workflow review are retained in a collapsed advanced section, explicitly scoped away from AI result review. No framework, backend API, HU processing, model, mask geometry or volume formula changed.

workflowAvailability and syncWorkflow own action availability. They gate on selected series/model, import/load/save state, dirty edits and active jobs. Pending/running jobs block duplicate submissions; completed results alone can be exported. Errors and absent results clear prior displayed measurements. Series loading has a response token to reject late responses from an older selection. Refresh results queries only the current series, preserves the selected run where possible and avoids discarding manual edits. Model errors do not leave a stale runnable catalog. Manual saves/ROI creation/baseline submissions lock conflicting controls until completion.

Visual evidence: native Chrome initial/empty workspace checked at approximately 1024px width, model and CUDA detected, initial Run AI disabled correctly. A narrow-screen layout issue was observed and CSS adjusted afterward. That final responsive adjustment and interactive import/AI/ROI flows were not visually rechecked because Computer Use stopped on URL-policy detection. JavaScript synthetic DOM/API regression coverage is separate evidence, not a substitute for full visual QA. See reports/training_preparation/WEB_UX_REDESIGN_20261108.md.

## Web 3D preview update (2026-11-08)

The previous absence of 3D rendering is superseded for the Web client by a bounded native-WebGL predicted-fat surface plus CT reference planes. Desktop 3D remains unavailable. See SCENE3D_AND_PROGRESS.md for LPS mapping, display coarsening, tested controls and limitations. This does not introduce a heart segmentation engine or change original-grid measurements.

## Synchronized comparison update (2026-11-17)

Web defaults to two panes: original CT on the left, CT plus the selected completed
AI mask on the right. Both consume the exact same cached display PNG under the
same render token. Only the result canvas receives the AI layer. Manual ROI and
baseline layers are excluded from comparison mode. Choosing a drawing tool opens
the explicit single-pane editing mode; unsaved edits prevent hiding that view until saved.
Reference-pane gestures support navigation, pan, W/L and backend HU probing,
never mask editing. Pixel coordinates for either pane use its own rendered bounds.

One Z index, W/L pair, zoom and pan state drives both panes. Fit-to-pane sizing
uses the smaller available viewport and the physical in-plane spacing ratio.
100% zoom means fit-to-pane, not native display-pixel scale or a measurement
calibration. Ctrl-wheel keeps the source voxel under the cursor fixed. Resizing
both panes preserves a common display scale. On narrow screens they stack while
remaining synchronized. Failed images are evicted from cache for retry; failures
are visible in the comparison header. A late older frame cannot overwrite the
current slice. No HU, source geometry, mask data or volume logic changed.

Study cards show `Ca CT` plus eight trailing characters of an opaque internal
identifier, import time and series count. Full internal codes are available in
the title tooltip. Series show `Bộ ảnh N`, slice count, image dimensions and
spacing; the active case/series is repeated above the viewer. These are display
labels for imported Study groups, not a patient registry or patient grouping.
Import time is not the acquisition time. Re-importing can create a different
internal case code; authoritative API references remain the full opaque IDs.

Verification: four Node regression scripts, the full synthetic Python suite and
local synthetic API checks passed. Interactive browser visual verification was
BLOCKED by Computer Use URL-policy detection; new shader appearance, responsive
layout and new browser interactions have not been visually approved. Existing
historical screenshots do not verify this revision. Native Desktop is unchanged.
