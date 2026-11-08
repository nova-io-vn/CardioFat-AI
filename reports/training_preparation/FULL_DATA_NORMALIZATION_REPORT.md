> Historical normalization checkpoint. Subsequent explicit owner approval froze a 6/2/2 partial-label research split and Dataset502; see COLAB_PREPARATION_REPORT.md. No training has run.

# Full dataset normalization and recovery

Date: 2026-11-07. Status: TECHNICAL_NORMALIZATION_VERIFIED; LABEL_RECOVERY_PARTIAL; TRAINING_NOT_STARTED.

## Scope and verified results

The owner authorized read-only original-data access and verified integer translation on separate derivatives. No original DICOM or BMP was rewritten. All medical derivatives, local overlays, grouping keys and private source maps are outside Git, under the application local derived storage.

| Category | Current files | Treatment |
|---|---:|---|
| Dicom-Originals | 878 | Technical copies and HU volumes for all 20 source groups |
| FatImages | 926 BMP | Content witnesses for correspondence; not HU inputs |
| GroundTruth-CombinedRange | 849 BMP | Conservative color decoding after correspondence verification |
| GroundTruth-HigherRange | 849 BMP | Inventoried; not independently decoded as training labels in this recovery |
| GroundTruth-FatRange | 844 BMP | Inventoried; not independently decoded as training labels in this recovery |

All 878 derived technical DICOM instances pass grouping and geometry validation in 20 series. Twenty HU volumes were saved and read back with identical voxel values and physical geometry. Original DICOM SHA-256 checks after processing agree with the 878 pre-copy hashes. BMP access was read-only; no pre-run whole-BMP hash baseline was captured, so a full before/after BMP hash comparison is NOT_TESTED.

The original 498 malformed-UID instances remain malformed in the original dataset. Their derived copies use new valid internal UIDs. Grouping preserves source PatientID/Study/Series tuples; raw identifiers remain private. All source folders have internally consistent nonempty PatientIDs, and the 20 source groups have distinct source PatientIDs. This is source-derived identity evidence, not independent patient identity adjudication. These copies are research intermediates, not repaired clinical originals, and do not imply that original UID defects disappeared.

| Result | Verified count |
|---|---:|
| Technical CT groups / slices | 20 / 878 |
| Groups with some verified annotation correspondence | 10 |
| CT slices within those 10 groups | 419 |
| Slices with verified annotation correspondence | 391 |
| Entirely ignored slices within those 10 groups | 28 |
| Other CT groups awaiting correspondence | 10 / 459 slices |
| New official split / model training / cloud uploads | None |

Per-case counts and geometry read-back results are in [FULL_DATA_NORMALIZATION_QA.json](FULL_DATA_NORMALIZATION_QA.json). Opaque case numbers are specific to this derivative revision; do not match cases between revisions by case number alone.

## What normalization does

1. `cardiofat/dataset/technical_dicom.py` creates new private technical copies, HMAC-based internal identity references and a private source hash map. Raw stored PixelData, decoded pixels, HU parameters and geometry tags are verified unchanged. Relative source directory structure prevents output filename collisions. No original is overwritten.
2. `scripts/export_technical_hu_volumes.py` reuses Phase 1 discovery and loader, converts stored pixels to HU once, exports clean MHA volumes and verifies exact voxel and physical-grid read-back. No HU normalization, spatial resampling, smoothing or geometry repair is applied.
3. `scripts/normalize_visual_lab_all.py` searches image content, not filename order. Coarse correlation proposes candidate translations; acceptance requires a unique full-resolution support peak, preservation of every nonzero source pixel and exact independent HU-rendered intensity agreement. A constant case translation is only accepted per slice after content rechecking.
4. Pure-red/pure-green annotation intensities must independently match a uniquely identified FatImages plane. Duplicate annotation files are tracked by their full content hash; identical binary mask shape alone is not a duplicate instance.
5. Masks and CT share size, spacing, origin and direction. No rotation, affine registration, interpolation, resizing or clipping of labeled support was applied.

The `[-200,-30]` range and linear grayscale rendering in correspondence code reproduce the source visualization for pixel checking. They are not a newly approved EAT clinical threshold, are not used to regenerate an anatomical reference and never change CT HU.

## Partial-label policy v2

- 0: background according to the source encoding within a verified covered annotation plane.
- 1: pure-red source EAT label, with owner-reported physician acceptance.
- 2: ignore, including red-bearing mixed colors, unverified entire slices and CT pixels outside the translated source bitmap footprint.

Unknown pixels are never converted into negative labels. Ignore is not an anatomical class. The old four-case Dataset501 pilot is **SUPERSEDED FOR TRAINING**: its missing translated footprint coverage was not explicitly ignored. No model was trained on it. Preserve its artifacts for provenance but do not reuse its split or labels for this new revision.

The current 10 cases are candidates for partial-label feasibility research, not dense full-volume references. Saving the masks and mathematical alignment checks do not establish anatomical correctness, acquisition suitability, complete EAT coverage, clinical validity or redistribution permission. Partial foreground volume is not total EAT volume; no full-volume accuracy or generalizability result is reported.

## Further recovery performed

For all ten unresolved groups, every available FatImages frame in the same source folder was tested against all slices using coarse-guided candidate search and exact full-resolution acceptance. Failure means no candidate was verified by that method, not proof that correspondence is impossible.

Additional read-only diagnostics examined:

