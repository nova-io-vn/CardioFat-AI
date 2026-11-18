# Local measurement report drafting — 2026-11-18

Status: IMPLEMENTED / SYNTHETICALLY TESTED. Native browser verification BLOCKED.
Clinical status: NOT_VALIDATED. This is software reporting, not diagnosis.

## Implemented

- Deterministic, versioned local narrative with six sections: scope, physical
  measurement, mask comparison, HU characteristics, technical QC and limitations.
- Backend physical measurement is authoritative; the report does not accept a
  user-supplied volume or apply HU rescale again. ROI is distinct from EAT.
- Selected-mask HU mean/population standard deviation/min/max/count are reported
  only for validated Phase-1 HU volumes. Empty masks have no HU statistics.
- Immediate-source differences and traceable original-AI differences are labelled
  mask differences, never reference accuracy or changes in patient health.
- User checklist/notes are plain text, bounded, unauthenticated observations.
  CHECKED does not alter UNVERIFIED / NOT_VALIDATED status. No health assessment,
  threshold-based risk score, diagnosis, treatment suggestion or Ground Truth
  designation is generated.
- Preview seals notes and measurements with the existing expiring HMAC token.
  A changed mask/checklist/note requires another preview and acknowledgement.
- Save creates a new immutable mask/report snapshot. Saved reports reopen
  read-only by revision; the original AI remains unchanged.
- A direct “Soạn báo cáo đo lường từ AI” action opens a copy of the selected
  completed inference and previews the report; it does not save automatically.
- No API key, external LLM service, new package, network upload, database switch,
  training, model/weight change or experiment metric change.

## Changed files for this increment

New: `backend/app/reporting.py`, this report and
`LOCAL_REPORT_DRAFTING_QA_20261118.json`.

Updated: `backend/app/workbench.py`, `clients/web/index.html`,
`clients/web/assets/review-workspace.js`, `clients/web/assets/app.css`,
`tests/test_workbench.py`, `tests/test_review_workspace.cjs`, `README.md`,
`docs/data/REVIEW_DATA_MODEL.md`, `docs/data/DATA_DICTIONARY.md`,
`docs/architecture/BACKEND_API_SPECIFICATION.md`,
`docs/architecture/DATA_FLOW.md`, `docs/training/WEB_BUTTONS_QUICK_GUIDE.md`.
All other pre-existing uncommitted changes were retained. No commit/push.

## Verification evidence

| Check | Result |
|---|---|
| `.venv\Scripts\python.exe -m pytest -q` | 192 passed, 0 failed, 0 skipped; 52 third-party NumPy/scikit-image deprecation warnings; 34.07 seconds |
| Workbench targeted tests | 18 passed, including 8 additional reporting scenarios/parameterized cases |
| Seven JavaScript suites | PASS: fullscreen, comparison viewer, review workspace, workflow, rendering, scene3d, import feedback |
| `node --check` app.js/review-workspace.js/fullscreen.js | PASS |
| Ruff on reporting.py/workbench.py/test_workbench.py | PASS |
| `python -m compileall -q backend cardiofat clients/desktop` | PASS |
| `git diff --check` | PASS; existing line-ending notices only |
| Real local Uvicorn synthetic preview/save/history read-back | PASS; evidence JSON beside this report |
| Main backend after restart | Health OK; updated assets and reporting schema checked; no patient inference performed |
| Native Chrome report visual review | BLOCKED: Computer Use could not determine current browser URL confidently enough to enforce policy; no browser actions continued |
| Patient-data / clinical report validation | NOT_TESTED; not claimed |

Synthetic HTTP fixture: 64×64×16, spacing 0.8×1.1×2.5 mm, 6,920 selected voxels,
15.224 mL, uniform selected-voxel HU −90 (std 0). These are deliberately generated
software-test values, not patient findings or performance metrics. Original AI
file SHA-256 before/after matched. Preview did not persist a report; explicit save
and exact history read-back succeeded. Synthetic QA server was stopped afterward.

Regression tests cover source HU statistics, original-AI traceability, immutable
notes/revisions, changed-note token rejection, forged-status/oversized-field
rejection, empty masks/zero denominators, local-only report execution, frontend
textContent rendering, stale preview invalidation, note reload and read-only
saved report behavior.

## Safety and remaining limits

- Original DICOM/BMP, annotations, patient splits, checkpoint and model metrics
  were not changed. No patient images were read/processed for this feature.
- Notes can contain sensitive information if an operator enters it. The UI
  warns against identifiers, but this is not an automatic PHI-redaction system.
  Free-text notes are persisted locally, never added to logs or sent to an API.
- No authenticated reviewer identity or clinical approval is established.
- Native modal/layout/accessibility and fullscreen reporting need manual review.
  Synthetic DOM tests are not native-browser evidence. Desktop has no new report
  authoring UI in this increment.
- No new medical export format, image-attachment exporter or OpenAI integration
  was added. Existing exports keep their previous scope. Saved workbench reports
  can be viewed in the Web client; existing historical reports without a narrative
  are not silently regenerated.
- Geometry matching does not prove anatomical correctness, full EAT coverage or
  validity of model output. HU statistics do not independently establish EAT.
- A qualified expert must approve protocol/anatomical coverage and review masks;
  independent complete-reference volume evaluation remains necessary before any
  clinical accuracy or risk interpretation claims.

Stop after this reporting increment. Optional future API drafting requires a
separate reviewed payload/transfer policy; it is not needed to use this feature.
