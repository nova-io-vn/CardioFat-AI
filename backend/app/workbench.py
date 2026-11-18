"""Stateless mask/report previews and explicit immutable review saves.

Preview, source-slice and scene requests never write masks or database rows.
All spatial validation and quantification use the existing imaging core.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import sqlite3
import time
import uuid
from datetime import UTC, datetime
from typing import Literal

import numpy as np
import SimpleITK as sitk
from fastapi import FastAPI, Request
from pydantic import Field, FiniteFloat

from cardiofat.roi.mask import create_empty_mask
from cardiofat.roi.models import ROI, ROISource
from cardiofat.segmentation.threshold import ThresholdConfig, segment_by_hu
from cardiofat.segmentation.volume import measure_mask_volume
from cardiofat.visualization.scene3d import build_scene

from .reporting import ReportReview, draft_narrative
from .schemas import (
    HUThresholdRequest,
    MaskRevisionRequest,
    MaskSliceUpdate,
    StrictSchema,
)
from .services import ServiceError, _apply_mask_slice_updates, get_series


class Grid(StrictSchema):
    dimensions_xyz: list[int] = Field(min_length=3, max_length=3)
    spacing_xyz_mm: list[FiniteFloat] = Field(min_length=3, max_length=3)
    origin_lps_mm: list[FiniteFloat] = Field(min_length=3, max_length=3)
    direction_lps: list[FiniteFloat] = Field(min_length=9, max_length=9)


class Draft(StrictSchema):
    source_type: Literal["ai", "roi", "segmentation", "saved", "empty_roi", "threshold"]
    source_id: str | None = Field(default=None, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    expected_revision: int = Field(default=0, ge=0)
    geometry: Grid
    slices: list[MaskSliceUpdate] = Field(default_factory=list, max_length=512)
    threshold: HUThresholdRequest | None = None
    report_review: ReportReview = Field(default_factory=ReportReview)
    reason: Literal["TECHNICAL_REVIEW", "REMOVE_FALSE_POSITIVE", "ADD_MISSING_REGION",
                    "BOUNDARY_CORRECTION", "MANUAL_ROI"] = "TECHNICAL_REVIEW"
    tools: list[Literal["brush", "erase", "polygon", "polygon_erase", "component_erase",
                        "clear_slice", "undo", "redo"]] = Field(default_factory=list, max_length=1000)


class Commit(Draft):
    preview_token: str = Field(min_length=1, max_length=512)
    acknowledged: Literal[True]


def _json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _request_hash(draft: Draft) -> str:
    return hashlib.sha256(_json(draft.model_dump(include=set(Draft.model_fields))).encode()).hexdigest()


def _saved(repository, identifier: str):
    with repository._connect() as db:
        row = db.execute("SELECT * FROM workbench_results WHERE id=?", (identifier,)).fetchone()
    if not row:
        raise ServiceError(404, "Saved review result not found")
    return dict(row)


def _public(row) -> dict:
    return {"id": row["id"], "series_id": row["series_id"], "root_id": row["root_id"],
            "parent_id": row["parent_id"], "revision": row["revision"],
            "created_at": row["created_at"], "report": json.loads(row["report_json"])}


def _prepare(repository, series_id: str, draft: Draft):
    series, image = get_series(repository, series_id)
    if draft.source_type == "threshold" and series.get("hu_status") != "RESCALE_APPLIED_ONCE_BY_PHASE1":
        raise ServiceError(409, "Threshold preview requires a validated HU volume")
    grid = draft.geometry
    if (tuple(grid.dimensions_xyz) != image.GetSize()
            or not np.allclose(grid.spacing_xyz_mm, image.GetSpacing(), rtol=0, atol=1e-6)
            or not np.allclose(grid.origin_lps_mm, image.GetOrigin(), rtol=0, atol=1e-5)
            or not np.allclose(grid.direction_lps, image.GetDirection(), rtol=0, atol=1e-6)):
        raise ServiceError(409, "Draft geometry does not match source CT; no repair performed")
    record, target, provenance = None, "MASK_CANDIDATE", {}
    if draft.source_type == "empty_roi":
        if draft.source_id or draft.expected_revision:
            raise ServiceError(422, "A new ROI must not reference a saved source")
        base, target = create_empty_mask(image), "ROI"
        provenance = {"protocol_status": "UNVERIFIED", "creation_method": "MANUAL"}
    else:
        if not draft.source_id:
            raise ServiceError(422, "A source mask reference is required")
        if draft.source_type == "ai":
            record = repository.get_ai_inference(draft.source_id)
            if not record or record["status"] != "COMPLETED":
                raise ServiceError(409, "A completed AI source mask is required")
        elif draft.source_type in {"roi", "threshold"}:
            record = repository.get_roi(draft.source_id)
            if draft.source_type == "threshold" and not record:
                record = _saved(repository, draft.source_id)
                if json.loads(record["report_json"])["target"] != "ROI":
                    raise ServiceError(422, "Threshold preview requires a saved ROI, not an EAT mask")
        elif draft.source_type == "segmentation":
            record = repository.get_segmentation(draft.source_id)
        else:
            record = _saved(repository, draft.source_id)
            with repository._connect() as db:
                latest = db.execute("SELECT MAX(revision) FROM workbench_results WHERE root_id=?",
                                    (record["root_id"],)).fetchone()[0]
            if latest != record["revision"]:
                raise ServiceError(409, "A newer saved revision exists; reload before editing")
        if not record or record["series_id"] != series_id:
            raise ServiceError(404, "Source mask for this CT series was not found")
        if draft.expected_revision != record.get("revision", 0):
            raise ServiceError(409, "Source revision changed; reload before preview or save")
        base = repository.read_image(record["mask_file"])
        if "report_json" in record:
            with repository._connect() as db:
                latest = db.execute("SELECT MAX(revision) FROM workbench_results WHERE root_id=?", (record["root_id"],)).fetchone()[0]
            if latest != record["revision"]:
                raise ServiceError(409, "A newer source revision exists; reload before editing")
        meta = json.loads(record["report_json"]) if "report_json" in record else record["metadata"]
        if draft.source_type == "saved":
            target, provenance = meta["target"], meta["provenance"]
        elif draft.source_type == "ai":
            target = "EAT_CANDIDATE" if meta.get("segmentation_type") == "EAT" else "MASK_CANDIDATE"
            provenance = {key: meta[key] for key in ("model_id", "model_name", "model_version",
                          "weight_sha256", "model_configuration", "segmentation_type") if key in meta}
            provenance["original_ai_reference"] = draft.source_id
        elif draft.source_type == "roi":
            target = "ROI"
            provenance = {"protocol_id": record.get("protocol_id"), "protocol_status": "UNVERIFIED"}
        else:
            provenance = {"algorithm_configuration": record.get("config", {}),
                          "roi_reference": record.get("roi_id"), "protocol_status": "UNVERIFIED"}
    if measure_mask_volume(base, image).status != "VALID":
        raise ServiceError(409, "Source mask geometry or labels are invalid")
    if draft.source_type == "threshold":
        cfg = draft.threshold
        if cfg is None or cfg.roi_id != draft.source_id:
            raise ServiceError(422, "Explicit HU bounds and matching saved ROI are required")
        try:
            result = segment_by_hu(image, ROI(draft.source_id, base, ROISource.MANUAL, "saved-roi"),
                                  config=ThresholdConfig(cfg.lower_hu, cfg.upper_hu,
                                                         cfg.postprocessing, cfg.iterations),
                                  input_is_hu=True, segmentation_id="preview",
                                  input_volume_reference=series_id)
            base = result.mask
        except ValueError as exc:
            raise ServiceError(422, "Invalid explicit baseline configuration or ROI") from exc
        provenance = {"reference_roi_volume_ml": measure_mask_volume(repository.read_image(record["mask_file"]), image).volume_ml,
                      "roi_reference": draft.source_id, "roi_revision": draft.expected_revision,
                      "protocol_status": "UNVERIFIED",
                      "algorithm_name": result.algorithm_name,
                      "algorithm_configuration": result.configuration}
    elif draft.threshold is not None:
        raise ServiceError(422, "Threshold configuration is only accepted for a baseline preview")
    mask = (_apply_mask_slice_updates(base, MaskRevisionRequest(
        expected_revision=max(1, draft.expected_revision), slices=draft.slices)) if draft.slices else sitk.Image(base))
    measurement, original = measure_mask_volume(mask, image), measure_mask_volume(base, image)
    if measurement.status != "VALID":
        raise ServiceError(409, "Edited mask failed geometry or label validation")
    values, source_values = sitk.GetArrayViewFromImage(mask), sitk.GetArrayViewFromImage(base)
    changed = values != source_values
    digest = hashlib.sha256(memoryview(values).cast("B")).hexdigest()
    report = {"series_id": series_id, "case_id": series["study_id"], "target": target,
              "source_type": draft.source_type, "source_id": draft.source_id,
              "source_revision": draft.expected_revision, "provenance": provenance,
              "geometry": grid.model_dump(), "geometry_status": "MATCHED",
              "voxel_count": measurement.voxel_count, "voxel_volume_mm3": measurement.voxel_volume_mm3,
              "volume_ml": measurement.volume_ml, "source_volume_ml": original.volume_ml,
              "volume_change_ml": measurement.volume_ml - original.volume_ml,
              "added_voxels": int(np.count_nonzero(changed & (values == 1))),
              "removed_voxels": int(np.count_nonzero(changed & (values == 0))),
              "modified_slices": np.flatnonzero(np.any(changed, axis=(1, 2))).tolist(),
              "mask_sha256": digest, "request_sha256": _request_hash(draft),
              "reason": draft.reason, "tools": draft.tools, "workflow_status": "DRAFT",
              "expert_status": "UNVERIFIED", "clinical_status": "NOT_VALIDATED",
              "warnings": ["Experimental candidate, not an expert-confirmed EAT reference."]}
    if not measurement.voxel_count:
        report["warnings"].append("Empty mask: zero volume; review coverage and labels.")
    # HU statistics are descriptive, never an anatomical or diagnostic classifier.
    hu_statistics = {"status": "NOT_AVAILABLE", "count": 0, "mean": None,
                     "std": None, "min": None, "max": None}
    if measurement.voxel_count and series.get("hu_status") == "RESCALE_APPLIED_ONCE_BY_PHASE1":
        hu = sitk.GetArrayViewFromImage(image)[values == 1].astype(np.float64)
        if not np.isfinite(hu).all():
            raise ServiceError(409, "Selected voxels contain invalid HU values; no report generated")
        hu_statistics = {"status": "AVAILABLE", "count": int(hu.size),
                         "mean": float(hu.mean()), "std": float(hu.std()),
                         "min": float(hu.min()), "max": float(hu.max())}
    report["hu_statistics"] = hu_statistics
    report["report_review"] = draft.report_review.model_dump()
    report["coverage_status"] = "NOT_INDEPENDENTLY_VERIFIED"
    report["original_ai_measurement"] = None
    ai_reference = provenance.get("original_ai_reference")
    if ai_reference:
        ai = repository.get_ai_inference(ai_reference)
        if not ai or ai["series_id"] != series_id or ai["status"] != "COMPLETED":
            raise ServiceError(409, "Original AI reference is unavailable or belongs to another CT")
        ai_measurement = measure_mask_volume(repository.read_image(ai["mask_file"]), image)
        if ai_measurement.status != "VALID":
            raise ServiceError(409, "Original AI geometry is invalid")
        report["original_ai_measurement"] = {"id": ai_reference,
            "volume_ml": ai_measurement.volume_ml, "voxel_count": ai_measurement.voxel_count}
    report["narrative"] = draft_narrative(report)
    return image, mask, report, record


def _token(secret: bytes, report: dict) -> str:
    digest = hashlib.sha256(_json(report).encode()).hexdigest()
    payload = f"{int(time.time()) + 900}.{uuid.uuid4().hex}.{digest}"
    return f"{payload}.{hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()}"


def _verify(secret: bytes, token: str):
    try:
        expiry, nonce, digest, signature = token.split(".")
        payload = f"{expiry}.{nonce}.{digest}"
        if int(expiry) < time.time() or not hmac.compare_digest(
                signature, hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()):
            raise ValueError
        return nonce, digest
    except (ValueError, TypeError) as exc:
        raise ServiceError(409, "Preview expired or invalid; recalculate before saving") from exc


def _commit(repository, series_id, request: Commit, secret):
    nonce, digest = _verify(secret, request.preview_token)
    with repository._connect() as db:
        previous = db.execute("SELECT * FROM workbench_results WHERE preview_nonce=?", (nonce,)).fetchone()
    if previous:
        if previous["series_id"] != series_id or json.loads(previous["report_json"])["request_sha256"] != _request_hash(request):
            raise ServiceError(409, "Saved preview does not match the submitted draft")
        return _public(previous)
    _, mask, report, source = _prepare(repository, series_id, request)
    if not hmac.compare_digest(digest, hashlib.sha256(_json(report).encode()).hexdigest()):
        raise ServiceError(409, "Draft changed after preview; recalculate before saving")
    identifier, now = uuid.uuid4().hex, datetime.now(UTC).isoformat()
    parent = source if request.source_type == "saved" else None
    root, revision = (parent["root_id"], parent["revision"] + 1) if parent else (identifier, 1)
    relative = None
    try:
        with repository._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT * FROM workbench_results WHERE preview_nonce=?", (nonce,)).fetchone()
            if prior:
                return _public(prior)
            if parent:
                latest = db.execute("SELECT MAX(revision) FROM workbench_results WHERE root_id=?", (root,)).fetchone()[0]
                if latest != parent["revision"]:
                    raise ServiceError(409, "Saved revision changed; reload before saving")
            if request.source_type == "threshold" and "report_json" in source:
                latest = db.execute("SELECT MAX(revision) FROM workbench_results WHERE root_id=?", (source["root_id"],)).fetchone()[0]
                if latest != request.expected_revision:
                    raise ServiceError(409, "Source ROI revision changed; reload before saving")
            elif request.source_type in {"roi", "threshold", "segmentation"}:
                table, column = ("segmentation_revisions", "segmentation_id") if request.source_type == "segmentation" else ("roi_revisions", "roi_id")
                latest = db.execute(f"SELECT MAX(revision) FROM {table} WHERE {column}=?", (request.source_id,)).fetchone()[0]
                if latest != request.expected_revision:
                    raise ServiceError(409, "Source revision changed; reload before saving")
            relative = repository.write_image(mask, prefix="review-mask")
            db.execute("INSERT INTO workbench_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (identifier, series_id, root, parent["id"] if parent else None, revision,
                        nonce, relative, _json(report), now))
            repository._add_audit(db, series_id, "workbench", identifier, "SAVE_REVIEW_DRAFT",
                                  identifier, parent["id"] if parent else None)
    except (sqlite3.Error, ServiceError):
        if relative:
            repository._file(relative).unlink(missing_ok=True)  # Only the new, uncommitted artifact.
        raise
    return _public(_saved(repository, identifier))


def register_workbench(app: FastAPI) -> None:
    secret = secrets.token_bytes(32)  # Per-process preview signing; never logged or persisted.

    @app.post("/api/v1/series/{series_id}/workbench/preview", tags=["workbench"])
    def preview(series_id: str, body: Draft, request: Request):
        _, _, report, _ = _prepare(request.app.state.repository, series_id, body)
        return {"report": report, "preview_token": _token(secret, report), "persisted": False}

    @app.post("/api/v1/series/{series_id}/workbench/slice", tags=["workbench"])
    def source_slice(series_id: str, body: Draft, request: Request, slice_index: int):
        _, mask, _, _ = _prepare(request.app.state.repository, series_id, body)
        if not 0 <= slice_index < mask.GetSize()[2]:
            raise ServiceError(404, "Slice is outside source mask")
        plane = sitk.GetArrayViewFromImage(mask)[slice_index]
        return {"packed_bits_base64": base64.b64encode(np.packbits(plane.ravel(), bitorder="little")).decode(),
                "width": mask.GetWidth(), "height": mask.GetHeight(), "geometry": body.geometry.model_dump()}

    @app.post("/api/v1/series/{series_id}/workbench/source", tags=["workbench"])
    def source_mask(series_id: str, body: Draft, request: Request):
        if body.slices:
            raise ServiceError(422, "Source loading does not accept edit patches")
        _, mask, report, _ = _prepare(request.app.state.repository, series_id, body)
        values = sitk.GetArrayViewFromImage(mask)
        return {"packed_bits_zyx_base64": base64.b64encode(np.packbits(values.ravel(), bitorder="little")).decode(),
                "geometry": body.geometry.model_dump(), "report": report, "persisted": False}

    @app.post("/api/v1/series/{series_id}/workbench/scene3d", tags=["workbench"])
    def scene(series_id: str, body: Draft, request: Request, slice_index: int = 0,
              window_level: float = 50, window_width: float = 350):
        image, mask, report, _ = _prepare(request.app.state.repository, series_id, body)
        try:
            result = build_scene(image, mask, slice_index=slice_index,
                                 window_level=window_level, window_width=window_width)
        except ValueError as exc:
            raise ServiceError(422, "Cannot build preview from this mask and geometry") from exc
        result["review_target"] = report["target"]
        result["persisted"] = False
        return result

    @app.post("/api/v1/series/{series_id}/workbench/save", tags=["workbench"])
    def save(series_id: str, body: Commit, request: Request):
        return _commit(request.app.state.repository, series_id, body, secret)

    @app.get("/api/v1/series/{series_id}/workbench/results", tags=["workbench"])
    def results(series_id: str, request: Request):
        repository = request.app.state.repository
        get_series(repository, series_id)
        with repository._connect() as db:
            rows = db.execute("SELECT * FROM workbench_results WHERE series_id=? ORDER BY created_at", (series_id,)).fetchall()
        return {"items": [_public(row) for row in rows]}
