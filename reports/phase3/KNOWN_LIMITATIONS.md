# Phase 3 known limitations

- No expert-verified anatomical EAT ROI protocol exists in the inspected
  project materials. The protocol object remains `UNVERIFIED` by default.
- No EAT HU interval is selected. A caller must provide both threshold bounds;
  output remains an experimental candidate.
- No automatic pericardium detection or cardiac anatomical ROI generation is
  implemented.
- Phase 2 Ground Truth semantics and DICOM/BMP mapping remain unknown. Those
  BMPs are not used for implementation, tuning, training, or evaluation.
- Phase 2 reported 498 DICOM instances with invalid required UIDs. Phase 3
  does not attempt to repair or use those files.
- Source DICOM tags include direct identifiers. No real DICOMs were used in
  tests or Phase 3 reports, and this code does not log patient metadata.
- The volume helper supports regular, orthogonal 3D image grids only. It does
  not compute physical volume for irregular slice positions or nonuniform
  spacing.
- The overlay helper returns an in-memory RGB array; no interactive viewer,
  edit workflow, or review-history persistence is implemented.
- Local ROI persistence stores mask geometry and technical ROI metadata only;
  it is not a database, access-control mechanism, or clinical audit trail.
- Synthetic tests establish software behavior on controlled fixtures only;
  they do not establish real-world DICOM correctness, anatomical accuracy,
  clinical validity, or performance.
