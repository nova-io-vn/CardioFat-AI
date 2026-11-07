# Phase 4 known limitations

## Data and clinical scope

- Phase 2 found no unique DICOM/BMP filename-stem match. Ground Truth folder
  semantics and image alignment remain unknown. No such masks are imported or
  used by Phase 4.
- The ROI protocol remains `UNVERIFIED`; a manual ROI is not an expert
  confirmation or Ground Truth.
- Threshold segmentation is experimental and requires explicit HU bounds. No
  default EAT threshold or automated anatomical boundary is supplied.
- No real DICOM series were tested in this phase. No clinician reviewed the
  implementation. Clinical status is `NOT_VALIDATED`.
- DICOM SEG export is unsupported. Export produces a `.mha` mask plus a
  provenance manifest; suitability for regulated clinical exchange has not
  been established.

## Security and operations

- The API is a single-user, local development prototype intended for loopback
  use. It has no authentication, authorization, user identity, or multi-user
  concurrency workflow.
- The HU volume and derivatives are stored locally without application-level
  encryption. Operators must choose a protected local storage directory and
  apply appropriate host access controls.
- The upload path keeps source files in a temporary staging directory during
  processing and removes the staging directory afterward. The backend stores
  derived HU volumes, not original source DICOM files.
- There is no remote/cloud upload or external service call.
- No automated retention, backup, or secure deletion policy is implemented.

## Client verification

- Browser and Tkinter clients share the same API. API, coordinate, and static
  checks were run. A headless Edge screenshot verified the rendered Web
  landing page and synthetic study/series list. Interactive Web editing and
  the native Desktop visual workflow could not be verified because the
  available Windows UI automation pipe failed to initialize.
- The clients are purpose-built prototypes, not full-featured diagnostic
  viewers. They lack multi-planar reconstruction, DICOM SEG interoperability,
  calibrated display assessment, and a formal usability study.
- Browser rendering and display calibration can vary by device. Window/level
  changes only the displayed image; probe values come from the backend HU
  volume.

## Review and provenance

- Workflow state and audit records are persisted, but actor attribution is
  unavailable because account management is not implemented.
- Reviews are workflow actions, not clinical sign-off. `ACCEPT` does not
  change expert verification or clinical-validation status.
- Export manifests contain generated internal references and technical
  provenance; they do not include patient identifiers. The exported image
  itself remains sensitive medical data.
