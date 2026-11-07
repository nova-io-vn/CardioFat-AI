# Human review workflow

**Status:** Implemented as a local review prototype and synthetic-tested.  
**Clinical status:** Not validated; no authorized clinician has reviewed
Phase 4 output.

## Flow

1. A user explicitly selects DICOM instances for local import.
2. Backend groups and validates series using Phase 1. Unreadable or invalid
   instances are represented as aggregate issue counts; they are not repaired.
3. User selects a series and reviews axial slices, display window, geometry
   status, HU probe, and LPS coordinate.
4. User creates an empty manual ROI draft, draws/erases/polygons in voxel
   coordinates, and saves immutable revisions.
5. If an explicit ROI and lower/upper HU bounds exist, user may run the
   experimental Phase 3 threshold baseline. No EAT threshold is prefilled.
6. User may inspect and edit the baseline. Edited masks become new revisions;
   original baseline revision 1 remains available.
7. User saves a draft or begins review. A non-empty geometry-matched mask is
   required to enter review.
8. Review actions append an audit event: accept for workflow, reject, or
   request revision. Editing after a terminal workflow state starts a new
   draft.
9. User may export the selected revision and technical manifest.

## State and terminology

`DRAFT`, `IN_REVIEW`, `ACCEPTED_FOR_WORKFLOW`, `REJECTED`, and
`REVISION_REQUESTED` describe workflow state. `EXPERT_VERIFIED` and
`CLINICALLY_VALIDATED` are not set by these controls. Expert protocol status
remains `UNVERIFIED`; clinical status remains `NOT_VALIDATED`.

Accept does not establish EAT semantics, produce official Ground Truth,
validate an anatomical protocol, or confirm clinical performance. Phase 2's
three Ground Truth folders remain unused and unverified.

## Audit and known gaps

Revision and review actions store timestamps and before/after revision IDs.
No free-text reason is accepted to reduce accidental entry of identifying
information. The prototype has no user authentication, reviewer identity,
role-based access, second-reader adjudication, e-signature, or governance
workflow. It is not a clinical audit system.
