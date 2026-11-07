# Phase 4.1 integration and data integrity report

**Data:** Synthetic CT only. Three synthetic DICOM slices with known HU values,
pixel spacing, physical positions, and geometry were imported into a temporary
local store. No original dataset files were accessed.

## Cross-client integration scenarios

These checks use two independent HTTP test clients against the same backend
and storage. They verify the API contract used by Web and Desktop. They do
**not** verify that mouse/keyboard UI operations in either client work; see
[visual QA](PHASE4_1_VISUAL_QA.md).

| Scenario | Result | Evidence |
|---|---|---|
| Create ROI via Web API; read on Desktop API client | PASS | Packed mask bits and spacing/origin/direction matched. |
| Create/edit ROI via Desktop API client; read on Web API client | PASS | Revision 2 and expected packed mask bits were read back. |
| Edit baseline via Desktop API client; read on Web API client | PASS | Saved revision 2 contained the updated bits. |
| Preserve original baseline | PASS | Revision 1 remained unchanged and retrievable after the edit. |
| Geometry and voxel-grid consistency | PASS | Mask and CT dimensions/spacing/origin/direction matched; mask round-trip retained them. |
| Slice position/order and HU conversion | PASS (API) | Phase 1 loader ordered the synthetic slices; probe at the known voxel returned −824 HU, with no second rescale in viewer APIs. |
| Revision history | PASS | History included baseline creation, edited revision, and draft transition. |
| Export and re-read | PASS | ZIP `.mha` was reopened with SimpleITK; size, spacing, origin, and direction matched the series; manifest remained `NOT_VALIDATED`. |
| Actual Web-to-Desktop UI workflow | BLOCKED | Native Windows UI automation failed before selecting either window. |
| Actual Desktop-to-Web UI workflow | BLOCKED | Native Windows UI automation failed before selecting either window. |

## Data integrity

| Check | Result | Evidence |
|---|---|---|
| Source DICOM unchanged | PASS (synthetic fixture) | SHA-256 of all source fixture files matched before and after API import/export. No real DICOM was touched. |
| No second HU rescale | PASS (synthetic fixture/API) | Known synthetic HU was returned by the API probe; backend display consumes the already rescaled HU volume. |
| ROI dimensions and geometry match CT | PASS | API update validates geometry; cross-client test compares mask geometry with series geometry. |
| No silent resize/shift | PASS (code/API behavior) | Mask edits patch submitted slices on the stored image grid and copy geometry; mismatches return conflict. |
| Baseline revision immutability | PASS | Original revision 1 remained available and unchanged after creating revision 2. |
| New revision for edits | PASS | Optimistic `expected_revision` produced revision 2; audit history recorded the edit and draft event. |
| Invalid geometry prevents volume | PASS (existing unit coverage) | Phase 3 volume tests exercise invalid/mismatched geometry; measurement returns unavailable values rather than a physical volume. |

## Synthetic integration test

Added `tests/test_phase4_1_integration.py` to reproduce shared-store behavior
with the existing synthetic DICOM fixture. It checks both API-client
directions, HU, physical geometry, ROI and baseline revisions, baseline
preservation, source fixture hashes, audit history, and export read-back.

The test is an API/storage integration check, not an end-to-end UI test.
