# Phase 5.2 — EAT Annotation Protocol Template

**Template status:** DRAFT — not an operational clinical protocol. Every item marked `REQUIRES_EXPERT_CONFIRMATION` must be completed and approved by qualified clinical/domain experts and the data owner before annotation begins. This template does not define an EAT contour, threshold, slice range, or clinical acceptance standard.

## Document control

| Field | Value |
|---|---|
| Protocol ID | `REQUIRES_EXPERT_CONFIRMATION` |
| Version / effective date | `REQUIRES_EXPERT_CONFIRMATION` |
| Authoring roles | `REQUIRES_EXPERT_CONFIRMATION` |
| Clinical approver role and approval reference | `REQUIRES_EXPERT_CONFIRMATION` |
| Data owner / permitted-use reference | `REQUIRES_EXPERT_CONFIRMATION` |
| Status | `UNVERIFIED` until documented approval |
| Change history | Record each revision, reason, approver, and affected annotations |

## 1. Target anatomy and boundaries

**Conceptual definition:** Epicardial adipose tissue (EAT) is adipose tissue within the visceral pericardium. It must be distinguished from paracardial/extrapericardial fat, mediastinal fat, and other surrounding adipose tissue.

Operational annotation instructions remain `REQUIRES_EXPERT_CONFIRMATION`:

- How the visceral pericardial boundary is identified on the permitted CT protocol.
- Inclusion/exclusion rules where the boundary is indistinct, discontinuous, or affected by artifact.
- Treatment of fat adjacent to coronary vessels, myocardium, great vessels, and other structures.
- Handling of partial coverage, postoperative anatomy, devices, motion, and unusual anatomy.
- Whether uncertain areas are labeled, left unlabeled, or represented using an uncertainty convention.

No geometric approximation or HU-only rule may substitute for this anatomical decision.

## 2. CT series eligibility

Series-level inclusion criteria: `REQUIRES_EXPERT_CONFIRMATION` for modality, contrast status/phase, ECG gating, reconstruction kernel, slice coverage, image quality, scanner/protocol variation, and any required cardiac anatomy coverage.

Series exclusion and escalation criteria: `REQUIRES_EXPERT_CONFIRMATION`. At minimum, record technical failures such as unreadable pixel data, unsupported multi-frame encoding, invalid required geometry, mixed series, unresolved duplicate positions, incomplete coverage, or failed HU conversion. Do not silently omit slices or cases.

Each case record must identify the selected source series using opaque internal references, not patient identifiers. The series selection and exclusions must be reviewable by an authorized operator.

## 3. Slice inclusion and exclusion

- Superior and inferior extent: `REQUIRES_EXPERT_CONFIRMATION`.
- Rules for partial first/last slices and anatomy at the coverage boundary: `REQUIRES_EXPERT_CONFIRMATION`.
- Rules for missing, duplicated, or irregular physical slice positions: `REQUIRES_EXPERT_CONFIRMATION`.
- Whether all anatomically eligible slices are annotated or a defined subset: `REQUIRES_EXPERT_CONFIRMATION`.

Record selected physical slice positions and excluded intervals in non-identifying case metadata. Do not define extent from file ordering, InstanceNumber alone, BMP count, or a guessed anatomic landmark.

## 4. HU and image handling

- Use the validated Phase 1 HU volume; never apply RescaleSlope/RescaleIntercept a second time.
- Display window/level is presentation only and must not alter stored HU values.
- Whether a HU range is used as an annotation aid, its numeric values, contrast handling, and whether it affects label inclusion: `REQUIRES_EXPERT_CONFIRMATION`.
- HU thresholding alone cannot distinguish EAT from fat in other anatomical compartments.
- Preserve source dimensions, spacing, origin, direction, orientation, and physical coordinate convention. Any derived transform must be documented and reversible before masks are accepted.

## 5. Annotation format and label convention

Technical storage may use the existing versioned `.mha` mask plus JSON metadata (`cardiofat-annotation-v1`). The mask must match the source CT grid exactly; import/export and geometry checks do not establish anatomical validity.

Label-value mapping is `REQUIRES_EXPERT_CONFIRMATION`. If the approved task is binary EAT segmentation, the protocol owner may assign `0=not EAT/background` and `1=EAT`; this is only a proposed encoding and must not be treated as approved until signed off. Define whether uncertain or unreviewed voxels need a separate label or must remain outside the reference mask.

Required provenance: opaque case/study/series references, annotation ID, revision and parent revision, protocol version, reviewer role and pseudonymous reviewer code, creation/modification timestamps, annotation status, geometry validation report, software/tool version, and any exclusion/uncertainty reason codes. Do not include patient names, identifiers, birth dates, raw DICOM UIDs, or free text likely to identify a person.

## 6. Reviewer instructions

Reviewer qualifications, training, workstation/display conditions, permitted image interactions, contouring conventions, and minimum review extent are `REQUIRES_EXPERT_CONFIRMATION`.

For every case, reviewers should:

1. Confirm the assigned opaque case and selected series against the approved case manifest.
2. Review series integrity, HU conversion status, geometry report, coverage, and image quality before contouring.
3. Annotate only under the currently approved protocol version.
4. Mark uncertainty and technical limitations using approved structured codes; do not resolve uncertainty by guessing.
5. Save a new revision for edits and retain the prior revision.
6. Record status as `DRAFT`, `PENDING_REVIEW`, `EXPERT_REVIEWED`, or `REJECTED`; status records workflow and does not mean clinical validation.

## 7. Disagreement and adjudication

Number and roles of annotators, independent/double annotation sampling, disagreement metric, acceptable disagreement, adjudicator role, adjudication procedure, and final reference-mask authority are all `REQUIRES_EXPERT_CONFIRMATION`.

Retain each original reviewer mask. Adjudication creates a separate revision linked to its inputs and records the decision rationale using non-identifying reason codes. Do not overwrite masks, average disagreements automatically, or claim consensus without documented review.

## 8. Annotation quality control

Technical checks: readable mask, binary/approved labels, non-empty check, dimensions/spacing/origin/direction match, physical grid alignment, volume calculation eligibility, revision-parent consistency, protocol version present, reviewer fields present when status is `EXPERT_REVIEWED`, and no incomplete export pair.

Human checks: anatomical boundary review across slices, coverage review, ambiguous-region handling, disconnected-component review, and review of any quality flags. Clinical criteria and acceptable limits are `REQUIRES_EXPERT_CONFIRMATION`.

An empty mask, disconnected region, unusual volume, or flagged slice is a review signal, not automatic anatomical rejection. A software geometry pass is technical validation only.

## Approval gate

This template must remain `UNVERIFIED` until all clinically dependent fields have an approved value, provenance is recorded, and a qualified approver signs the specific version. No annotation created against this draft is eligible as a research reference standard by default.