- Full-resolution translation proposals for the first available FatImages plane against all slices in its source group.
- The first three FatImages planes per unresolved group against all 878 CT slices across all 20 groups: no exact verified hits in this probe search.
- Seven nonidentity right-angle rotation/reflection variants of the first FatImages plane within each unresolved group: no exact verified candidate. These transforms were not applied to saved data.
- Direct pure-color intensity witnesses from first/middle/last available annotations in each of the three GroundTruth categories (nine probes per unresolved group): no exact candidate in its source CT group. This is a correspondence probe, not acceptance of all three categories as equivalent EAT references.
- Middle-frame support alignment and HU/grayscale linear fits: none established an exact mapping. A previous exploratory subpixel fit also failed verification. No fitted intensity or registration correction was applied.

These are bounded diagnostics, not exhaustive searches over all affine/deformable transforms or every possible cross-folder image pair. The remaining causes are UNKNOWN. Do not lower the matching standard, assign unlabeled slices as negatives or manufacture new masks merely to increase case count.

## Source and clinical decisions still required

Obtain the source image-to-annotation manifest or original image/mask export with its transform/crop convention for the ten unresolved groups and 28 unmatched slices. The owner reports physician acceptance of the annotations; that does not supply a digital mapping or mixed-boundary inclusion rule. Expert review is still needed for transformed overlays, complete anatomical slice coverage, uncertain boundaries and the final measurement protocol. Confirm research/cloud usage conditions and reviewer evidence references before transfer or training.

All 3,468 BMPs were re-read using the existing Phase 2 inspector: 0 corrupted, 0 constant/empty images, all 512 x 512. FatImages are grayscale L; the three annotation categories are RGB. This verifies encoding/readability, not anatomy or physical alignment. Details: [FULL_BMP_INSPECTION.json](FULL_BMP_INSPECTION.json).

The owner explicitly requested more recovery before choosing a split. **No new split was created.** The earlier four-case split must not be silently extended. After recovery decisions, freeze a version, review source-derived patient grouping, approve patient-level partitions and only then prepare a Colab GPU run. Ten cases remain a small feasibility cohort; augmentation and extra slices do not create independent patients.

## Software verification

Executed using the existing virtual environment, without package installation:

- `.venv\Scripts\python.exe -m pytest -q`: 127 passed, 0 failed, 0 skipped; three upstream SimpleITK/SWIG deprecation warnings.
- `.venv\Scripts\python.exe -m ruff check cardiofat backend clients scripts tests`: passed after import-order fixes.
- `.venv\Scripts\python.exe -m compileall -q cardiofat backend clients scripts tests`: passed.
- `node --check clients/web/assets/app.js`: passed.
- `node tests/test_web_rendering.cjs`: two functional checks passed.
- `git diff --check`: passed; Git emitted line-ending notices for existing changed files.

Synthetic regressions cover malformed source UID handling on derived copies, source hash preservation, safe technical metadata, exact HU export, missing-slice ignore, translated-footprint ignore, rejection of wrong intensities, and identical mask shapes on distinct correctly matched slices. Local overlay HTML was generated for all ten mapped cases. This does not mean a clinician or this run visually reviewed every real slice. GUI acceptance and clinical validation remain separate.

No training, checkpoint acquisition, dependency installation, cloud upload, Git commit or Git push occurred. Unrelated existing worktree changes were preserved.

## References

- [Visual Lab Cardiac Fat Database](https://visual.ic.uff.br/en/cardio/ctfat/): source color/rendering description rechecked through the search index after a direct fetch timed out. It describes the original annotations as manual work by a physicist and computer scientist; physician review of this local collection is separately owner-reported. The source acknowledgement condition does not by itself resolve cloud transfer or local patient-data permissions.
- [Official nnU-Net ignore-label documentation](https://github.com/MIC-DKFZ/nnUNet/blob/master/documentation/ignore_label.md): directly rechecked; partial-label loss ignores unknown voxels while inference predicts dense masks. Dense references remain necessary for dense-reference evaluation.

## Private outputs and changed files in this recovery

Private application-derived directories: `visual-lab-full-20261107-174253` (technical copies and private source map), `visual-lab-all-hu-20261107-v1` (20 HU volumes), `visual-lab-all-verified-v2-20261107` (10 mask volumes and local overlays). The earlier `visual-lab-all-mapped-20261107-175124` pass examined all 20 groups; v2 rechecked the 10 initially mapped cases after fixing mask-only duplicate rejection. Incomplete and superseded derivatives were preserved. No new nnU-Net raw dataset was exported without an approved split.

Created in this recovery: `cardiofat/dataset/technical_dicom.py`, `scripts/normalize_visual_lab_all.py`, `scripts/export_technical_hu_volumes.py`, `tests/test_full_data_normalization.py`, this report, `FULL_DATA_NORMALIZATION_QA.json` and `FULL_BMP_INSPECTION.json`. Updated `cardiofat/dataset/visual_lab_alignment.py`, README, DATA_FLOW, DATASET_DOCUMENTATION, GROUND_TRUTH_PROTOCOL, MODEL_CARD, training/Colab guide, VAMIN abstract and the historical pilot report. Other pre-existing uncommitted fixes were preserved. See Git status for the full accumulated worktree, which also contains earlier audit/preparation changes.

Physical quantification reuses Phase 3 on the binary `labels==1` mask: voxel count times spacing-x times spacing-y times spacing-z divided by 1000. QA JSON records annotated foreground volume only, never total EAT reference volume. Ignore voxels are excluded; no missing volume is extrapolated.
