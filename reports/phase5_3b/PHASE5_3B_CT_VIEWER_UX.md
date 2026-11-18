# Phase 5.3B - CT Viewer UX

## Implemented

- Axial viewport is taller and centered; physical in-plane pixel aspect ratio remains based on backend PixelSpacing.
- Slice slider remains available; wheel and Arrow Up/Down navigate one physical-order slice per accepted event; Home/End jump to bounds. The viewport prevents page scrolling while wheel navigation is active.
- Ctrl+wheel zooms, with toolbar zoom range 50?500%, plus/minus buttons, and percentage label. Reset view clears zoom and pan.
- Middle-button drag pans regardless of selected tool; left drag pans in Pan mode.
- Right-button drag adjusts W/L using HU-rendered server PNGs. Reset W/L restores the viewer?s existing -500/1500 initial values.
- HU probe still queries the backend source HU volume, not a windowed canvas; it reports voxel and LPS coordinates.
- Selecting a series opens slice 1 in physically sorted order. One valid imported series auto-opens; multiple valid series remain selectable in the series browser.
- Baseline/ROI mask PNG rendering now rejects a dimension/spacing/origin/direction mismatch with HTTP 409 rather than drawing an unvalidated overlay.
- Base and overlay PNG promises use bounded 96-entry browser caches. Local derived SimpleITK images use a bounded two-image LRU cache to avoid rereading the full volume on each slice/probe request.

## Verification status

- Static JavaScript parse: PASS (`node --check`).
- Backend synthetic API and geometry tests: PASS.
- Visual layout, wheel, Ctrl-wheel, pan, right-drag W/L, HU probe, slider and overlay display: NOT_TESTED interactively. The Windows computer-use native pipe was unavailable; installed Playwright/Puppeteer fallback was not available.
- No clinical or real-DICOM visual verification was performed.

## Known UX gaps

- Orientation markers are not rendered. Physical LPS coordinates are available via probe, but a workstation-style edge orientation compass remains future work.
- No true pixel probe hover readout; probe is click/tool based.
- W/L gestures request server renders after an 80 ms debounce. Perceived smoothness was not visually measured.
- Trackpad event cadence and browser-specific folder UI behavior remain unverified.
