# Viewer architecture

**Status:** Basic axial viewer implemented for Web and Desktop clients.  
**Verification:** API and synthetic geometry tests only; no real CT visual
review has been performed.

## Shared source of truth

Both clients request a display PNG for a selected `z` index and Window
Level/Width from the local API. Slice order is the order returned by the
Phase 1 physical-position loader. The image dimensions and geometry come from
the API's stored SimpleITK volume. The frontend never receives DICOM metadata
or computes HU conversion or volume.

The backend maps probe indices `(x,y,z)` to HU and physical LPS coordinates.
The web Canvas maps screen coordinates through its displayed bounding box to
voxel coordinates. The Tk Canvas accounts for scroll offset, zoom, and
in-plane pixel-spacing aspect ratio. Both send only voxel coordinates for HU
probe and mask editing; the backend validates bounds and geometry.

## Display processing

For display only:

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
