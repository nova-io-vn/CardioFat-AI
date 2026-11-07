# Phase 5.4A - Inference Pipeline

## Flow

1. API creates a `PENDING` job after checking model ID, device support, series existence, and stored HU status.
2. A one-worker local executor changes state to `RUNNING`; CT Viewer/API requests do not execute the model synchronously.
3. Registry verifies local weights/provenance when a model is `AVAILABLE`, loads the adapter, and never downloads weights.
4. Input HU and geometry validation runs; preprocessing is recorded; optional patch inference averages overlapping class scores.
5. Output shape, class count, numeric type and finite values are validated.
6. Target label is mapped into a binary 3D mask, copied to the source physical grid, and checked by Phase 3 volume measurement.
7. A new inference ID and mask file are stored. The record becomes `COMPLETED`; safe failure becomes `FAILED` with a sanitized code/message.

## Persistence and API

- `GET /api/v1/models`
- `POST /api/v1/series/{series_id}/ai-inferences`
- `GET /api/v1/series/{series_id}/ai-inferences`
- `GET /api/v1/ai-inferences/{inference_id}`
- `GET /api/v1/ai-inferences/{inference_id}/mask.png?slice_index=...`

Statuses are `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`. Each run has a new ID and immutable output mask. Failed jobs do not return exception text, paths, or patient metadata.
