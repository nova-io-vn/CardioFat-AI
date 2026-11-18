# Web, desktop and API

VERIFIED: actual in-process FastAPI requests with synthetic DICOM, extensionless batch import, multiple series, independent import workspaces, physical HU probe, window rendering, ROI edits/revisions, baseline, review state machine, overlay grid mismatch refusal, ZIP/MHA export read-back. See tests/test_api.py and tests/test_phase4_1_integration.py.

NOT_TESTED: live Web wheel/keyboard/slider, zoom/pan anchoring, right-drag W/L, rendered HU probe, brush/eraser/polygon interaction, Undo/Redo, Desktop startup and all visual cross-client save/reload scenarios. Static JavaScript syntax and coordinate unit tests are not visual evidence. Earlier Phase 4.1 screenshots are historical evidence only, not newly reproduced.

Both clients consume the same API; native desktop is restricted to loopback URLs by source inspection. TestClient does not verify real socket binding, proxy configuration or real browser behavior. Complete those manual scenarios before claiming workstation readiness.

## Follow-up update

See [FOLLOWUP_PHASE_REVIEW.md](FOLLOWUP_PHASE_REVIEW.md) for subsequent authorization, patient-data technical sampling, live GUI subset checks, additional corrections and the latest 100-test result. Earlier scope statements above describe the initial audit stage.
