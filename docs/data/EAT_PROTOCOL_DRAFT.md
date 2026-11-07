# CardioFat AI — EAT Annotation Protocol (Expert Review Draft)

**Protocol ID:** CF-EAT-ANNOTATION  
**Version:** 0.1-draft  
**Status:** DRAFT — NOT APPROVED FOR OPERATIONAL ANNOTATION  
**Clinical approval:** Pending  
**Effective date:** Not assigned  
**Intended use:** Preparation of an expert-reviewed research reference mask for EAT segmentation and physical-volume measurement. This protocol does not diagnose disease or guide treatment.

> This is a review document, not a signed medical protocol. All decisions about operational anatomy, CT eligibility, label inclusion, HU range, slice extent, uncertainty disposition, review sampling, and acceptable quality remain REQUIRES_EXPERT_CONFIRMATION. The documented research examples below explain why the decisions matter; they do not define CardioFat thresholds or rules.

## 1. Evidence status and scope

### Evidence supported by literature

Published reviews describe EAT as adipose tissue between the myocardial surface and the visceral pericardial layer. The parietal pericardium and adjacent extra-pericardial fat form distinct compartments, although terminology for “pericardial fat” has not been consistent across studies. In some literature, “pericardial fat” includes both EAT and paracardial fat; that term must not be used as a synonym for the EAT label without an explicit definition. [Clinical importance of EAT, 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5507110/); [Epicardial adipose tissue: far more than a fat depot, 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4278038/).

The pericardium is therefore an anatomical compartment reference, not the adipose target itself. A pericardium mask contains or outlines non-adipose anatomy and does not identify which voxels inside the compartment are fat. It also does not by itself establish annotation slice limits or the exact tissue-label convention.

