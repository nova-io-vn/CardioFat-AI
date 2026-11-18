"""FastAPI API shared by the browser and native desktop client."""

from __future__ import annotations

import ipaddress
import logging
import os
import uuid
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

import numpy as np
import SimpleITK as sitk
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from cardiofat.inference.registry import ModelRegistry

from .body_limit import RequestBodyLimit
from .inference_manager import InferenceJobManager
from .repository import Repository
from .schemas import (
    AIInferenceCreate,
    ExportCreate,
    HUThresholdRequest,
    MaskRevisionRequest,
    ReviewCreate,
    ReviewUpdate,
    ROIRevisionCreate,
)
from .services import (
    ServiceError,
    create_export,
    create_roi_draft,
    export_metadata,
    export_path,
    geometry_payload,
    get_series,
    get_study,
    hu_probe,
    import_dicom_uploads,
    list_studies,
    make_mask_png,
    read_mask_slice,
    run_baseline,
    start_ai_inference,
    update_roi,
    update_segmentation,
    windowed_slice_png,
)
from .settings import MAX_UPLOAD_BYTES, MAX_UPLOAD_FILES, MAX_VOLUME_VOXELS, STORAGE_DIR

logger = logging.getLogger("cardiofat.api")
ROOT = Path(__file__).resolve().parents[2]


