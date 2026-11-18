# Phase 5.5 — EAT Protocol Finalization Preparation Report

**Status:** Expert-review package prepared; protocol is **not finalized or approved**.  
**Protocol draft:** CF-EAT-ANNOTATION v0.1-draft  
**Clinical validation:** NOT_VALIDATED  
**Review date:** 2026-11-07

## 1. Work completed

Prepared an expert-facing package with:

- Full EAT protocol draft: anatomical definition, acquisition decisions, voxel-level questions, HU policy, physical volume rule, annotation workflow, QA, agreement measures, difficult cases, provenance and approval/change-control gate.
- Checklist for clinical/domain experts and the data owner.
- Short annotation guide for use only after protocol approval.
- Difficult-case and disagreement agenda.
- Blank decision log with evidence, status, approver and version fields.

The package distinguishes evidence-supported anatomy/literature findings from proposed workflow and unresolved expert decisions. It does not designate an operational HU threshold, acquisition inclusion range, slice extent, boundary tracing convention, annotation acceptance threshold, reviewer requirement, or case-count/split ratio.

## 2. Findings supported by sources

The directly reviewed literature supports the conceptual distinction between EAT adjacent to the myocardium and extra-pericardial/paracardial fat; it also documents inconsistent use of the word “pericardial fat.” A pericardium mask therefore describes a boundary or anatomical compartment and is not equivalent to an EAT tissue mask. Sources: [Nagy et al.](https://pubmed.ncbi.nlm.nih.gov/28721155/), [Talman et al.](https://pubmed.ncbi.nlm.nih.gov/25610800/).

Published cardiac CT studies report differences in EAT threshold-based quantification across tube voltage and contrast status. This justifies asking experts whether acquisition-specific policies are needed; it does not justify copying a threshold from a paper. Sources: [Marwan et al., PMID 31711022](https://pubmed.ncbi.nlm.nih.gov/31711022/), [Xu et al., PMID 29864608](https://pubmed.ncbi.nlm.nih.gov/29864608/).

A multicentre study reports reader disagreement in identifying superior/inferior pericardial limits. This supports explicit extent decisions and reviewer instructions. Its own landmarks are not adopted into this draft. [Commandeur et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC6884062/).

These sources were opened and checked directly during this phase. Earlier project reports and protocol documents were also reviewed for consistency. No additional source was treated as an expert sign-off.

## 3. Items still requiring expert confirmation

- Exact anatomical contour/layer to use when the visceral pericardium is not independently visible.
- Whether CCTA, non-contrast cardiac CT, non-gated chest CT, or other acquisitions are included.
- Contrast/gating/reconstruction eligibility and any required acquisition-specific protocol versions.
- Required spatial resolution, slice coverage, superior/inferior limits, and partial-coverage disposition.
- Handling of coronary/perivascular fat, grooves, vessels, reflections, boundary/partial-volume voxels and artifact.
- Whether HU is display-only, an annotation aid or an inclusion criterion; any numerical range and acquisition-specific adjustment.
- Binary/multiclass label mapping and uncertainty representation.
- Annotator/reviewer qualifications, independent review, adjudication and disagreement procedure.
- QA acceptance rules, any metric threshold, report rounding and case-level exclusion criteria.
- Data permission, permitted purpose, local storage/retention, case selection and approval signatories.

All remain REQUIRES_EXPERT_CONFIRMATION. The decision log is blank; no approval has been fabricated.

## 4. Consistency and scope checks

- The current Phase 2 findings remain controlling: GroundTruth-like BMP semantics and DICOM correspondence are unknown; those files are not promoted to reference labels.
- Existing annotation tooling requires physical-grid agreement and uses immutable revisions; the protocol draft preserves these requirements and separates technical geometry validation from anatomical correctness.
- The Phase 3 volume helper uses validated physical spacing. The draft does not calculate volume from image pixels or substitute SliceThickness for measured spacing.
- No protocol rule in this package implies that EXPERT_REVIEWED means clinically validated.

## 5. Files created

- docs/data/EAT_PROTOCOL_DRAFT.md
- docs/data/EAT_EXPERT_REVIEW_CHECKLIST.md
- docs/data/EAT_ANNOTATION_QUICK_GUIDE.md
- docs/data/EAT_DIFFICULT_CASES.md
- docs/data/EAT_PROTOCOL_DECISION_LOG.md
- reports/phase5_5/EAT_PROTOCOL_FINALIZATION_REPORT.md

No code, UI, requirements, DICOM, BMP, or annotation data was changed. No patient data was opened or processed. No model or weights were downloaded; no package was installed.

## 6. Verification

- Reviewed all available Phase 5, 5.3A, 5.3B, 5.4A and 5.4B reports, plus the existing ground-truth/ROI protocol and annotation/geometry implementation reports.
- Checked the six new documents for consistency and unresolved status marking.
- git diff --check: PASS (existing worktree line-ending notices may appear for pre-existing modified files).
- No pytest, Ruff or compile check was run because this phase changes documentation only.
- No commit or push was made. Existing uncommitted work was preserved.

## 7. Recommendation

Send the draft and checklist to the authorized cardiac imaging/radiology experts and data owner. Record every decision in the log, then issue a signed, versioned protocol after resolving acquisition, anatomy, HU, uncertainty, QA and governance questions. Only then should a separately authorized pilot annotation workflow begin.

Phase 5.5 is complete as **document preparation**, not as medical protocol approval. Stop here and wait for explicit approval before Phase 5.6.