Research reports use different acquisition protocols and EAT measurement procedures. A cardiac CT study comparing acquisition parameters reported different preferred upper HU cutoffs for 100 kV and 120 kV non-contrast scans and differences between non-contrast and contrast-enhanced measurements. Another cohort study derived a contrast-specific correction. Those results are cohort/protocol-specific and are evidence against assuming one unqualified threshold; they are not proposed CardioFat values. [Acquisition and contrast study, PMID 31711022](https://pubmed.ncbi.nlm.nih.gov/31711022/); [contrast/non-contrast threshold study, PMID 29864608](https://pubmed.ncbi.nlm.nih.gov/29864608/).

Studies also report disagreement in selected superior/inferior pericardial limits, illustrating that anatomical extent can be a source of reader variation. Published slice landmarks are not adopted as CardioFat rules. [Multicentre EAT quantification study](https://pmc.ncbi.nlm.nih.gov/articles/PMC6884062/).

### Decisions still requiring experts

All operational rules in this draft—including the exact visceral boundary representation on the selected CT protocols, slice extent, acquisition inclusion/exclusion, label mapping, voxel-edge convention, HU role, uncertainty representation, review sampling, and acceptance criteria—are REQUIRES_EXPERT_CONFIRMATION.

## 2. Terminology and target definition

| Term | Evidence-supported description for discussion | CardioFat annotation status |
|---|---|---|
| Epicardial adipose tissue (EAT) | Adipose tissue between the myocardial surface and visceral pericardial layer, associated with the heart and epicardial vessels. | This is the intended target concept. Operational voxel rules: REQUIRES_EXPERT_CONFIRMATION. |
| Visceral pericardium / epicardium | Serous pericardial layer closely associated with the outer myocardium; helps define the inner cardiac compartment. | Exact visibility and contour convention on each CT protocol: REQUIRES_EXPERT_CONFIRMATION. |
| Parietal pericardium | Outer serous layer of the pericardial sac; the sac boundary separates its contents from extra-pericardial thoracic fat. | Whether a visible contour is used as a practical proxy for an unseen visceral boundary: REQUIRES_EXPERT_CONFIRMATION. |
| Paracardial / extra-pericardial fat | Fat external to the pericardial sac, often contiguous with mediastinal fat. | Not EAT under the intended anatomical definition; boundary-case handling: REQUIRES_EXPERT_CONFIRMATION. |
| Mediastinal fat | Fat in mediastinal compartments, outside the EAT compartment; terminology can vary among studies. | Not EAT unless an expert-approved target definition explicitly says otherwise; REQUIRES_EXPERT_CONFIRMATION. |
| Pericardial fat | Ambiguous literature term; may refer to EAT alone or EAT plus extra-pericardial/paracardial fat. | Do not use as a label name without a protocol-specific definition. |
| Pericardium mask | Mask of an anatomical membrane/contour or compartment boundary. | Not an EAT mask and must not be quantified as EAT. |

The phrase “within the pericardial boundary” is not sufficient by itself to tell an annotator whether to trace the visceral layer, parietal layer, a practical outer sac contour, or a study-defined inner compartment. The expert group must name the specific boundary and explain how it is applied where the layers are not separately visible.

## 3. Documented source register

| Ref | Source directly checked for this draft | Use in this draft |
|---|---|---|
| S1 | Nagy et al., *Clinical importance of epicardial adipose tissue* (2017), [PMID 28721155 / PMC5507110](https://pubmed.ncbi.nlm.nih.gov/28721155/) | Definitions of epicardial, pericardial, paracardial and perivascular fat; terminology caveat. |
| S2 | Talman et al., *Epicardial adipose tissue: far more than a fat depot* (2014), [PMID 25610800 / PMC4278038](https://pubmed.ncbi.nlm.nih.gov/25610800/) | EAT/PAT anatomical distinction and literature terminology. |
| S3 | Marwan et al., *Quantification of epicardial adipose tissue by cardiac CT: Influence of acquisition parameters and contrast enhancement* (2019), [PMID 31711022](https://pubmed.ncbi.nlm.nih.gov/31711022/) | Evidence acquisition/contrast affects threshold-based quantification. |
| S4 | Xu et al., *Comparison of epicardial adipose tissue radiodensity threshold between contrast and non-contrast enhanced computed tomography scans: A cohort study of derivation and validation* (2018), [PMID 29864608](https://pubmed.ncbi.nlm.nih.gov/29864608/) | Example of cohort-specific contrast threshold correction. |
| S5 | Commandeur et al., Fully Automated CT Quantification of Epicardial Adipose Tissue by Deep Learning: A Multicenter Study, [PMC6884062](https://pmc.ncbi.nlm.nih.gov/articles/PMC6884062/) | Reports inter-reader extent disagreements and multicentre measurement practice. |

These are background sources reviewed for this draft, not consensus guidance endorsing the proposed operational protocol. The earlier Phase 5.4B model-discovery report contains additional research examples; it is not an expert approval source.

## 4. CT acquisition and series selection

No modality/acquisition class is approved by this draft. The expert panel should decide whether CardioFat pilot annotation accepts CCTA, non-contrast calcium-scoring cardiac CT, other cardiac CT, or opportunistic chest CT. Contrast phase, ECG gating, reconstruction, and quality variation must be considered separately. Literature showing feasibility on one acquisition type does not establish eligibility for another.

| Topic | Proposed rule for review | Evidence/source | Expert decision | Status | Notes |
|---|---|---|---|---|---|
| Intended CT use | Select the intended clinical/research acquisition class(es) explicitly; do not pool acquisitions silently. | S3, S5 show acquisition variation is material. | Pending | REQUIRES_EXPERT_CONFIRMATION | CCTA, non-contrast cardiac CT, non-gated chest CT and other CT are separate candidate categories. |
| Contrast | Record whether contrast is present and, if present, phase/protocol when known. Decide which are eligible and whether distinct protocols are needed. | S3 and S4 report threshold/measurement differences by contrast status. | Pending | REQUIRES_EXPERT_CONFIRMATION | No contrast-specific HU rule is supplied here. |
| ECG gating | Define eligible gated/non-gated acquisitions and acceptable cardiac motion. | Published work includes different gating settings; no universal inclusion rule inferred. | Pending | REQUIRES_EXPERT_CONFIRMATION | |
| Reconstruction | Specify whether reconstruction kernel, iterative reconstruction, tube voltage, dose, slice increment or scanner vendor affect eligibility or stratification. | S3 reports acquisition parameter effects. | Pending | REQUIRES_EXPERT_CONFIRMATION | Record actual available metadata; do not invent missing values. |
| Spatial resolution | Define any eligible in-plane spacing, z-spacing, slice thickness, and reconstruction increment ranges only after expert review. | Physical geometry is required for the mask and volume; no project-wide clinical limit established. | Pending | REQUIRES_EXPERT_CONFIRMATION | Record spacing and slice positions separately. Slice thickness is not a substitute for measured slice spacing. |
| Coverage | Define the required cardiac/pericardial coverage and whether partial coverage can be annotated or must be excluded. | Reader variation in superior/inferior limits is reported in S5. | Pending | REQUIRES_EXPERT_CONFIRMATION | No anatomical start/end landmarks selected. |
| Image quality | Define how noise, motion, streak, metal, calcification, low-dose appearance, truncation, and reconstruction artifacts affect eligibility. | S3; quality assessment is task/protocol dependent. | Pending | REQUIRES_EXPERT_CONFIRMATION | Use an uncertainty/review route where possible; no numeric quality score supplied. |
| Series integrity | Require one selected, technically valid CT series with verified HU and physical geometry; do not mix series or silently omit slices. | CardioFat Phase 1 loader/validation; existing Phase 5.2 workflow. | Pending expert acceptance of technical gate | REQUIRES_EXPERT_CONFIRMATION | Technical integrity does not establish clinical suitability. |
| Exclusion | Approve explicit exclusion reasons, including inadequate coverage, unreadable pixels, invalid/mixed series, unsupported encoding, unresolved geometry, and severe artifact. | Technical DICOM rules plus clinical review needed. | Pending | REQUIRES_EXPERT_CONFIRMATION | Retain exclusion reason; do not delete case from manifest. |

## 5. Voxel-level annotation rules for expert completion

The statements below are proposals for the panel to accept, amend, or reject. They are not instructions to begin annotation under this draft.

| Topic | Proposed rule | Rationale | Example situation | Expert decision | Status |
|---|---|---|---|---|---|
| Target label | Label only tissue meeting the approved EAT definition; do not label the pericardial membrane/contour itself as EAT. | EAT is adipose tissue; a boundary mask is a different semantic object. S1/S2. | A contour traces the pericardial sac but contains myocardium, blood pool and fat. | Define the precise EAT inclusion rule and whether binary or multiclass labels are needed. | REQUIRES_EXPERT_CONFIRMATION |
| Inner/outer boundary | Specify which pericardial layer/visible contour is used, whether it is drawn as a line or compartment boundary, and how the EAT side is determined. | Pericardial layers and fat compartments are anatomically distinct; CT may not resolve the visceral layer. S1/S2. | A thin membrane is not visible separately from adjacent fat. | Name the authoritative contour and permitted anatomical inference. | REQUIRES_EXPERT_CONFIRMATION |
| Outside fat | Exclude paracardial/extra-pericardial and mediastinal fat from the EAT class. Preserve uncertainty where the compartment boundary cannot be determined under the approved rules. | These are distinct compartments; “pericardial fat” terminology is inconsistent. S1/S2. | Fat outside the apparent sac is contiguous with mediastinal fat. | Define boundary and uncertain-region representation. | REQUIRES_EXPERT_CONFIRMATION |
| Myocardium and blood pool | Do not label myocardium, chamber blood pool, or non-adipose structures as EAT. Decide how partial-volume voxels at interfaces are handled. | Anatomical target is adipose tissue rather than the whole intrapericardial region. S1/S2. | A one-voxel mixture occurs at the myocardial surface. | Choose voxel inclusion convention and whether uncertainty label/mask is used. | REQUIRES_EXPERT_CONFIRMATION |
| Epicardial vessels | Define treatment of vessel lumen/wall and surrounding perivascular fat according to the intended EAT target and vessel location relative to the approved boundary. | Perivascular fat is a named compartment and can overlap terminology with EAT. S1. | Fat around a coronary artery within a groove; vessel wall and lumen touch the candidate region. | Decide what tissue is included and how the vessel interface is drawn. | REQUIRES_EXPERT_CONFIRMATION |
| Grooves and recesses | Define whether anatomically continuous EAT in atrioventricular/interventricular grooves and pericardial reflections is included. | EAT distribution is non-uniform and tracks cardiac surfaces/vessels. S2. | A narrow fat extension lies near a great vessel/pericardial reflection. | Specify only with an expert anatomical rule. | REQUIRES_EXPERT_CONFIRMATION |
| Superior/inferior extent | Define the starting/ending anatomic level and treatment of partial terminal slices. Do not adopt landmarks from another paper without approval. | Studies use protocol-specific limits; reader disagreement has been reported. S5. | The pericardial sac becomes difficult to identify at the top or bottom of scan coverage. | Select and illustrate landmarks for each eligible acquisition. | REQUIRES_EXPERT_CONFIRMATION |
| Slice-to-slice continuity | Decide whether 3D continuity is an instruction, a review aid, or not a constraint; do not bridge anatomy automatically. | A smooth mask can conceal wrong labels and missing/ambiguous anatomy. | One slice is interrupted by motion or an obscured boundary. | Define how to review a discontinuity and preserve uncertainty. | REQUIRES_EXPERT_CONFIRMATION |
| Voxel-edge convention | Define inclusion at the exact anatomical contour, partial-volume voxels, and interpolation between contours if any. | Boundary voxels can change volume and overlap metrics. | Membrane occupies only part of a voxel. | Select reproducible convention; store tool/interpolation behavior. | REQUIRES_EXPERT_CONFIRMATION |
| HU use | Decide whether HU is displayed only, informs the annotator, or constrains label inclusion; document protocol-specific ranges only if approved. | HU alone cannot identify the compartment; acquisition/contrast may alter attenuation. S3/S4. | A voxel is within a published fat interval but lies outside the EAT compartment. | Decide whether a separate HU-derived candidate layer is permitted. | REQUIRES_EXPERT_CONFIRMATION |
| Artifact | Mark ambiguous voxels/regions using an approved uncertainty mechanism, request adjudication, or exclude the case when the target cannot be resolved. | Prevents forced labels where information is absent. | Motion obscures the pericardial boundary or metal streak crosses the heart. | Approve reason codes and case-level disposition. | REQUIRES_EXPERT_CONFIRMATION |

### Uncertainty and non-target labels

Proposed technical convention for expert review: store a primary EAT mask and, if the protocol approves it, a separate uncertainty mask with structured reason codes. An uncertain voxel must not silently become background or EAT. If the approved format instead uses a multiclass mask, define label IDs and how uncertain voxels are excluded from training/evaluation. This convention itself is REQUIRES_EXPERT_CONFIRMATION.

## 6. HU policy and volume measurement

### HU policy questions

1. Is HU used only as a display/annotation aid, or does it determine whether a voxel can be labeled adipose?
2. If an HU range is used, what evidence and acquisition-specific restrictions support it?
3. Do non-contrast and contrast-enhanced scans require separate policies or separate protocol versions?
4. How are scanner voltage, reconstruction and contrast phase recorded and considered?
5. What happens when stored pixel values, rescale metadata, or conversion status are missing or inconsistent?
6. How are boundary voxels with mixed-tissue values handled?

All answers: REQUIRES_EXPERT_CONFIRMATION. Do not infer a numeric threshold from folder names, model papers, or a common literature range. The Phase 1 HU volume must be used with its slope/intercept applied once; window/level is display-only.

Research context, not a CardioFat prescription: published cardiac CT studies use varying ranges and report acquisition/contrast sensitivity, including the studies in S3 and S4. Their methods and results cannot be transplanted as a universal label rule.

### Physical volume

For a binary mask on a validated, regular physical grid:

Volume (mL) = Number of EAT voxels × Voxel volume (mm³) / 1000

For orthogonal image axes with regular spacing, voxel volume is spacing_x × spacing_y × spacing_z in mm³. CardioFat must verify mask dimensions, spacing, origin and direction against the source CT before counting. Do not calculate from BMP/PNG pixels, and do not substitute SliceThickness for measured inter-slice spacing.

If geometry is incomplete, irregular, non-uniform in z, or not represented by a valid single regular grid, do not apply one constant voxel volume. Use a separately validated geometry-aware integration method or report volume as unavailable. Display/report rounding, unit presentation, and significant figures are REQUIRES_EXPERT_CONFIRMATION; retain unrounded source calculation in provenance.

## 7. Annotation workflow

This is the proposed minimum workflow. The technical checks and clinical decisions must be approved before use with authorized cases.

1. **Select case:** data custodian confirms permitted use and assigns opaque case/study/series references. Do not place the identity linkage in the annotation record or project repository.
2. **Select series:** authorized operator reviews Phase 1 series discovery/validation results. Record the selected series and any exclusions. Do not merge series.
3. **Confirm image integrity:** verify the approved CT type, pixel decodability, HU conversion status, slice order, geometry and coverage. If a gate fails, stop and refer or exclude according to the approved disposition.
4. **Annotate:** qualified annotator uses the approved protocol version in the CardioFat viewer. Create a mask on the source volume grid; do not resize, shift, register or repair a geometry mismatch.
5. **Save draft:** persist a new immutable annotation revision with creator pseudonym/role, protocol version, timestamp, source references, geometry report, tool version, status DRAFT, and uncertainty/exclusion reason codes where relevant.
6. **Submit for review:** annotator records status PENDING_REVIEW; preserve the submitted revision.
7. **Expert review:** a second qualified reviewer checks anatomy, coverage, uncertainty and technical QA. The reviewer records a distinct pseudonymous identity/role, action, date, revision and reason for accept/reject/return.
8. **Disposition:** reviewer may confirm workflow review, reject, request revision, or send to adjudication under the approved policy. Every edit creates a new revision; never replace the source annotation.
9. **Close:** only the authorized expert/data governance process determines whether the annotation is eligible as a research reference. EXPERT_REVIEWED is a workflow state; it does not by itself mean protocol approval, Ground Truth qualification, or clinical validation.

### Minimum roles

- **Annotator:** creates and documents the first mask.
- **Reviewer:** independently reviews the specified revision and records a disposition.
- **Adjudicator/clinical lead:** resolves disagreements only if that role and process are approved.
- **Data custodian:** controls authorization and opaque case/patient linkage.

Names, qualifications and minimum experience requirements are REQUIRES_EXPERT_CONFIRMATION. Use only a pseudonymous reviewer code in the application record.

## 8. Quality assurance

### Technical checks (software)

- Mask is readable, expected dimension, and uses the approved label representation.
- Mask size, spacing, origin and direction match the selected source CT exactly within the documented software tolerance.
- HU status and source-series reference are present; HU is not rescaled again.
- Physical volume is calculated only when grid/spacing are valid for that calculation.
- Mask and metadata provenance are complete; revisions are non-overwriting and ordered.
- Invalid geometry, unsupported label values or missing provenance blocks technical pass; no automatic resize/registration or silent correction.

### Expert checks (anatomical)

- Correct EAT compartment and approved slice extent used.
- Paracardial/mediastinal fat not included under the approved rule.
- Non-adipose myocardium, blood pool, vessel lumen/wall and artifacts handled consistently.
- Ambiguous boundary voxels and difficult slices have a documented disposition.
- Apparent omissions, discontinuities, disconnected components and unexpected volume are reviewed, not automatically accepted/rejected by numeric heuristics.
- Creator and reviewer are distinct where required by the approved process; revision and protocol versions are correct.

### Agreement measures and limits

| Measure | Proposed use | Limitation |
|---|---|---|
| Dice Similarity Coefficient | Voxel overlap between two masks on the same confirmed CT grid. | Sensitive to target size and boundary differences; high overlap does not prove correct anatomy. Both-empty handling must be predeclared. |
| IoU | Intersection divided by union; another overlap summary. | Closely related to Dice and not independent evidence; does not identify which mask is anatomically correct. |
| Inter-annotator agreement | Compare independently created masks and volume on the same case/protocol/grid. | Agreement is reproducibility, not truth; shared training or ambiguity can cause shared error. |
| Absolute volume difference (mL) | Quantifies measurement disagreement in clinically interpretable units. | Equal volumes can have spatially different masks; depends on valid geometry and scope. |
| Relative volume difference (%) | Scales disagreement relative to the compared volumes. | Formula and empty/near-zero policy matter; percentage can be unstable for small volumes. |
| Surface distance (e.g., mean or HD95) | Describes physical boundary separation when surfaces and spacing are valid. | Sensitive to outliers, connectivity and surface definition; not a substitute for expert anatomy review. |

No numeric acceptance threshold, minimum Dice/IoU, volume range, surface-distance cutoff, double-annotation fraction or adjudication trigger is set. Each requires expert/statistical approval before the metric is used as a pass/fail gate. The existing Phase 5.3A agreement tool has a defined symmetric relative volume difference and empty-mask behavior, but those software conventions do not constitute clinical acceptance criteria.

## 9. Difficult cases and disagreement

When the approved rule cannot determine a voxel or case, annotate uncertainty only through the approved mechanism. Otherwise pause, request expert review, or exclude with a reason code. Do not force uncertain anatomy into EAT/background.

| Case | Proposed handling for discussion | Decision needed |
|---|---|---|
| Visceral/parietal boundary not separately visible | Mark uncertainty or request review; do not assume which layer a CT line represents. | Which image landmark/contour is authoritative? |
| EAT and outside fat contiguous | Follow the approved compartment boundary; if indeterminate, flag rather than bridge. | How is the compartment boundary traced and reviewed? |
| Coronary/perivascular fat | Separate adipose tissue from vessel lumen/wall; clarify whether perivascular adipose within the visceral compartment is part of the target. | Which vessels and interfaces are included? |
| Fat near great vessels, roots or pericardial reflections | Apply a named expert rule or mark uncertain. | Which subregions are included/excluded? |
| Partial volume at myocardium/pericardium | Use approved voxel-edge/uncertainty convention. | Binary, multiclass, or separate uncertainty mask? |
| Motion, metal, calcification or noise | Record artifact and affected slices; ask reviewer whether usable. | Case-level exclusion or localized uncertainty? |
| Incomplete superior/inferior coverage | Do not extrapolate an unscanned region. | Can a partial-volume annotation be retained, and how is it labeled? |
| Irregular or missing slice positions | Stop technical volume construction unless Phase 1 validates the geometry/method. | Case exclusion or approved geometry-aware handling? |
| Unusual morphology/postoperative anatomy | Escalate to expert; do not apply generic component/shape rules. | Dedicated inclusion/exclusion and review procedure? |
| Empty/disconnected mask or very different volume | Treat as a QA alert requiring review, not automatic rejection. | Which findings require resubmission/adjudication? |
| Annotators disagree | Preserve original masks, compare on confirmed common grid, document regions/reasons, adjudicate by approved role. | Number of annotators, metrics, trigger, authority and final revision? |

## 10. Label, file and provenance proposal

Technical proposal subject to protocol owner approval:

- Store mask in .mha with source-grid dimensions/spacing/origin/direction and a colocated versioned JSON record using the existing annotation format.
- Preserve each revision without overwrite and link parent revision.
- Use opaque case/study/series references, annotation revision, protocol version, creator and reviewer pseudonyms/roles, UTC timestamps, geometry status, QA status, uncertainty/exclusion reason codes, software version, and source-image reference.
- Do not store direct patient identifiers, raw DICOM UIDs, birth dates or identifying free text in the annotation JSON/reports.
- Whether labels are binary (EAT vs not EAT) or include explicit UNCERTAIN/other anatomy is REQUIRES_EXPERT_CONFIRMATION. Do not map unknown source label values automatically.

## 11. Approval and change control

This draft becomes an operational annotation protocol only after:

1. Clinical/domain experts resolve all required decisions in the review checklist.
2. The data owner confirms permitted purpose, storage, access and retention.
3. A named authorized approver signs the exact protocol version and effective date.
4. A pilot dry run is reviewed and any resulting changes are recorded as a new version.
5. Annotation manifests reference the signed version; masks made under earlier versions are not silently reclassified.

Current approval state: **PENDING — NOT AN EXPERT-APPROVED PROTOCOL**.  
Current clinical validation state: **NOT_VALIDATED**.
