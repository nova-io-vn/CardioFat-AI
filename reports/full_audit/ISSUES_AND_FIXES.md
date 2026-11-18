# Issues and fixes

| ID | Priority | Root cause | Change | Regression/evidence | Status |
|---|---|---|---|---|---|
| A01 | P1 | Only slice normal projections checked; lateral displacement discarded | Reject in-plane origin drift in DICOM validator | test_lateral_slice_shift_is_rejected_even_with_supplied_valid_report | VERIFIED fixed |
| A02 | P1 | Nonzero count accepted arbitrary mask values | Require scalar binary mask before measurement | four invalid-label/nonfinite regression cases | VERIFIED fixed |
| A03 | P1 defense | Caller report could bypass current file validation | Revalidate at load boundary | supplied empty report regression | VERIFIED fixed |
| A05 | P2 | GUI acceptance lacks fresh interaction evidence | No code shortcut | manual visual QA required | NOT_TESTED |
| A06 | P2 | No pre-parser whole-request resource budget | Service limits only | adversarial load not performed | Open |
| A07 | P2 | Inference metadata lacks enforced anatomical task type | Keep real registry empty | no production model approved | Open |

Changes are targeted; no original data or model behavior was repaired by automatic resizing/resampling. No P0 found in reviewed scope; this is not an exhaustive absence claim.

Additional corrections: direct-loader missing/duplicate SOP UID gate (two regressions); edited Web mask compositing (functional Node regression); stale async overlays/mask loads rejected; hidden CSS and disabled-state fixes; Desktop folder action exposure, palette and initial slice aligned. Full native interaction acceptance remains open.
