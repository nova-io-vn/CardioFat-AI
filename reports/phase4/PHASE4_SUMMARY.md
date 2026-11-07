# Phase 4 summary

**Status:** Prototype implemented; automated checks use synthetic data. A
headless Edge visual check rendered the Web landing page and synthetic
study/series browser. Interactive Web workflows and the Desktop interface
were not manually exercised because the available native UI automation pipe
was unavailable. No real DICOM was opened in this phase. This is not clinical
validation.

## Delivered

- FastAPI local API in `backend/app/`, reusing Phase 1 DICOM and Phase 3 ROI,
  baseline, geometry, and volume services.
- Browser client served by the API in `clients/web/`.
- Tkinter desktop client in `clients/desktop/`; it calls the same API and has
  no separate DICOM processing engine.
- Axial CT display, ordered-slice navigation, backend HU/physical probe,
  window/level display, zoom/pan, ROI/baseline overlay, brush/eraser/polygon,
  undo/redo, immutable mask revisions, workflow review, audit history, and
  manifest plus MetaImage mask export.
- Local SQLite metadata and geometry-preserving `.mha` derived image/mask
  storage outside the repository by default.
- Loopback-only API boundary, request IDs, sanitized API errors, upload limits,
  no-store responses, and generated client-visible identifiers.

## Workflow semantics

Workflow actions are distinct from protocol expertise and clinical validation.
`ACCEPT` results in `ACCEPTED_FOR_WORKFLOW`; expert status remains
`UNVERIFIED`, clinical status remains `NOT_VALIDATED`, and no action creates a
verified Ground Truth label. Original experimental baseline masks are
immutable; edits create new revisions.

## Verification

The complete suite passed: 61 passed, 0 failed, 0 skipped. Three
SimpleITK/SWIG deprecation warnings were emitted. Ruff, Python compileall,
JavaScript syntax, and `git diff --check` passed. API and coordinate tests
cover DICOM import, privacy redaction, slice/HU retrieval, ROI and baseline
revisions, workflow transitions, export, input rejection, coordinate mapping,
and geometry-related display coordinates. An API/storage integration test
used two independent HTTP clients to verify the shared Web/Desktop contract.
Interactive Web QA and Desktop visual/manual QA remain blocked by the
unavailable native UI automation pipe.

## Not completed or verified

- Interactive browser workflows and native desktop visual/manual QA.
- Real DICOM compatibility and clinical workflow validation.
- Authenticated multi-user identity, encrypted storage, or remote deployment.
- DICOM SEG export.
- Expert-approved anatomical ROI protocol or verified EAT labels.

See [known limitations](KNOWN_LIMITATIONS.md) and the architecture/API
specifications for details.