def create_app(storage_root: str | Path | None = None, *, max_upload_bytes: int = MAX_UPLOAD_BYTES,
               max_upload_files: int = MAX_UPLOAD_FILES,
               max_volume_voxels: int = MAX_VOLUME_VOXELS,
               model_registry: ModelRegistry | None = None,
               model_config_path: str | Path | None = None) -> FastAPI:
    """Build an API app; tests can inject an isolated temporary storage root."""
    if max_volume_voxels < 1:
        raise ValueError("Volume voxel limit must be positive")
    app = FastAPI(
        title="CardioFat AI Local API",
        version="1.0.0",
        description=("Local-only API for DICOM visualization, ROI editing and "
                     "experimental baseline review. Not clinically validated."),
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.repository = Repository(storage_root or STORAGE_DIR)
    if model_registry is None:
        configured = model_config_path or os.environ.get("CARDIOFAT_MODEL_CONFIG")
        candidate = Path(configured) if configured else app.state.repository.root / "model_config.json"
        if configured or candidate.is_file():
            from cardiofat.inference.local_model import registry_from_config

            model_registry = registry_from_config(candidate)
    # Allow bounded multipart headers in addition to the configured file-byte budget.
    app.add_middleware(RequestBodyLimit, max_bytes=max_upload_bytes + 1024 * 1024)
    app.state.max_upload_bytes = max_upload_bytes
    app.state.max_upload_files = max_upload_files
    app.state.max_volume_voxels = max_volume_voxels
    app.state.inference_manager = InferenceJobManager(app.state.repository, model_registry)
    app.router.add_event_handler("shutdown", app.state.inference_manager.shutdown)

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = uuid.uuid4().hex
        request.state.request_id = request_id

        def rejected(status_code: int, message: str) -> JSONResponse:
            response = JSONResponse(status_code=status_code, content={"error": message,
                                                                      "request_id": request_id})
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Cache-Control"] = "no-store"
            return response

        host = request.url.hostname or ""
        peer_host = request.client.host if request.client else ""
        if peer_host != "testclient":
            try:
                if not ipaddress.ip_address(peer_host).is_loopback:
                    return rejected(400, "Loopback client required")
            except ValueError:
                return rejected(400, "Loopback client required")
        if host not in {"localhost", "testserver"}:
            try:
                if not ipaddress.ip_address(host).is_loopback:
                    return rejected(400, "Loopback host required")
            except ValueError:
                return rejected(400, "Loopback host required")
        origin = request.headers.get("origin")
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and origin:
            parsed_origin = urlsplit(origin)
            origin_host = parsed_origin.hostname or ""
            local_origin = origin_host in {"localhost", "testserver"}
            if not local_origin:
                try:
                    local_origin = ipaddress.ip_address(origin_host).is_loopback
                except ValueError:
                    local_origin = False
            if not local_origin or parsed_origin.netloc.lower() != request.headers.get("host", "").lower():
                return rejected(403, "Cross-origin write rejected")
        try:
            response = await call_next(request)
        except Exception as exc:  # noqa: BLE001 - response is sanitized at this boundary
            logger.error("request_failed request_id=%s error_type=%s", request_id, type(exc).__name__)
            response = JSONResponse(status_code=500, content={
                "error": "Internal server error", "request_id": request_id,
            })
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
            "connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        )
        return response

    @app.exception_handler(ServiceError)
    async def service_error_handler(request: Request, exc: ServiceError):
        return JSONResponse(status_code=exc.status_code,
                            content={"error": exc.message, "details": exc.details,
                                     "request_id": request.state.request_id})

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        # Do not echo invalid values; request bodies can contain sensitive content.
        fields = [".".join(str(part) for part in error["loc"] if part != "body")
                  for error in exc.errors()]
        return JSONResponse(status_code=422, content={
            "error": "Request validation failed", "fields": fields,
            "request_id": request.state.request_id,
        })

    @app.get("/api/v1/health", tags=["health"])
    def health():
        return {"status": "ok", "api_version": "v1", "mode": "local-only",
                "clinical_status": "NOT_VALIDATED"}

    @app.get("/api/docs", include_in_schema=False)
    def api_documentation():
        return FileResponse(ROOT / "clients" / "web" / "api.html")

    @app.post("/api/v1/studies/import", tags=["studies"])
    async def import_studies(request: Request, files: Annotated[list[UploadFile], File()]):
        return await import_dicom_uploads(
            request.app.state.repository, files,
            max_upload_bytes=request.app.state.max_upload_bytes,
            max_upload_files=request.app.state.max_upload_files,
            max_volume_voxels=request.app.state.max_volume_voxels,
        )

    @app.get("/api/v1/studies", tags=["studies"])
    def studies(request: Request):
        return {"items": list_studies(request.app.state.repository)}

    @app.get("/api/v1/studies/{study_id}", tags=["studies"])
    def study(study_id: str, request: Request):
        return get_study(request.app.state.repository, study_id)

    @app.get("/api/v1/studies/{study_id}/series", tags=["series"])
    def study_series(study_id: str, request: Request):
        get_study(request.app.state.repository, study_id)
        return {"items": request.app.state.repository.list_series(study_id)}

    @app.get("/api/v1/series/{series_id}", tags=["series"])
    def series_detail(series_id: str, request: Request):
        series, _ = get_series(request.app.state.repository, series_id)
        return {key: value for key, value in series.items() if key != "volume_file"}

    @app.get("/api/v1/series/{series_id}/geometry", tags=["series"])
    def series_geometry(series_id: str, request: Request):
        series, image = get_series(request.app.state.repository, series_id)
        return geometry_payload(series, image)

    @app.get("/api/v1/series/{series_id}/rois", tags=["roi"])
    def list_series_rois(series_id: str, request: Request):
        get_series(request.app.state.repository, series_id)
        records = request.app.state.repository.list_rois(series_id)
        return {"items": [{key: value for key, value in record.items() if key != "mask_file"}
                           for record in records]}

    @app.get("/api/v1/models", tags=["inference"])
    def list_models(request: Request):
        return {"items": request.app.state.inference_manager.list_models()}

    @app.get("/api/v1/series/{series_id}/ai-inferences", tags=["inference"])
    def list_ai_inferences(series_id: str, request: Request):
        get_series(request.app.state.repository, series_id)
        return {"items": request.app.state.inference_manager.list_for_series(series_id)}

    @app.post("/api/v1/series/{series_id}/ai-inferences", status_code=202, tags=["inference"])
    def create_ai_inference(series_id: str, body: AIInferenceCreate, request: Request):
        return start_ai_inference(request.app.state.repository, request.app.state.inference_manager,
                                  series_id, body.model_id, body.device, body.parameters)

    @app.get("/api/v1/ai-inferences/{inference_id}", tags=["inference"])
    def ai_inference(inference_id: str, request: Request):
        record = request.app.state.inference_manager.get(inference_id)
        if not record:
            raise ServiceError(404, "AI inference not found")
        return record

    @app.get("/api/v1/ai-inferences/{inference_id}/mask.png", tags=["inference"])
    def ai_inference_mask(inference_id: str, request: Request, slice_index: int):
        return Response(make_mask_png(request.app.state.repository, "ai_inference", inference_id,
                                      slice_index), media_type="image/png")

    @app.get("/api/v1/series/{series_id}/scene3d", tags=["visualization"])
    def scene3d(series_id: str, inference_id: str, request: Request,
                slice_index: int | None = None, window_level: float = 50, window_width: float = 350):
        from cardiofat.visualization.scene3d import build_scene

        repository = request.app.state.repository
        record = repository.get_ai_inference(inference_id)
        if not record:
            raise ServiceError(404, "AI inference not found")
        if record["series_id"] != series_id:
            raise ServiceError(409, "AI mask belongs to a different CT series")
        if record["status"] != "COMPLETED" or not record.get("mask_file"):
            raise ServiceError(409, "A completed AI mask is required for 3D display")
        _, image = get_series(repository, series_id)
        mask = repository.read_image(record["mask_file"])
        try:
            scene = build_scene(image, mask, slice_index=slice_index,
                                window_level=window_level, window_width=window_width)
        except ValueError as exc:
            raise ServiceError(422, str(exc)) from exc
        return {**scene, "series_id": series_id, "inference_id": inference_id,
                "model_name": record["metadata"].get("model_name"),
                "review_status": record["metadata"].get("review_status", "PENDING_REVIEW")}

    @app.get("/api/v1/series/{series_id}/segmentations", tags=["segmentation"])
    def list_series_segmentations(series_id: str, request: Request):
        get_series(request.app.state.repository, series_id)
        records = request.app.state.repository.list_segmentations(series_id)
        return {"items": [{key: value for key, value in record.items() if key != "mask_file"}
                           for record in records]}

    @app.get("/api/v1/series/{series_id}/slices", tags=["slices"])
    def series_slices(series_id: str, request: Request):
        series, image = get_series(request.app.state.repository, series_id)
        items = []
        x, y = (image.GetSize()[0] - 1) // 2, (image.GetSize()[1] - 1) // 2
        for z in range(image.GetSize()[2]):
            items.append({"index": z, "physical_lps_mm": list(image.TransformIndexToPhysicalPoint((x, y, z)))})
        return {"series_id": series_id, "count": len(items), "items": items,
                "geometry_status": series["geometry_status"]}

    @app.get("/api/v1/series/{series_id}/slices/{slice_index}", tags=["slices"])
    def slice_png(series_id: str, slice_index: int, request: Request,
                  window_level: float = 50, window_width: float = 350):
        series, image = get_series(request.app.state.repository, series_id)
        content = windowed_slice_png(image, slice_index, window_level, window_width,
                                     photometric=series["photometric_interpretation"])
        return Response(content, media_type="image/png", headers={"X-Geometry-Status": series["geometry_status"]})

    @app.get("/api/v1/series/{series_id}/probe", tags=["slices"])
    def probe(series_id: str, request: Request, x: int, y: int, z: int):
        _, image = get_series(request.app.state.repository, series_id)
        return hu_probe(image, x, y, z)

    @app.post("/api/v1/series/{series_id}/roi", tags=["roi"])
    def create_roi(series_id: str, body: ROIRevisionCreate, request: Request):
        return create_roi_draft(request.app.state.repository, series_id, body.protocol_id)

    @app.get("/api/v1/roi/{roi_id}", tags=["roi"])
    def get_roi(roi_id: str, request: Request, revision: int | None = None):
        record = request.app.state.repository.get_roi(roi_id, revision=revision)
        if not record:
            raise ServiceError(404, "ROI not found")
        return {key: value for key, value in record.items() if key != "mask_file"}

    @app.put("/api/v1/roi/{roi_id}", tags=["roi"])
    def put_roi(roi_id: str, body: MaskRevisionRequest, request: Request):
        return update_roi(request.app.state.repository, roi_id, body)

    @app.get("/api/v1/roi/{roi_id}/mask", tags=["roi"])
    def roi_mask(roi_id: str, request: Request, slice_index: int, revision: int | None = None):
        return read_mask_slice(request.app.state.repository, "roi", roi_id, slice_index, revision)

    @app.get("/api/v1/roi/{roi_id}/mask.png", tags=["roi"])
    def roi_mask_png(roi_id: str, request: Request, slice_index: int, revision: int | None = None):
        return Response(make_mask_png(request.app.state.repository, "roi", roi_id, slice_index,
                                      revision=revision, color="blue"), media_type="image/png")

    @app.get("/api/v1/roi/{roi_id}/history", tags=["roi"])
    def roi_history(roi_id: str, request: Request):
        record = request.app.state.repository.get_roi(roi_id)
        if not record:
            raise ServiceError(404, "ROI not found")
        return {"items": request.app.state.repository.list_audit(record["series_id"], "roi", roi_id)}

    @app.post("/api/v1/series/{series_id}/segmentations", tags=["segmentation"])
    def segment(series_id: str, body: HUThresholdRequest, request: Request):
        return run_baseline(request.app.state.repository, series_id, body)

    @app.get("/api/v1/segmentations/{segmentation_id}", tags=["segmentation"])
    def segmentation(segmentation_id: str, request: Request, revision: int | None = None):
        record = request.app.state.repository.get_segmentation(segmentation_id, revision=revision)
        if not record:
            raise ServiceError(404, "Segmentation not found")
        return {key: value for key, value in record.items() if key != "mask_file"}

    @app.put("/api/v1/segmentations/{segmentation_id}/mask", tags=["segmentation"])
    def edit_segmentation(segmentation_id: str, body: MaskRevisionRequest, request: Request):
        return update_segmentation(request.app.state.repository, segmentation_id, body)

    @app.get("/api/v1/segmentations/{segmentation_id}/mask", tags=["segmentation"])
    def segmentation_mask(segmentation_id: str, request: Request, slice_index: int,
                          revision: int | None = None):
        return read_mask_slice(request.app.state.repository, "segmentation", segmentation_id,
                               slice_index, revision)

    @app.get("/api/v1/segmentations/{segmentation_id}/mask.png", tags=["segmentation"])
    def segmentation_mask_png(segmentation_id: str, request: Request, slice_index: int,
                              revision: int | None = None):
        return Response(make_mask_png(request.app.state.repository, "segmentation", segmentation_id,
                                      slice_index, revision=revision), media_type="image/png")

    @app.get("/api/v1/segmentations/{segmentation_id}/history", tags=["segmentation"])
    def segmentation_history(segmentation_id: str, request: Request):
        record = request.app.state.repository.get_segmentation(segmentation_id)
        if not record:
            raise ServiceError(404, "Segmentation not found")
        return {"items": request.app.state.repository.list_audit(
            record["series_id"], "segmentation", segmentation_id)}

    def current_review_target(repository: Repository, object_type: str, object_id: str):
        if object_type == "roi":
            record = repository.get_roi(object_id)
        else:
            record = repository.get_segmentation(object_id)
        if not record:
            raise ServiceError(404, f"{object_type.title()} not found")
        return record

    def record_review(repository: Repository, object_type: str, object_id: str, action: str):
        record = current_review_target(repository, object_type, object_id)
        current_status = repository.get_workflow_status(object_type, object_id)
        allowed = {
            "DRAFT": {"BEGIN_REVIEW", "SAVE_DRAFT"},
            "IN_REVIEW": {"ACCEPT", "REJECT", "REQUEST_REVISION", "SAVE_DRAFT"},
            "REVISION_REQUESTED": {"BEGIN_REVIEW", "SAVE_DRAFT"},
            "ACCEPTED_FOR_WORKFLOW": set(),
            "REJECTED": set(),
        }
        if action not in allowed.get(current_status, set()):
            raise ServiceError(409, f"Action is not allowed from workflow state {current_status}")
        if action in {"BEGIN_REVIEW", "ACCEPT", "REJECT", "REQUEST_REVISION"}:
            series, image = get_series(repository, record["series_id"])
            del series
            mask = repository.read_image(record["mask_file"])
            count = int(np.count_nonzero(sitk.GetArrayViewFromImage(mask)))
            if count == 0:
                raise ServiceError(422, "An empty mask cannot enter human review")
            if mask.GetSize() != image.GetSize() or not np.allclose(mask.GetSpacing(), image.GetSpacing()) or not np.allclose(
                    mask.GetOrigin(), image.GetOrigin()) or not np.allclose(mask.GetDirection(), image.GetDirection()):
                raise ServiceError(409, "Mask geometry does not match CT series")
        return repository.add_review(record["series_id"], object_type, object_id,
                                     action, record["revision_id"])

    @app.post("/api/v1/reviews", tags=["review"])
    def create_review(body: ReviewCreate, request: Request):
        return record_review(request.app.state.repository, body.object_type, body.object_id, body.action)

    @app.get("/api/v1/reviews/{review_id}", tags=["review"])
    def get_review(review_id: str, request: Request):
        review = request.app.state.repository.get_review(review_id)
        if not review:
            raise ServiceError(404, "Review not found")
        return review

    @app.put("/api/v1/reviews/{review_id}", tags=["review"])
    def update_review(review_id: str, body: ReviewUpdate, request: Request):
        previous = request.app.state.repository.get_review(review_id)
        if not previous:
            raise ServiceError(404, "Review not found")
        return record_review(request.app.state.repository, previous["object_type"],
                             previous["object_id"], body.action)

    @app.get("/api/v1/series/{series_id}/reviews", tags=["review"])
    def series_reviews(series_id: str, request: Request):
        get_series(request.app.state.repository, series_id)
        return {"items": request.app.state.repository.list_reviews(series_id)}

    @app.post("/api/v1/exports", tags=["exports"])
    def create_export_route(body: ExportCreate, request: Request):
        return create_export(request.app.state.repository, body)

    @app.get("/api/v1/exports/{export_id}", tags=["exports"])
    def get_export(export_id: str, request: Request):
        return export_metadata(request.app.state.repository, export_id)

    @app.get("/api/v1/exports/{export_id}/download", tags=["exports"])
    def download_export(export_id: str, request: Request):
        path = export_path(request.app.state.repository, export_id)
        return FileResponse(path, media_type="application/zip", filename="cardiofat-export.zip")

    @app.get("/", include_in_schema=False)
    def web_client():
        return FileResponse(ROOT / "clients" / "web" / "index.html")

    app.mount("/assets", StaticFiles(directory=ROOT / "clients" / "web" / "assets"), name="web-assets")
    from .workbench import register_workbench

    register_workbench(app)
    return app


app = create_app()
