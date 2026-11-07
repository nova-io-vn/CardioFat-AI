# Follow-up review from Phase 1

This report supersedes the initial audit scope where explicitly stated. User confirmed ownership of docs/VAMIN and authorized read-only local patient-data sampling. No clinical approval was inferred from that authorization.

## Completed work

- Read original Word submission template in docs/VAMIN without changing it. Wrote CARDIOFAT_AI_ABSTRACT_DRAFT.md in English, proposed Track 3. Author details and declarations left pending. The template conflicts on summary length; used the stricter 50-word limit. The abstract reports software tests, not clinical accuracy.
- Phase 1 direct-loader validation now independently rejects missing/duplicate SOP UIDs, including callers bypassing discovery. Earlier lateral-shift and stale-report corrections retained. Synthetic regression suite now totals 100 tests.
- Web edited overlay now alpha-composites over CT instead of replacing CT background via putImageData. Added a functional Node canvas-double regression. After awaited overlays, stale render generations are rejected; stale mask loads are discarded when slice/series/object selection changes.
- Fixed CSS hidden-state override: initial import message no longer covers an already loaded CT image. Disabled buttons now visibly appear disabled. Readout wraps instead of forcing horizontal text overflow.
- Desktop folder import function was implemented but inaccessible in the UI. Added Choose CT folder, retained file import. Applied a dark palette matching Web and changed initial slice to zero to match Web. This does not establish complete feature parity.

## Phase-by-phase evidence and remaining work

| Phase | Verified evidence in this review | Remaining work |
|---|---|---|
| 1 DICOM | 100-test suite includes HU, ordering, geometry, UID regressions; three authorized series load | all compressed codecs, enhanced multiframe support, acquisition completeness, clinical suitability |
| 2 Dataset | Fresh discovery: nine UID groups/380 instances, 498 invalid-UID issues; 12 BMP samples | reliable DICOM/BMP mapping and label semantics, annotation provenance and licensing |
| 3 ROI/baseline | synthetic ROI geometry/crop/volume tests; binary measurement gate | expert ROI definition, HU policy, clinical accuracy |
| 4 Viewer/review | live Web and Tkinter startup, local API connection, synthetic CT rendering; API revisions/export read-back | complete brush/eraser/polygon, Undo/Redo and cross-client visual review sequences |
| 5.1-5.3A annotation | synthetic QA/agreement/patient-token split/readiness tests | authorized expert reference masks and independent identity linkage |
| 5.3B UX | synthetic 44-slice batch imported through live HTTP; folder button exposed | browser folder-picker/drag-drop visual flow, Desktop wheel/right-drag W/L feature parity, full keyboard/pan/zoom/probe validation |
| 5.4 inference | mock pipeline/patch/background tests; registry remains empty | enforce anatomical task semantics, real licensed checkpoint and preprocessing validation |
| 5.5 protocol | draft/checklist/decision log exist | expert sign-off; no clinical rule approved |

## Authorized image samples

See AUTHORIZED_IMAGE_SAMPLE_QA.json for anonymous technical aggregates. Full-folder DICOM header discovery was read-only; pixel reconstruction sampled three valid groups (43, 42, 45 instances; 130 total). All three loaded with 512 by 512 pixels, 3 mm z spacing; in-plane spacing was 0.3515625 mm for two groups and 0.306640625 mm for one. Converted values were finite. This does not establish HU calibration against a phantom or correct acquisition labeling.

Three files in each BMP category were sampled: 12 total. All decoded at 512 by 512. FatImages was grayscale; GroundTruth-like samples were RGB, not verified binary reference masks. Reported unique counts in JSON count scalar channel values, not unique RGB colors or semantic classes. No mask decoder/mapping was inferred. Original sample file SHA-256 was identical before/after. No source DICOM/BMP was rewritten, copied into Git or uploaded. No patient images/screenshots/UIDs/names are in the reports.

Technical readability is VERIFIED for the sampled images only. Clinical image quality, anatomical completeness, suitability for EAT, ground-truth validity and expert review remain REQUIRES_EXPERT_CONFIRMATION. Deterministic first-group/first-file sampling is not statistically representative.

## Actual visual checks

Web: real Edge showed connected local API, selected 44-slice synthetic series, rendered an anisotropic synthetic CT. The hidden-message CSS correction was visually verified after refresh. No available model message and disabled AI action were visible.

Desktop: real Tkinter window launched; changing backend to port 8765 and connecting succeeded. Study tree populated and selecting its series rendered the same synthetic phantom. The default-slice zero change was made after the displayed Desktop instance started; its revised startup behavior is NOT_TESTED visually.

Native automation produced inconsistent focus/coordinate results for follow-up wheel/keyboard inputs. Therefore wheel, keyboard, Ctrl-wheel, pan, right-drag W/L, HU probe, brush, polygon, Undo/Redo and cross-client mask visual alignment remain NOT_TESTED to acceptance level. API and unit tests are not substituted for these visual criteria. The browser DOM host was unavailable; native automation was used for the verified subset.

## Required professional decisions

A radiologist/cardiac imaging expert must confirm anatomical boundary/visible pericardial contour, superior/inferior extent, acquisition eligibility, contrast/HU policy, partial-volume and uncertain voxel handling, artifact/coverage disposition and annotation review/adjudication. The data custodian must establish use rights, patient linkage tokens, retention and permissions. Authors must approve abstract track, author order, affiliations, ethics/consent applicability, conflicts/funding and submission claims. No declaration was accepted on their behalf.

## Verification

Latest pytest: 100 passed, zero failed/skipped; three SWIG deprecation warnings. Node functional edited-overlay regression passed. Ruff, compileall, JavaScript syntax and whitespace checks repeated before delivery. Clinical validation and real-model performance NOT_TESTED. No training/download/install performed.
