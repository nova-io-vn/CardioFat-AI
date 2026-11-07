# CardioFat AI — Difficult EAT Annotation Cases

**Purpose:** Agenda for protocol decisions and adjudication examples. The cases below are hypothetical descriptions, not patient examples or reference answers.

Do not force an unclear region into EAT or background. Use an approved uncertainty representation, request review, or exclude the case with a reason code. Every disposition below requires expert confirmation before operational use.

| Situation | Risk | Proposed handling for discussion | Expert question | Status |
|---|---|---|---|---|
| Visceral and parietal pericardial layers are not separately visible | Wrong layer may be treated as the EAT boundary. | Pause/mark uncertain; do not infer the layer from a generic contour. | Which visible contour or anatomical inference is accepted for each acquisition? | REQUIRES_EXPERT_CONFIRMATION |
| EAT appears continuous with extra-pericardial fat | Paracardial or mediastinal fat may be included. | Follow approved boundary rule; flag the transition if uncertain. | How is the outer limit identified and how are uncertain voxels encoded? | REQUIRES_EXPERT_CONFIRMATION |
| Fat adjacent to a coronary artery or in a cardiac groove | Perivascular fat, vessel wall/lumen and EAT may abut. | Apply an explicit vessel/interface rule; do not label vessel tissue as fat. | Is perivascular adipose inside the compartment included? Which vessel interfaces are excluded? | REQUIRES_EXPERT_CONFIRMATION |
| Fat around great vessels or at a pericardial reflection | The compartment boundary may change or be difficult to follow. | Escalate or mark uncertain under an approved code. | Which subregions are part of the target and what landmarks are allowed? | REQUIRES_EXPERT_CONFIRMATION |
| Partial-volume voxel at myocardium, vessel or pericardium | Reader choices affect boundaries and measured volume. | Apply the approved edge convention or mark uncertain. | Is there a binary inclusion convention, separate uncertainty label, or another rule? | REQUIRES_EXPERT_CONFIRMATION |
| Motion, low-dose noise, metal or streak obscures a boundary | A confident-looking mask could reflect artifact rather than anatomy. | Record affected slices; reviewer decides localized uncertainty versus case exclusion. | What makes a case/slice unusable? Any criteria must be agreed, not assumed. | REQUIRES_EXPERT_CONFIRMATION |
| CT starts or ends before the full intended anatomy is present | Partial volume may be mistaken for total EAT or omitted without documentation. | Do not extrapolate unseen anatomy; mark coverage limitation. | Can partial coverage be retained, and how must results be labeled? | REQUIRES_EXPERT_CONFIRMATION |
| Duplicate, missing or irregular physical slice positions | 3D adjacency/volume may be unreliable. | Stop volume annotation until Phase 1 validation disposition is known. | Which geometry cases are excluded or handled by a separately validated method? | REQUIRES_EXPERT_CONFIRMATION |
| Contrast-enhanced acquisition or different tube voltage | HU attenuation distribution may differ from a non-contrast protocol. | Do not reuse a threshold automatically; record acquisition and apply only an approved policy. | Separate protocol version/range, or exclude this acquisition? | REQUIRES_EXPERT_CONFIRMATION |
| Unusual/postoperative anatomy or device | Standard compartment assumptions may not apply. | Escalate to expert; do not apply arbitrary shape/connected-component rules. | Include, annotate with special label, or exclude? Who adjudicates? | REQUIRES_EXPERT_CONFIRMATION |
| Disconnected mask islands, empty slice, or large volume difference between readers | Could be true anatomy, omission, artifact, or convention difference. | Treat as a QA alert and inspect source/neighboring slices; no automatic rejection. | Which findings prompt review or adjudication? No numeric trigger is set. | REQUIRES_EXPERT_CONFIRMATION |
| Readers disagree on superior/inferior extent | Total volume can differ despite similar central contours. | Preserve both masks, record limits, review the exact slices. | Which approved landmark/extent and adjudication process applies? | REQUIRES_EXPERT_CONFIRMATION |
| Reviewers disagree on whether a voxel is fat vs another tissue | An uncertain voxel may become mislabeled reference data. | Use only approved uncertainty label or leave the case pending. | What is the final label/uncertainty convention and who decides? | REQUIRES_EXPERT_CONFIRMATION |

## Disagreement handling proposal

1. Preserve each submitted revision unchanged.
2. Confirm both refer to the same approved case, series, protocol version and exact physical grid.
3. Review disagreement overlays in the CT viewer and identify whether the issue concerns anatomy, coverage, acquisition, HU policy or technical alignment.
4. Record a reason code and reviewer comments that do not contain patient identifiers.
5. If the protocol-designated adjudicator resolves the issue, create a new linked revision; do not overwrite either source mask.
6. If no rule resolves the issue, keep it uncertain/pending or exclude it under the approved policy. Do not automatically average masks.

The Phase 5.3A Dice, IoU, volume-difference and surface metrics may summarize disagreement after exact-grid checks. They do not identify the correct mask or establish anatomical validity. No pass/fail metric threshold is set.
