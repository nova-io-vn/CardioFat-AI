# DICOM inspection

Generated: 2026-11-07  
Source category: `Dicom-Originals`  
Inspection: metadata and pixel decoding only; identifiers and UID values are omitted.

## Aggregate counts

| Measure | Count |
|---|---|
| DICOM-extension candidates | 878 |
| Readable headers | 878 |
| Pixel-decodable instances | 878 |
| Unreadable headers | 0 |
| Studies (unique Study UID count) | 9 |
| Series (unique Study/Series UID pairs) | 9 |
| Instances grouped into valid-UID series | 380 |
| Readable instances excluded from series grouping | 498 |
| Duplicate valid SOP Instance UIDs | 0 |
| Files with slope and intercept | 878 |
| Series passing Phase 1 geometry validation | 9 |
| Series with validation errors | 0 |
| Distinct orientations | 1 |

## Technical distributions

- Modality: `CT`: 878
- Dimensions: `512x512`: 878
- Pixel spacing (row x column, mm): `0.351562x0.351562`: 335, `0.302734x0.302734`: 84, `0.271484x0.271484`: 54, `0.263672x0.263672`: 54, `0.390625x0.390625`: 48, `0.355469x0.355469`: 48, `0.292969x0.292969`: 48, `0.285156x0.285156`: 48, `0.306641x0.306641`: 45, `0.28125x0.28125`: 42, `0.34375x0.34375`: 36, `0.365234x0.365234`: 36
- Inter-slice position spacing (mm): `3`: 369, `3.00003`: 1, `2.99997`: 1
- Rescale slope values: `1`: 878
- Rescale intercept values: `-1024`: 878
- Validation/inspection issue counts: `INVALID_INSTANCE_UID`: 498, `INVALID_UID_FIELDS`: 1494

## Privacy risk indicator

Non-empty PatientName tag count: **878**; PatientID tag count: **878**; PatientBirthDate tag count: **878**. Values were not retained or reported. Any non-zero count means the source files contain direct identifier fields and must remain access-controlled.

`Studies` and `Series` count syntactically valid UID groups. Instances with malformed required UIDs are readable files but excluded from grouping; geometry validation applies only to grouped instances. The Phase 1 validator identifies irregular and duplicate slice spacing. A dataset-level summary cannot establish that every series is a complete, cardiac, or EAT-suitable study.
