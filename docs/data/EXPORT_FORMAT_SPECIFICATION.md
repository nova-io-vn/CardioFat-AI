# Export format specification

**Current status:** Basic local export implemented; not clinical-grade.

## ZIP package

The current endpoint exports a ZIP with fixed internal filenames:

```text
mask.mha       # optional, geometry-preserving MetaImage mask
manifest.json  # technical provenance and review status
```

The mask preserves dimensions, spacing, origin, and direction through
SimpleITK. The manifest includes generated export/object/series references,
revision number, image geometry, ROI metadata or segmentation algorithm
configuration, object-specific review history, and explicit
`NOT_VALIDATED` clinical status. It states that patient identifiers are not
included.

The package does not contain the source DICOM volume. The server writes it to
the configured local export directory and exposes only a generated download
route, never a filesystem path. Existing masks are not overwritten.

## Not supported

DICOM SEG, DICOM SR, NIfTI, CSV, PDF, patient identifiers, accession numbers,
or external/cloud destinations are not supported. DICOM SEG is intentionally
not implemented because segment coding, source-image references, and DICOM
geometry mapping have not been validated. The ZIP is a technical export, not
a clinical or regulatory deliverable.
