# Backend API specification

**Version:** `/api/v1`  
**Runtime:** FastAPI, local-only development server  
**OpenAPI:** `/api/openapi.json`  
**Human-readable API page:** `/api/docs`

The Web and Desktop clients use the same API and application services. Health
and metadata responses contain generated internal IDs, not patient tags, raw
DICOM UIDs, filesystem paths, or uploaded filenames. Validation errors do not
echo supplied values. API responses are no-store and include `X-Request-ID`.

## Endpoints

| Method | Path | Behavior |
|---|---|---|
| GET | `/api/v1/health` | API version and non-clinical status |
| POST | `/api/v1/studies/import` | Multipart DICOM import, local derived HU storage, aggregated issue counts |
| GET | `/api/v1/studies` | Imported studies |
| GET | `/api/v1/studies/{study_id}` | Study technical summary |
| GET | `/api/v1/studies/{study_id}/series` | Series for one imported study |
| GET | `/api/v1/series/{series_id}` | Series summary without internal file path |
| GET | `/api/v1/series/{series_id}/geometry` | Dimensions, spacing, origin, direction, LPS, geometry/HU status |
| GET | `/api/v1/series/{series_id}/slices` | Ordered slice indices and representative physical points |
| GET | `/api/v1/series/{series_id}/slices/{z}` | Display-only windowed PNG |
| GET | `/api/v1/series/{series_id}/probe?x=&y=&z=` | Backend HU and physical LPS coordinate probe |
| GET | `/api/v1/series/{series_id}/rois` | Saved ROI objects and current revision metadata |
| GET | `/api/v1/series/{series_id}/segmentations` | Baseline objects and current revision metadata |
| POST | `/api/v1/series/{series_id}/roi` | Create an empty manual draft on the exact series grid |
| GET/PUT | `/api/v1/roi/{roi_id}` | Read ROI revision metadata / save a new immutable revision |
| GET | `/api/v1/roi/{roi_id}/mask?slice_index=` | Packed binary mask slice and geometry |
| GET | `/api/v1/roi/{roi_id}/mask.png?slice_index=` | Transparent ROI overlay slice |
| GET | `/api/v1/roi/{roi_id}/history` | Revision audit history with previous/current revision references |
| POST | `/api/v1/series/{series_id}/segmentations` | Run the configured experimental HU baseline |
| GET | `/api/v1/segmentations/{id}` | Baseline configuration and revision metadata |
| GET/PUT | `/api/v1/segmentations/{id}/mask` | Read packed slice / save a new edited mask revision |
| GET | `/api/v1/segmentations/{id}/mask.png?slice_index=` | Transparent baseline overlay slice |
| GET | `/api/v1/segmentations/{id}/history` | Baseline revision audit history |
| POST | `/api/v1/reviews` | Append a validated workflow action |
| GET/PUT | `/api/v1/reviews/{review_id}` | Read review / append a subsequent review action |
| GET | `/api/v1/series/{series_id}/reviews` | Review events for a series |
| POST | `/api/v1/exports` | Create a ZIP containing a geometry-preserving mask and manifest |
| GET | `/api/v1/exports/{id}` | Export metadata and download URL |
| GET | `/api/v1/exports/{id}/download` | Download the generated ZIP |

## Request details

### Import

`POST /api/v1/studies/import` accepts repeated multipart fields named `files`.
Only `.dcm`, `.dicom`, and extensionless names are accepted; the filename is
not retained. The content must still parse and pass Phase 1 series validation.
Limits default to 5,000 files, 512 MiB total upload, and 25 million voxels per
series; these are configurable with `CARDIOFAT_MAX_UPLOAD_FILES`,
`CARDIOFAT_MAX_UPLOAD_BYTES`, and `CARDIOFAT_MAX_VOLUME_VOXELS`.

Import output reports accepted series and aggregate issue counts. It does not
return Study/Series/SOP UIDs or patient attributes. Invalid UID instances are
excluded by Phase 1 discovery and appear in issue counts.

### Windowing and HU probe

Slice `window_level` and positive `window_width` affect only the generated PNG.
The stored HU values are unchanged. The probe returns the Phase 1 HU value and
`TransformIndexToPhysicalPoint` result; the browser and Desktop do not apply
Rescale Slope/Intercept or recalculate coordinates.

### ROI mask revisions

Mask GET returns dimensions, slice index, current revision, geometry, and
base64 little-bit-order packed voxels for that axial slice. PUT accepts
`expected_revision` and one or more `{z_index, packed_bits_base64}` entries.
Stale revisions return 409. A new revision contains a full mask derived by
patching only submitted slices onto the previous revision. Geometry is copied
from the existing mask and checked against the CT; resizing is never performed.

### Baseline request

The request requires `roi_id`, `lower_hu`, and `upper_hu`. Threshold bounds
must be finite and within -10,000 to 10,000 HU. There is no default HU range.
`postprocessing` is one of `none`, `opening`, `closing`, or
`largest_component`; the default is `none`. Results always report
`EXPERIMENTAL`.

### Review state machine

Actions: `BEGIN_REVIEW`, `ACCEPT`, `REJECT`, `REQUEST_REVISION`, `SAVE_DRAFT`.
`ACCEPT` means workflow approval only. Expert status remains `UNVERIFIED` and
clinical status remains `NOT_VALIDATED`. Empty masks cannot enter review or be
accepted. A changed mask creates a draft revision; prior accepted revisions
remain available.

## Error behavior

Typical errors: 400 for non-loopback Host, 403 for cross-origin writes, 404
for unknown IDs/slices, 409 for revision or geometry conflicts, 413 for size
limits, 415 for unsupported filename extension, and 422 for invalid DICOM,
mask, geometry, or request configuration. Response bodies contain a generic
error, safe field paths or aggregate counts, and request ID; they never echo
raw payload values or internal paths.

## Security boundary

The API has no user authentication and is not designed for non-loopback
deployment. It does not provide arbitrary file browsing. CORS is not enabled.
Do not expose the server to a network or assume that local disk storage is
encrypted.
