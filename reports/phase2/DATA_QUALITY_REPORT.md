# Data quality report

Generated: 2026-11-07  
Original files were inspected read-only. No repair or normalization was performed.

| Severity | Issue | Count | Finding |
|---|---|---|---|
| INFO | DUPLICATE_BMP_CONTENT | 39 | Exact SHA-256 duplicate BMP copies were found; duplicates are reported, not removed. |
| ERROR | INVALID_INSTANCE_UID | 498 | Reported by DICOM inspection/validation. |
| ERROR | INVALID_UID_FIELDS | 1494 | Reported by DICOM inspection/validation. |
| WARNING | DIRECT_IDENTIFIER_TAGS_PRESENT | 878 | Non-empty PatientName, PatientID, and/or PatientBirthDate tags were observed; values are redacted and files must remain access-controlled. |
| BLOCKER | GROUND_TRUTH_SEMANTICS_UNKNOWN | 3 | All three annotation categories lack verified semantics/provenance; not approved for training or evaluation. |
| BLOCKER | DICOM_BMP_MAPPING_UNKNOWN | 1 | Filename/dimension evidence alone cannot establish physical slice correspondence. |
| WARNING | NO_UNIQUE_STEM_MATCHES | 1 | No unique exact-stem filename matches were found. |

`BLOCKER` findings describe use restrictions: unverified annotation semantics and unverified physical DICOM/BMP correspondence block supervised training and independent benchmark use. File-level WARNINGS/ERRORS require review; no case was silently repaired or removed from the report.
