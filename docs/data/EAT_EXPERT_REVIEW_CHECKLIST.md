# CardioFat AI — EAT Protocol Expert Review Checklist

**Protocol under review:** CF-EAT-ANNOTATION v0.1-draft  
**Status:** NOT APPROVED  
**Meeting/review date:** ____________________  
**Reviewing experts and roles:** ____________________  
**Data owner/custodian reference:** ____________________

For each item, choose **EXPERT_CONFIRMED**, **REQUIRES_EXPERT_CONFIRMATION** (still open), **REJECTED**, or **NOT_APPLICABLE**. Record the exact agreed rule, rationale, source, and any applicable acquisition subtype. Do not mark an item confirmed with a blank rule.

| Topic | Proposed rule / decision needed | Evidence/source | Expert decision | Status | Notes |
|---|---|---|---|---|---|
| Target definition | Confirm voxel-level meaning of EAT and distinction from paracardial/mediastinal fat. | EAT is described between myocardium and visceral pericardium; terminology varies. [S1](https://pmc.ncbi.nlm.nih.gov/articles/PMC5507110/), [S2](https://pmc.ncbi.nlm.nih.gov/articles/PMC4278038/) | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Pericardial layer | Name the layer or practical image contour used to define the EAT compartment. Explain what to do when visceral and parietal layers are not separately visible. | S1/S2; CT visibility and operational contour need expert review. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Pericardium mask semantics | Confirm that a pericardium contour/compartment mask is a boundary/ROI aid, never an EAT label by itself. | Anatomical target differs from its boundary. S1/S2. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Neighboring compartments | Define treatment of paracardial, extra-pericardial, mediastinal and pericardial fat terminology. | S1/S2 report nomenclature inconsistency. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Coronary/perivascular regions | Define EAT inclusion around coronary vessels and rules for lumen, wall, and partial-volume interfaces. | S1 and anatomical target definition. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Grooves/reflections | Specify any rules for atrioventricular/interventricular grooves, great-vessel roots and pericardial reflections. | Requires specialist operational rule. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| CT type | Decide eligibility of CCTA, non-contrast cardiac/calcium CT, non-gated chest CT, and other CT. | Acquisition-specific studies exist; not interchangeable. [S3](https://pubmed.ncbi.nlm.nih.gov/31711022/), [S5](https://pmc.ncbi.nlm.nih.gov/articles/PMC6884062/) | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Contrast/gating | Decide accepted contrast phases, ECG gating, motion level, and whether separate protocol versions are needed. | S3/S4 report acquisition/contrast effects. [S4](https://pubmed.ncbi.nlm.nih.gov/29864608/) | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Resolution/spacing | Define eligible in-plane spacing, slice thickness, physical slice interval and any heterogeneity limits; explain technical exclusions. | No project criterion established. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | Do not equate thickness with spacing. |
| Coverage | Define superior/inferior extent, terminal slice handling and partial-coverage disposition. | Reader disagreement in extent has been reported. S5. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | Do not copy another study’s landmarks by default. |
| Image quality | Define disposition of motion, noise, metal, calcification, streak, truncation and low-dose artifacts. | Depends on target visibility and intended acquisition. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | No numeric quality cutoff proposed. |
| Inclusion/exclusion | Approve eligibility rules and structured exclusion reason codes. | Technical DICOM/geometry gate plus clinical determination. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | Keep excluded cases in manifest with reason. |
| HU role | Decide whether HU is display-only, an annotation aid, or a label inclusion constraint. | S3/S4 show threshold depends on acquisition/contrast. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | No numeric value proposed. |
| HU threshold | If applicable, define protocol-specific range, evidence, contrast handling, and whether ranges vary by acquisition. | S3/S4 are examples, not CardioFat recommendations. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Boundary voxels | Decide partial-volume, uncertain voxel, edge inclusion, and interpolation convention. | Affects repeatability and physical volume. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Label map | Decide binary/multiclass labels and whether uncertainty is a separate label or mask. | Existing annotation format can preserve labels; semantics must be approved. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Annotator qualification | Specify minimum expertise, training, and permitted annotation workstation/process. | Requires clinical governance. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Review workflow | Define who reviews, reviewer independence, status meanings, and whether adjudication is required. | Existing software statuses are workflow only. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Disagreement | Choose agreement measures, empty-mask policy, double-annotation plan, adjudication trigger and authority. | Phase 5.3A software provides Dice/IoU/volume/surface metrics; no acceptance criteria. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | No thresholds proposed. |
| QA | Define expert checks and any accepted tolerances or disposition rules. | Technical grid checks do not establish anatomical correctness. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |
| Volume | Confirm voxel-geometry rule, units, valid-grid conditions, output rounding and reporting format. | Phase 3 physical volume code; regular grid required. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | No volume plausibility range proposed. |
| Pilot cases | Confirm authorization, permitted purpose, protected storage, retention and case-selection authority. | Data-governance decision. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | No actual case selection in this phase. |
| Protocol approval | Name approver, effective date, signed version and change-control owner. | Required for operational use. | ____________________ | REQUIRES_EXPERT_CONFIRMATION | |

## Approval statement

This document does not become approved by completing software fields or by saving an annotation. An authorized clinical/domain expert and the data owner must approve a specific version and its scope.

**Approver name/role:** ____________________  
**Signature/reference:** ____________________  
**Approved protocol version:** ____________________  
**Effective date:** ____________________  
**Outstanding items:** ____________________

Until the approval statement is completed and recorded, protocol status remains **DRAFT / UNVERIFIED** and annotation activity on patient data must not use this draft as an operational standard.
