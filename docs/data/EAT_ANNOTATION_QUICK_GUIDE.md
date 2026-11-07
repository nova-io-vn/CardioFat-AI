# CardioFat AI — EAT Annotation Quick Guide

**For expert review only.** This guide summarizes the proposed workflow; it is not an approved clinical instruction. Do not use it to annotate patient cases until the expert checklist is approved and the data owner confirms permission.

## Before annotation

1. Confirm authorized case access and opaque case/study/series codes.
2. Confirm the selected CT series is eligible under the signed protocol.
3. Check DICOM integrity, decoded pixel data, Phase 1 HU status, physical slice order, coverage and geometry report.
4. Stop and escalate if the series or geometry fails. Never merge series, silently skip slices, or force a mask onto a mismatched grid.
5. Open the exact approved protocol version and verify acquisition-specific rules.

## While annotating

- Label the approved EAT tissue target, not a pericardium contour or the entire area inside a pericardium ROI.
- Follow the expert-approved rule for the visceral boundary and distinguish EAT from paracardial/mediastinal fat.
- Follow approved rules for vessels, myocardium, blood pool, grooves, terminal slices and partial-volume voxels.
- HU is not a substitute for anatomical compartment identification. Use only the HU policy approved for the relevant CT acquisition.
- If the anatomy cannot be resolved, mark it uncertain using the approved method or pause for review. Do not guess EAT/background.
- Keep CT display window/level separate from source HU values.

## Save and review

1. Save a new versioned mask on the source CT physical grid.
2. Record protocol version, source reference, creator pseudonym/role, timestamps, geometry status and reason codes.
3. Submit as PENDING_REVIEW without replacing prior revisions.
4. Reviewer checks anatomy, coverage, uncertain areas, technical geometry and provenance; records a separate pseudonymous identity/role and disposition.
5. Any edit creates a new revision. Preserve both original and reviewed masks.

## Measurement and interpretation

Only calculate physical volume when mask and CT dimensions, spacing, origin and direction are verified compatible and spacing supports the chosen calculation:

Volume (mL) = EAT voxel count × voxel volume (mm³) / 1000

Do not use image pixel count alone or substitute SliceThickness for actual slice spacing. An unusual or zero volume is a review signal, not automatic anatomical rejection.

## Status meanings

- DRAFT: annotation being created.
- PENDING_REVIEW: submitted for review.
- EXPERT_REVIEWED: a documented reviewer action occurred; this does not by itself certify Ground Truth or clinical validity.
- REJECTED: revision/case was rejected under the approved workflow.
- UNCERTAIN: use only if the signed protocol defines how uncertainty is represented and used.

Current protocol status: **DRAFT — REQUIRES EXPERT CONFIRMATION**. Current clinical validation: **NOT_VALIDATED**.
