# Diastolic1 import diagnosis and fix — 2026-11-17

Status: IMPLEMENTED / VERIFIED FOR LOCAL IMPORT. Clinical validation: NOT_PERFORMED.

## Root cause and evidence

The owner authorized inspection of datasets/archive/Diastolic1 after import
failed. It contains 188 readable, single-frame CT DICOM instances in one valid
Study/Series group; dimensions 512×512×188 = **49,283,072 voxels**. Header-level
geometry validation returned no issues, duplicate SOP count was zero, and no
non-DICOM files were found. The old application budget was 25,000,000 voxels.

The failure was reproduced against the original running backend: HTTP 422,
`VOLUME_SIZE_LIMIT: 1`, zero imported files. It was a resource-limit rejection,
not evidence that these files failed geometry or decoding.

## Fix

- Increased the bounded default to **67,108,864 voxels** (256×512×512), retaining
  the explicit positive environment override and independent byte/file limits.
  This is a software resource budget, not a medical threshold. Available memory
  is still workload/machine dependent; increasing it further is not automatic.
- Exposed the budget as a `create_app` test/configuration parameter and passed
  it explicitly through the import route.
- Oversized-series diagnostics include actual count, configured count and
  instance count. No successful series plus a budget rejection returns HTTP
  413; mixed imports retain explicit HTTP 200 partial-import reporting.
- Added Vietnamese import feedback that distinguishes resource rejection from
  malformed UID, irregular spacing and non-DICOM files. No silent cropping,
  resizing, geometry repair, slice dropping or rescale change was introduced.
- Restarted only the idle root-launcher backend after verifying no pending or
  running AI job. Existing storage, worktree changes and models were retained.

## Actual local import verification

The corrected application at 127.0.0.1:8879 accepted **188/188 files**, zero
rejected, one series. Derived HU volume is in the application's private local
storage. No raw source DICOM/BMP was added to the repository or reports.

- Dimensions: 512×512×188.
- XYZ spacing: 0.48828125, 0.48828125, approximately 0.7 mm.
- Geometry status: VALIDATED_BY_PHASE1.
- HU status: RESCALE_APPLIED_ONCE_BY_PHASE1.
- Three source pixel/HU and physical-position spot checks passed against the API.
- Slice endpoint returned a valid 512×512 PNG.
- SHA-256, sizes and modification timestamps of all 188 source files matched
  before/after import. Source files were not modified.
- Import plus verification took 13.034 s in this run; this excludes inference
  and is not a general speed guarantee.

Only aggregate technical evidence is in DIASTOLIC1_IMPORT_QA_20261117.json.
Private opaque application references are stored outside Git in local import-QA
storage. Patient tags, raw UIDs, file names and images are absent from reports.

## Tests executed

- `pytest tests/test_import_volume_limits.py -q`: 5 passed, 22.86 s.
- Full `pytest -q`: **174 passed, 0 failed, 0 skipped**, 36.79 s; 51 existing
  NumPy/scikit-image deprecation warnings.
- New full-resolution regression imports 188 synthetic 512×512 DICOM files in
  reverse filename order and checks ordered HU/physical coordinates. No real
  medical data is used in tests.
- Other new tests verify explicit lower budgets, no output volume on rejection,
  mixed-series partial success and invalid nonpositive settings.
- Five Node scripts passed, including new import-feedback checks and existing
  comparison/3D/workflow regressions. JavaScript syntax check passed.
- Ruff, compileall and `git diff --check` passed (existing line-ending notices).

## Files

Modified: backend/app/settings.py, backend/app/main.py, backend/app/services.py,
clients/web/assets/app.js, README.md, docs/architecture/BACKEND_API_SPECIFICATION.md,
docs/data/DATA_DICTIONARY.md, docs/data/DATASET_DOCUMENTATION.md,
docs/training/WEB_BUTTONS_QUICK_GUIDE.md.

Added: tests/test_import_volume_limits.py, tests/test_import_feedback.cjs,
DIASTOLIC1_IMPORT_QA_20261117.json and this report.

## Limits and next action

AI segmentation was **not run** on this case. Import success does not verify
anatomical coverage, acquisition phase, expert reference masks, EAT measurement
accuracy, dataset rights or compatibility/generalization of the experimental
pilot model. A folder named Diastolic1 does not establish those facts.
No training, threshold selection, model change, dependency installation,
external upload, commit or push occurred. No original data or Ground Truth was
modified. Interactive browser/clinical review was not performed for this fix.

Refresh the Web page and study list, then select the newly imported 188-slice
series. The dataset remains available for local inspection; it was not assigned
to any training/validation/test split.
