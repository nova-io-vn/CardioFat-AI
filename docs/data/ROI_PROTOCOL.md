# Anatomical ROI protocol record

**Status:** Template only — `UNVERIFIED`  
**Target concept:** Epicardial adipose tissue (EAT) is adipose tissue inside
the visceral layer of the pericardium. This definition does not, by itself,
specify slice bounds or an operational contouring procedure.

EAT must be distinguished from paracardial/extrapericardial fat, mediastinal
fat, and other surrounding adipose tissue. No anatomical contouring rule,
fixed geometric region, or slice-selection rule is adopted by this project at
this time.

## Required protocol record

| Field | Required content |
|---|---|
| Protocol ID and version | Stable identifier and version |
| Target definition | Anatomical inclusion and exclusion criteria |
| Source | Citable source, institutional protocol, or approved document reference |
| Author/owner | Responsible role; do not put patient identifiers here |
| Approver | Authorized clinical/anatomical reviewer role and approval reference |
| Status | `UNVERIFIED`, `VERIFIED`, or `RETIRED` |
| Image convention | Physical coordinate convention and image-grid handling |
| Slice range | Explicit criteria, if applicable, with source |
| ROI creation method | Manual, algorithmic, or other; versioned and reproducible |
| Review procedure | How disagreements and edits are recorded |

The code defaults every protocol record to `UNVERIFIED`. A record cannot be
marked `VERIFIED` without a source reference, approver role, and approval
reference. This software check confirms fields are supplied; it does not
authenticate the authority or the scientific validity of a protocol.

## Mask geometry rules

ROI mask voxel indices are separate from image voxel indices, and both are
separate from physical LPS coordinates. A mask is applicable only when its
dimensions, spacing, origin, and direction match the reference CT grid. The
software reports mismatches and never resizes, shifts, registers, or otherwise
repairs a mask automatically. A crop records voxel-index bounds and updates
origin using the source image physical transform.

No Phase 2 BMP category is approved as an ROI or EAT reference. No Ground Truth
category is used by Phase 3.
