# DICOM and geometry

VERIFIED by synthetic tests: study/series grouping, physical ordering independent of filenames, per-slice slope/intercept once, pixel spacing axis conversion, duplicate positions, irregular spacing and unsupported multiframe rejection. pydicom pixel_array supplies stored values; rescale is applied by the loader, not viewer/inference.

P1 fixed: equal projected slice spacing did not rule out lateral slice-origin displacement. The orthogonal grid dropped that displacement. Validation now rejects UNSUPPORTED_IN_PLANE_SHIFT rather than shifting or resampling. A supplied empty validation report no longer bypasses validation. Regression test modifies only generated synthetic slices.

Missing-slice detection is heuristic: uniform missing intervals cannot establish completeness without external acquisition evidence. Gantry tilt/sheared grids are refused, not corrected. Compressed transfer syntax coverage is NOT_TESTED across all codecs. Single-slice spacing still relies on explicit SpacingBetweenSlices and is not independent acquisition verification. No real dataset completeness claims.
