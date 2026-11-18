# Phase 5.3B - Mouse and Keyboard Interaction

| Interaction | Implementation | Verification |
|---|---|---|
| Wheel up/down slice | One index per accepted wheel event, 80 ms guard, prevents page scroll in viewport | NOT_TESTED in browser |
| Arrow Up/Down, Home/End | Keyboard navigation when viewport is focused | NOT_TESTED in browser |
| Slice slider | Existing slider retained | API/state integration only; UI NOT_TESTED |
| Ctrl+wheel zoom at cursor | Zoom clamped 50?500%; preserves cursor image point through pan adjustment | NOT_TESTED in browser |
| Zoom buttons/slider/reset | Added buttons, percentage display and reset | NOT_TESTED in browser |
| Middle drag / Pan tool drag | Translates viewport without changing voxel data | NOT_TESTED in browser |
| Right drag W/L | Horizontal adjusts width; vertical adjusts level; render debounced | NOT_TESTED in browser |
| Probe | Click in probe tool calls source-volume HU API and shows voxel/LPS position | Existing API test PASS; UI NOT_TESTED |
| Brush/erase/polygon/undo/redo | Existing editing handlers retained | NOT_TESTED in browser during this phase |

## Manual verification checklist

On an isolated local backend with synthetic data only:

1. Import a folder containing extensionless Part 10 DICOM slices and at least one non-DICOM file; confirm received/valid/rejected counts.
2. Confirm one series auto-opens at first slice; test multiple series selection without concatenation.
3. Test wheel up/down, repeated trackpad deltas, Arrow keys, Home/End and slider endpoints.
4. Test Ctrl+wheel at image center and an off-center point; confirm the same image point remains under the pointer.
5. Test middle drag and Pan-tool left drag, then reset.
6. Test right drag horizontally/vertically and Reset W/L; confirm windowed rendering does not alter probe HU.
7. Select HU probe and click known synthetic pixel; compare HU and LPS values with fixture values.
8. Toggle ROI/baseline overlay, change opacity, and verify deliberate geometry mismatch returns a visible error.
9. Test brush/eraser/polygon, undo/redo and save/reload revision.
10. Repeat on supported Chromium/Edge versions and the Desktop client.

No items in this checklist are represented as visually passed in this report.
