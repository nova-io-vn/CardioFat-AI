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
