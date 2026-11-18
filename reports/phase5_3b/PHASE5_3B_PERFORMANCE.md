# Phase 5.3B - Performance Notes

## Implemented

- DICOM is loaded into a derived volume once per import, not once per UI slice event.
- Repository reads cache up to two recently used SimpleITK images. This bounds entry count but not memory in bytes; two near-limit volumes could still consume substantial RAM.
- Web rendered base PNGs and mask overlays use separate bounded caches (96 entries each) and are cleared on series changes.
- W/L backend rendering is debounced during right-drag; wheel and slider request only the selected slice and mask slice.
- Upload progress reports bytes sent; subsequent series validation/loading is reported as a separate state.

## Not measured

No throughput, latency, memory profile, or perceived interaction smoothness benchmark was run. Synthetic API tests establish correctness for their small fixture, not workstation performance. Importing 44?60 instances passed deterministic integration coverage, but no timed threshold is claimed.

## Risks

- Cache bounds are by object count, not volume size. A future memory budget should be specified and measured.
- API slice routes load through the local repository cache and generate PNG on demand. Pixel planes are not pre-rendered at import.
- A user may select many irrelevant files; count and byte caps protect server staging, but folder traversal time/client memory was not stress tested.
- Desktop upload remains synchronous and can block its UI during large imports.
