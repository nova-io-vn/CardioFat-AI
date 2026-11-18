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
limits (including the per-series voxel budget), and 422 for invalid DICOM,
mask, geometry, or request configuration. Response bodies contain a generic
error, safe field paths or aggregate counts, and request ID; they never echo
raw payload values or internal paths.

### Volume resource limit update (2026-11-17)

The default per-series budget is **67,108,864 voxels** (64 × 1024 × 1024),
increased from 25,000,000 to support a validated 188×512×512 CT series.
`CARDIOFAT_MAX_VOLUME_VOXELS` remains an explicit positive operator setting,
read at backend startup. `create_app(max_volume_voxels=...)` can inject a limit
for isolated tests. The route passes the configured budget to the import service.
This resource ceiling is not a clinical inclusion criterion or a RAM guarantee.
The independent byte/file-count limits and all DICOM/geometry checks remain.

Over-budget series are rejected before decoding/reconstruction, with issue
`VOLUME_SIZE_LIMIT`. Their `series_results` item includes `instance_count`,
`volume_voxel_count` and `max_volume_voxels`. If nothing was imported and a
volume budget was exceeded, HTTP 413 distinguishes resource rejection from
invalid-image rejection; error details also include `max_volume_voxels`.
Partial imports retain HTTP 200 with explicit accepted/rejected counts and
per-series findings. Non-DICOM detection uses the parser, not file extensions.
No cropping, downsampling or geometry repair is performed to meet a budget.

## Security boundary

## Local measurement report drafting (2026-11-18)

The existing workbench endpoints now draft reports without an external API:

- `POST /api/v1/series/{series_id}/workbench/preview`: validated draft mask,
  geometry, source reference and optional `report_review`; returns measured
  report/narrative, signed preview token and `persisted=false`.
- `POST .../workbench/save`: same draft plus token and `acknowledged=true`;
  recomputes and verifies the complete report before writing a new snapshot.
- `GET .../workbench/results`: immutable saved reports for the selected series.
- Source/scene endpoints remain read-only and preserve source geometry.

`report_review` permits only the three controlled checklist fields and a
2000-character plain-text note; unknown fields and forged expert statuses are
rejected without echoing submitted content. No request can supply the measured
volume, generated narrative or clinical validation status as authoritative data.
Token expiry, stale revisions and changed notes require a fresh preview.
The local deterministic template version is persisted. There is no OpenAI
endpoint/configuration, API-key storage, diagnosis service or external egress
in this feature. The schema is in `workbench.py`/`reporting.py` and OpenAPI.

The API has no user authentication and is not designed for non-loopback
deployment. It does not provide arbitrary file browsing. CORS is not enabled.
Do not expose the server to a network or assume that local disk storage is
encrypted.

## Predicted fat scene endpoint (2026-11-08)

`GET /api/v1/series/{series_id}/scene3d?inference_id={id}&slice_index={z}&window_level={level}&window_width={width}`

`inference_id` is required; slice/WL are optional display settings. Requires a COMPLETED inference belonging to the specified series. Unknown inference: 404; wrong series or incomplete inference: 409; invalid geometry, nonbinary mask, invalid display settings or excessive surface: 422. Standard request/error security remains unchanged. No arbitrary filesystem path is accepted.

Returns `cardiofat-scene3d-v1`: base64 little-endian float32 LPS positions/normals, uint32 triangle indices, uint8 windowed CT plane gray values, dimensions/spacing/origin/direction, LPS bounds, source internal references, model/review metadata, original-mask measurement and display warnings. No patient DICOM identifiers are included. `heart_mask_available=false`, `display_only=true`, `clinical_status=NOT_VALIDATED`. See SCENE3D_AND_PROGRESS.md for limits. Inference job metadata now exposes `progress`; 100 is emitted only after result persistence.
