# Predicted fat 3D preview and AI progress

Implemented 2026-11-08. EXPERIMENTAL / NOT_VALIDATED.

## Scope and geometry

The Web viewer displays the selected completed AI binary mask as a surface, alongside three source CT reference planes. This is not a whole-heart segmentation or a diagnostic CT volume renderer. No heart model, weights or dependencies were added.

`cardiofat.visualization.scene3d.build_scene` validates mask dimensions, spacing, origin and direction using the existing quantification service before creating the preview. Marching-cubes vertices use cropped/padded ZYX indices; the crop offset and padding are reversed, axes converted to XYZ, then mapped with `origin + direction @ (index * spacing)` to LPS millimetres. Normal vectors account for anisotropic spacing and direction. CT planes use the same transform and server-side HU windowing; no second slope/intercept is applied.

A bounded preview uses at most 150,000 fat triangles. Steps 1, 2, 4 or 8 may coarsen the surface, with an explicit warning that small components can disappear. CT reference planes sample up to 64 points per axis and are for orientation only. Display approximation never modifies stored CT, mask, geometry or measurements. Volume always uses the original binary mask and physical voxel volume, not the mesh. Empty masks have no surface. Invalid geometry/unsupported previews fail explicitly; 2D review remains available.

`clients/web/assets/scene3d.js` renders locally using native WebGL, with orbit, wheel zoom, reset, visibility and opacity controls. No CDN, external service or CSP weakening is required. GPU buffers are released when clearing/changing results. This release adds 3D to the Web client only; Desktop 3D is not implemented.

## Progress contract

Inference metadata contains `progress`: stage, percent, completed_units, total_units, unit, basis and is_eta. Percent is a weighted workflow indicator, not elapsed-time percentage or an ETA.

| Stage | Percent |
| --- | --- |
| QUEUED | 0 |
| READING_CT | 1 |
| LOADING_MODEL | 3 |
| PREPROCESSING | 10 |
| PREDICTING | 10 + floor(80 * completed patches / total patches) |
| RESTORING_GEOMETRY | 92 |
| QUANTIFYING | 95 |
| SAVING | 98 |
| COMPLETED | 100 |

The pinned nnU-Net adapter reports actual completed sliding-window tiles through its predictor hooks, synchronizing CUDA before counting completed work. This integration currently supports the existing fold-0 predictor. Hook compatibility must be rechecked before changing nnU-Net versions or enabling ensembles. Persistence throttles intermediate updates while retaining stage changes and final completion. The mask is saved before COMPLETED/100 is exposed. Failures retain the last recorded progress and FAILED status; callbacks are removed even on failure. Historical running jobs without progress use an indeterminate indicator.

## Use and verification

### 2026-11-17 display update

The WebGL preview now has a gradient background, two directional lighting
contributions and a restrained surface highlight. This affects appearance only;
there is no smoothing, vertex deformation, resampling or mask modification.
Mask opacity defaults to 95%; CT-plane opacity is independently adjustable
(default 18%). Camera fitting can focus on the physical mask bounds or the full
CT bounds. The default mask fit may put parts of CT reference planes outside the
frame; use **Toàn bộ CT** for full context. Empty masks fall back to CT bounds.
Quick orthographic LPS-plane views (XY, XZ, YZ) and an oblique view rotate the
camera only. The static L/P/S key explains positive physical axes; it is not a
patient-orientation marker or a moving compass.

The header records which slice and W/L generated the CT reference planes. A
changed 2D slice/WL is explicitly marked as needing refresh. **Cập nhật theo lát
CT đang xem** rebuilds the display from the current slice and W/L, without running
inference. Automatic rebuilding on every wheel event is intentionally avoided.
Volume remains the original-grid backend measurement, never a mesh measurement.

Node tests verify physical mesh immutability, camera fitting, LPS presets,
opacity/visibility control wiring and stale-reference notices. The synthetic API
returned aligned CT/mask images and LPS scene data without changing source file
hashes. Interactive browser QA for this display revision is BLOCKED by the
Computer Use URL-policy check, so shader appearance and native mouse behavior
are NOT_VISUALLY_VERIFIED. The historical visual check below applies only to the
earlier revision.

Restart the backend after updating Python files; refresh Chrome with Ctrl+F5. Open a series and completed AI result, then click **Xem m? 3D + CT tham chi?u**. Drag to rotate, wheel to zoom, toggle the CT planes or fat, and reset the view. The CT planes use the selected slice and W/L at the time the scene is requested; click the button again to refresh those reference settings.

Synthetic tests cover rotated/reflected LPS directions, anisotropic spacing, physical alignment, invalid inputs, empty masks, original-mask volume, progress callbacks, API scoping and failure cleanup. Native Chrome visual QA on synthetic CT verified rendering, orbit, zoom, CT visibility and reset. No real-patient 3D accuracy or clinical validation is claimed. Opacity and fat visibility are implemented but were not separately verified interactively in this session.
