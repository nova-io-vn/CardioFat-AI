# Human review data model

**Status:** Local single-user workflow model; no authentication or clinical
validation.

## Objects and revisions

- `Study` and `Series` use generated internal IDs. DICOM UIDs are used only
  transiently during import grouping; they are not returned or persisted.
- An ROI object belongs to one imported series and optional protocol ID. Its
  revision stores a geometry-matched binary mask, source `MANUAL`,
  creation-method metadata, protocol status `UNVERIFIED`, creation time,
  review metadata, and a link to the previous revision.
- A segmentation object records the series, ROI reference, algorithm/version,
  explicit HU bounds, and postprocessing configuration. Revision 1 is the
  immutable original experimental baseline. User edits create later mask
  revisions linked to their parent.
- A review event references object type/ID and the exact revision. The audit
  record keeps action, time, new revision, and previous revision where a mask
  changed.

## Workflow status

Workflow state is separate from protocol verification and clinical status:

| Workflow state | Allowed next action(s) |
|---|---|
| `DRAFT` | `SAVE_DRAFT`, `BEGIN_REVIEW` |
| `IN_REVIEW` | `SAVE_DRAFT`, `ACCEPT`, `REJECT`, `REQUEST_REVISION` |
| `REVISION_REQUESTED` | `SAVE_DRAFT`, `BEGIN_REVIEW` |
| `ACCEPTED_FOR_WORKFLOW` | No further action until a new mask revision creates a draft |
| `REJECTED` | No further action until a new mask revision creates a draft |

Saving a mask revision creates a draft review event. Workflow acceptance is
only permission to use the selected revision within the current workflow. It
does **not** mark the anatomical ROI protocol expert-verified, designate a
Ground Truth, or indicate clinical validation. Those statuses remain
`UNVERIFIED` and `NOT_VALIDATED`.

## Persistence

### Workbench measurement report drafts (2026-11-18)

`workbench_results` is an additive SQLite table for immutable mask/report
snapshots. Each row contains an internal ID, series reference, root/parent ID,
revision, unique preview nonce, private MHA reference, report JSON and UTC
creation timestamp. The existing tables and original AI mask are retained.

A draft request includes `report_review`: `anatomy`, `coverage`, `artifacts`
(`NOT_ASSESSED`, `CHECKED`, `NEEDS_REVISION`) and optional `note` (max 2000
characters). This records operator observations, not a clinician identity or
expert approval. Do not enter patient identifiers in the note. Notes remain
local and are displayed as plain text; automatic free-text de-identification is
not provided. Local storage is not guaranteed encrypted.

Backend reports contain geometry-matched full-mask measurements, descriptive
HU statistics, provenance and a versioned `LOCAL_TEMPLATE` narrative.
`original_ai_measurement` is populated only when an explicit, valid same-series
AI source is traceable; otherwise it is null. Source differences are not
accuracy metrics or longitudinal changes in the patient. Empty-source relative
changes are null. ROI volumes are explicitly distinguished from EAT candidates.

Preview does not write masks or report rows. A per-process HMAC token seals the
entire recomputed report for 15 minutes, including notes/checklists; changes
invalidate the capability. Explicit acknowledgement is required to save.
Saving creates a new immutable row and mask. Reopening history reads the saved
JSON and does not regenerate or overwrite it. Existing historical rows lacking
narrative fields remain readable; absent content is not fabricated.

Reports always retain `workflow_status=DRAFT`, `expert_status=UNVERIFIED`,
`clinical_status=NOT_VALIDATED`, `review_identity=NOT_AUTHENTICATED` and
`patient_health_assessment=NOT_PERFORMED`. No diagnosis, threshold-based risk
classification, treatment suggestion or automatic Ground Truth designation is
performed. No OpenAI/API call or API key handling is implemented in this feature.

SQLite stores technical metadata and audit events. Mask revisions are separate
MetaImage files with their own size, spacing, origin, and direction. Existing
revision files are not overwritten. Optimistic `expected_revision` checks
reject stale writes. Empty drafts may be stored while editing but cannot enter
review or be accepted.

## Identity and audit limitations

There are no user accounts. Audit events do not identify a clinician or
operator. The local prototype cannot establish who performed a review. Do not
use it as a regulated audit trail or shared multi-user review system.
