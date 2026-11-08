# Model bundle cleanup ? 2026-11-08

User-requested cleanup scope: CardioFatAI_Pilot20_20261107 in the repository root. This directory contains the exported model plus relocated application/derived medical data; it is not just a checkpoint directory.

## Completed

- Verified all 19 canonical manifest-covered files by SHA-256.
- Compared the 20 duplicate artifact files (including the manifest) against the canonical root bundle, byte hashes identical.
- Verified the duplicate training ZIP SHA-256, CRC and every member against retained files.
- Removed only those 21 verified redundant files, reclaiming 1,484,199,188 bytes (about 1.48 GB / 1.38 GiB).
- Retained both final and best checkpoint, plans, label definition, fingerprints, frozen splits, experiment/config/environment, training code/logs, validation summary, checksum manifest and provenance.
- Retained all medical/derived data, existing images, application database and private QA/synthetic fixtures. No medical files or masks were deleted or modified. Empty duplicate directories may remain.
- Repaired relocated model registration: artifact_root now points to the canonical root bundle; local active registration and the retained secondary registration were updated. Backend restart is needed if it already loaded the old registration.
- Added an explicit whole-directory .gitignore rule. No bundle file is Git-tracked. Created private KEEP_FILES_README.md explaining inference, fine-tuning, provenance and data retention.

## Verification

After removal, full canonical artifact verification succeeded and registry_from_config registered cardiofat-eat-pilot20. Synthetic regression test results and git checks are recorded below after execution. No new training or inference on real patients, no dependency install, no commit/push. Model remains EXPERIMENTAL / NOT_VALIDATED.

No model behavior, architecture, training data or split changed; VAMIN abstract does not require scientific result changes for this storage cleanup. Existing ignored private clinical/derived data remain sensitive and must not be distributed with the source repository.

Executed: .venv\Scripts\python.exe -m pytest tests/test_nnunet_adapter.py -q — 8 passed, 0 failed, 0 skipped (3 SWIG deprecation warnings). git check-ignore confirmed the bundle exclusion. git diff --check exited 0 (LF/CRLF notices only).
