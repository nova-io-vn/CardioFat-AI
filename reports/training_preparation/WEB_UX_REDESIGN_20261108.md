# Web UX and button workflow redesign — 2026-11-08

## Implemented

- Four-stage import/series/AI/result workflow with next-action guidance.
- CT-centered workspace, separate AI/result card, backend-derived volume and processing-time readout.
- Advanced ROI/baseline/editor/review controls collapsed by default; existing features and IDs preserved.
- Shared control gating for missing series/model, import, series loading, saving, dirty edits and pending/running jobs.
- Duplicate AI submission protection, pending-job retention after connection failure and a series-scoped Refresh results action.
- Save/ROI/baseline submission locks; selected series indication; late series-load response protection.
- Completed-only AI export, old measurement clearing on failed/absent results, persistent error feedback and review-state reset when changing manual objects.
- Responsive CSS adjusted after observing the initial 1024px layout put AI controls below the viewport. Final CSS keeps AI beside CT on desktop widths above 800px; smaller layouts stack.

## Files

clients/web/index.html; clients/web/assets/app.css; clients/web/assets/app.js; tests/test_web_rendering.cjs; new tests/test_web_workflow.cjs; docs/training/WEB_BUTTONS_QUICK_GUIDE.md; docs/architecture/VIEWER_ARCHITECTURE.md; README.md; VAMIM abstract maintenance note; this report.

## Verification

- Python suite: 144 passed, 0 failed, 0 skipped, 3 existing SWIG warnings, 23.18 seconds. No Python processing code changed in this task.
- node --check app.js: passed.
- test_web_rendering.cjs: five functional groups passed: eligibility/timing, busy/dirty/result gates, overlay compositing, edit-target protection, and actual series-opening path with experimental/unavailable/disabled models.
- test_web_workflow.cjs: entire shipped app script booted against shipped HTML IDs and a synthetic DOM/API; verified startup, no duplicate AI POST on repeated click, completed result/volume/export, failed result with cleared measurement/preserved error, and dirty-edit gating. No images or patient data used.
- Initial/empty Web workspace: visually checked in native Chrome at ~1024px width. Model and CUDA detected, controls shown, Run AI disabled until a series opens. No medical image displayed or captured.
- Final responsive CSS adjustment, import via browser, AI click/overlay, ROI drawing/save, mouse behavior, mobile layout and Desktop GUI: NOT_TESTED visually in this task. Computer Use stopped because it could not determine the Chrome URL confidently enough to enforce policy; no further UI input was attempted.
- Ruff, compileall and git diff --check: passed (existing LF/CRLF notices only).

## Safety and limitations

No original medical data read/modified for the redesign. Only synthetic fixture files were prepared for planned UI QA in private local storage; they were not uploaded through the browser after automation stopped. No new dependency, framework, model weight, preprocessing, geometry, volume formula, split or protocol change. No training, commit or push. Unrelated staged/worktree changes preserved. Clinical status remains NOT_VALIDATED. Visual QA beyond the observed initial screen remains required; automated JavaScript assertions are not a clinical or visual validation claim.
