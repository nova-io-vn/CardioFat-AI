# Annotation and dataset governance

VERIFIED in synthetic tests: annotation MHA+JSON round-trip and geometry validation, immutable revisions, mask QA, empty-mask policy, pairwise overlap/physical surface distances, leakage detection by supplied patient-group token, readiness refusing pending permission/review/protocol evidence.

Readiness assertions are caller-supplied governance evidence, not cryptographic proof of expert identity or data rights. Patient identity linkage must be provided by an authorized custodian; different tokens for the same patient cannot be detected technically.

Phase 2 historical counts remain unverified in this audit: 878 readable CT, 380 instances in nine valid study/series groups, 498 malformed required-UID instances, 3468 BMP. No datasets were reopened. GroundTruth-like BMP label semantics and physical DICOM correspondence remain UNKNOWN; excluded from training/benchmark eligibility. README folder-role wording is historical source description, not verified local label eligibility. Expert confirmation and permissions remain required.

## Follow-up update

See [FOLLOWUP_PHASE_REVIEW.md](FOLLOWUP_PHASE_REVIEW.md) for subsequent authorization, patient-data technical sampling, live GUI subset checks, additional corrections and the latest 100-test result. Earlier scope statements above describe the initial audit stage.
