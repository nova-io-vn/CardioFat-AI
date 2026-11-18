# Phase 5.3B - Series Discovery

## Reused pipeline

No parallel DICOM engine was introduced. Folder import calls `cardiofat.dicom.series_discovery.discover_series`, `cardiofat.dicom.validation.validate_series`, and `cardiofat.dicom.loader.load_series`. The loader now accepts an already computed validation result so a valid group is not preflight-validated twice.

## Behavior

- Multipart names and filename extensions do not determine DICOM acceptance, group membership, or ordering.
- DICOMs are staged under internally generated names; traversal strings are never used as local paths.
- Strict parser failures are counted as skipped non-DICOM/unreadable inputs.
- Study and Series Instance UID groups remain separate.
- Duplicate SOP UIDs, malformed/missing UIDs, inconsistent dimensions/spacing/orientation, duplicate physical positions, irregular spacing, unsupported modality/multiframe/pixel formats, and load/decode failures do not silently become volumes.
- Slice order and volume geometry come from Phase 1 physical position/orientation logic. No interpolation, repair, or series concatenation is performed.
- Series issue responses contain sanitized issue codes, not file paths, UIDs, or patient tags.

## Synthetic verification

- A 49-file upload with 48 extensionless synthetic DICOM slices across two series and one non-DICOM file imported as two separate series; API test confirmed physical origin ordering and counts.
- A synthetic irregular-spacing group was rejected with `IRREGULAR_SLICE_SPACING` and no study/volume was created.
- Existing synthetic tests continue to cover HU and geometry foundation behavior.

## Caveat

The synthetic fixture contains valid Part 10 File Meta Information. Real-world transfer syntaxes and headerless inputs were not exercised. No real dataset was opened.
