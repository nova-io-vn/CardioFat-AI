# Phase 4 architecture

**Status:** Implemented as a local development prototype; synthetic tests pass.  
**Clinical status:** Not validated. No real DICOM series were loaded for Phase 4.

## Technology decision

Repository inspection found Python 3.12.5, FastAPI, Uvicorn, Pydantic v2,
python-multipart, HTTPX, Pillow, SimpleITK, NumPy, SciPy, and Tk 8.6 already
available in `.venv`. The repository documents FastAPI as its candidate API
framework and already declares it in `requirements.txt`. No React/Vite,
Electron, Qt binding, or other desktop framework is present.

Phase 4 therefore uses:

- **Processing core:** existing `cardiofat.dicom`, `cardiofat.roi`, and
  `cardiofat.segmentation` modules.
- **Backend:** FastAPI modular monolith in `backend/app/`.
- **Web:** plain HTML/CSS/JavaScript in `clients/web/`, served same-origin by
  FastAPI. No frontend package manager or third-party browser script is used.
- **Desktop:** Tkinter in `clients/desktop/`, using Python's standard library
  HTTP client plus the already installed Pillow for local rendering. It calls
  the same API; it contains no DICOM processing pipeline.
- **Metadata persistence:** SQLite in a local application data directory.
- **Derived image/mask storage:** geometry-preserving MetaImage (`.mha`) files
  under that configured local directory.

This keeps one Python processing engine and one API contract for both clients.
The tradeoff is a deliberately small custom viewer/editor with fewer features
than a mature medical-image viewer. It has not been assessed for clinical use.

## Process and data flow

```text
Web client ─────┐
                ├── HTTP, same versioned API ──> FastAPI application services
Tk client ──────┘                                  │
                                                   ├── Phase 1 DICOM discovery/loader/HU/geometry
                                                   ├── Phase 3 ROI, threshold, and volume code
                                                   ├── SQLite revisions/review/audit metadata
                                                   └── local .mha volumes/masks and ZIP exports
```

The API accepts explicitly selected DICOM files. It stages them under a
temporary OS directory using generated filenames, groups valid series with
Phase 1, reconstructs HU volumes, and stores only derived HU volumes and
technical metadata. The uploaded source instances are not persisted by this
prototype. Invalid UID instances and unimported series are summarized by
issue counts; they are not repaired or silently claimed as imported.

Internal study/series IDs are generated opaque tokens. Raw DICOM UIDs and
patient tags are not returned to clients or written to the database. The HU
volume remains sensitive image data and is stored locally; local storage is
not encrypted by this implementation.

## Local security boundary

- The supported launch address is `127.0.0.1`; the Desktop start action uses
  that address. An unauthenticated non-loopback bind is rejected by the
  supplied startup helper and is unsupported.
- No permissive CORS middleware is enabled. Browser write requests with an
  Origin must match the local request host. Direct local Desktop requests may
  omit Origin.
- The Web client refuses to call a non-loopback origin. The Desktop client
  likewise restricts API URLs to HTTP loopback.
- The API also checks the TCP peer address and rejects non-loopback clients;
  a caller cannot bypass the local-only check by spoofing a `Host: localhost`
  header.
- Upload names are discarded and replaced with generated temporary names.
  Upload count, total byte size, volume voxel count, and DICOM parsing are
  bounded/validated. The API never accepts a filesystem path from a client.
- Stored paths are server-generated and resolved under the configured storage
  root. API responses omit those paths.
- Request IDs are returned for support. Logs contain only request ID and
  exception type at the generic error boundary; request bodies and DICOM tags
  are not logged.
- A same-origin content security policy and `nosniff`/no-store headers are
  sent. No third-party API or network service is called.

This is a local single-user development boundary, not authentication,
authorization, encryption-at-rest, or a production security review. Do not
bind it to a LAN or use it with data without applicable authorization and
local operating-system safeguards.

## Persistence and revisions

SQLite holds studies, series metadata, ROI objects/revisions, baseline
segmentation objects/revisions, workflow reviews, audit events, and export
records. Pixel data and masks are separate `.mha` files. Revision writes use
expected revision numbers; stale writes return conflict. Existing mask
revisions are not overwritten. Editing a previously accepted object creates a
new draft state.

The database is configured by `CARDIOFAT_STORAGE_DIR`; the default is the
current user's LocalAppData directory on Windows, or the platform user-data
directory elsewhere. Do not point this storage at a Git-tracked dataset
folder.

## Known architectural boundaries

- No user accounts or actor attribution are implemented. Audit events capture
  action, object, time, and revision links but not a clinician identity.
- No network authentication, TLS termination, shared multi-user workflow,
  access control, encryption, or backup/restore is implemented.
- CT display uses a simple center/width linear window for presentation. It
  does not change the stored HU volume; DICOM VOI LUT support is not provided.
- Geometry review and volume remain delegated to the existing Phase 1/3
  libraries. No frontend recomputes HU or volume.
- The current axial viewer does not support oblique reformatting, cine, MPR,
  measurements, DICOM SEG, or irregular/nonuniform grids.
- Manual contour editing is slice-by-slice. There is no anatomical guidance,
  segmentation model, or automatic Ground Truth creation.
