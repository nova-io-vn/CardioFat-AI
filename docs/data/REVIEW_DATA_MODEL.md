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

SQLite stores technical metadata and audit events. Mask revisions are separate
MetaImage files with their own size, spacing, origin, and direction. Existing
revision files are not overwritten. Optimistic `expected_revision` checks
reject stale writes. Empty drafts may be stored while editing but cannot enter
review or be accepted.

## Identity and audit limitations

There are no user accounts. Audit events do not identify a clinician or
operator. The local prototype cannot establish who performed a review. Do not
use it as a regulated audit trail or shared multi-user review system.
