"""Application services joining the API to the existing imaging core."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import tempfile
import uuid
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import SimpleITK as sitk
from PIL import Image

from cardiofat.dicom.loader import DicomLoadError, load_series
from cardiofat.dicom.series_discovery import discover_series
from cardiofat.dicom.validation import validate_series
from cardiofat.inference.pipeline import InferenceRequest
from cardiofat.inference.preprocessing import PatchConfig, PreprocessingConfig
from cardiofat.inference.registry import ModelRegistryError
from cardiofat.roi.mask import create_empty_mask
from cardiofat.roi.models import ROI, ROISource
from cardiofat.roi.validation import ROIValidationError, require_valid_roi
from cardiofat.segmentation.threshold import ThresholdConfig, segment_by_hu
from cardiofat.segmentation.volume import measure_mask_volume
from cardiofat.utils.dicom_io import read_dicom

from .repository import Repository
from .schemas import ExportCreate, HUThresholdRequest, MaskRevisionRequest
from .settings import MAX_UPLOAD_BYTES, MAX_UPLOAD_FILES, MAX_VOLUME_VOXELS


class ServiceError(Exception):
    def __init__(self, status_code: int, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.details = details or {}


def _public_study(study: dict[str, Any]) -> dict[str, Any]:
    return {"id": study["id"], "created_at": study["created_at"],
            "series_count": study["series_count"]}


async def import_dicom_uploads(repository: Repository, uploads: list[Any], *,
                               max_upload_bytes: int = MAX_UPLOAD_BYTES,
                               max_upload_files: int = MAX_UPLOAD_FILES,
                               max_volume_voxels: int = MAX_VOLUME_VOXELS) -> dict[str, Any]:
    """Load uploaded DICOMs into anonymized local derived volumes, then discard staging copies."""
    if not uploads or len(uploads) > max_upload_files:
        raise ServiceError(413, "Upload must contain an allowed number of DICOM files")
    uploaded_bytes = 0
    with tempfile.TemporaryDirectory(prefix="cardiofat-import-") as temporary:
        staging = Path(temporary)
        for index, item in enumerate(uploads):
            # Upload names and extensions are untrusted and are never used for
            # DICOM classification, paths, grouping, or display.
            destination = staging / f"instance-{index:06d}.dcm"
            with destination.open("wb") as stream:
                while True:
                    chunk = await item.read(1024 * 1024)
                    if not chunk:
                        break
                    uploaded_bytes += len(chunk)
                    if uploaded_bytes > max_upload_bytes:
                        raise ServiceError(413, "DICOM upload exceeds the configured size limit")
                    stream.write(chunk)
        discovery = discover_series(staging)
        issues: dict[str, int] = {}
        for issue in discovery.issues:
            issues[issue.code] = issues.get(issue.code, 0) + 1

        studies: dict[str, str] = {}
        imported_series: list[dict[str, Any]] = []
        series_results: list[dict[str, Any]] = []
        valid_file_count = 0
        for group in discovery.series:
            try:
                validation = validate_series(group)
                issue_codes = sorted({item.code for item in validation.issues})
                if not validation.is_valid:
                    for code in issue_codes:
                        issues[code] = issues.get(code, 0) + 1
                    series_results.append({"status": "REJECTED", "instance_count": len(group.files),
                                           "issue_codes": issue_codes})
                    continue
                headers = [read_dicom(path, stop_before_pixels=True) for path in group.files]
                rows, columns = int(headers[0].Rows), int(headers[0].Columns)
                volume_voxels = rows * columns * len(headers)
                if volume_voxels > max_volume_voxels:
                    issues["VOLUME_SIZE_LIMIT"] = issues.get("VOLUME_SIZE_LIMIT", 0) + 1
                    series_results.append({"status": "REJECTED", "instance_count": len(group.files),
                                           "issue_codes": ["VOLUME_SIZE_LIMIT"],
                                           "volume_voxel_count": volume_voxels,
                                           "max_volume_voxels": max_volume_voxels})
                    continue
                volume = load_series(group, validation_result=validation)
                geometry = volume.image
                study_key = hashlib.sha256(group.study_instance_uid.encode("ascii")).hexdigest()
                study_id = studies.get(study_key)
                if study_id is None:
                    study_id = repository.add_study()
                    studies[study_key] = study_id
                first = read_dicom(volume.source_files[0], stop_before_pixels=True)
                metadata = {
                    "modality": "CT",
                    "slice_count": len(volume.source_files),
                    "dimensions_xyz": tuple(int(v) for v in geometry.GetSize()),
                    "spacing_xyz_mm": tuple(float(v) for v in geometry.GetSpacing()),
                    "origin_lps_mm": tuple(float(v) for v in geometry.GetOrigin()),
                    "direction_lps": tuple(float(v) for v in geometry.GetDirection()),
                    "photometric_interpretation": str(getattr(first, "PhotometricInterpretation", "MONOCHROME2")),
                    "geometry_status": "VALIDATED_BY_PHASE1",
                    "hu_status": "RESCALE_APPLIED_ONCE_BY_PHASE1",
                    "source_instance_count": len(volume.source_files),
                }
                series_id = repository.add_series(study_id, geometry, metadata)
                imported_series.append({"id": series_id, "study_id": study_id, **metadata})
                valid_file_count += len(volume.source_files)
                series_results.append({"status": "VALID", "instance_count": len(volume.source_files),
                                       "issue_codes": issue_codes, "series_id": series_id})
            except DicomLoadError as exc:
                code = ("HU_CONVERSION_METADATA_MISSING"
                        if "RescaleSlope and RescaleIntercept are required" in str(exc)
                        else "SERIES_LOAD_FAILED")
                issues[code] = issues.get(code, 0) + 1
                series_results.append({"status": "REJECTED", "instance_count": len(group.files),
                                       "issue_codes": [code]})
            except (OSError, ValueError, AttributeError, IndexError):
                issues["SERIES_LOAD_FAILED"] = issues.get("SERIES_LOAD_FAILED", 0) + 1
                series_results.append({"status": "REJECTED", "instance_count": len(group.files),
                                       "issue_codes": ["SERIES_LOAD_FAILED"]})
    rejected_file_count = max(0, len(uploads) - valid_file_count)
    if not imported_series:
        size_limited = bool(issues.get("VOLUME_SIZE_LIMIT"))
        message = ("No valid DICOM series found" if not discovery.series else
                   "No series passed DICOM geometry and pixel validation")
        if size_limited:
            message = "No CT series imported; one or more volumes exceed the configured voxel limit"
        raise ServiceError(413 if size_limited else 422, message,
                           {"uploaded_file_count": len(uploads), "valid_file_count": 0,
                            "readable_dicom_file_count": len(uploads) - discovery.non_dicom_files,
                            "rejected_file_count": len(uploads), "issue_counts": issues,
                            "series_results": series_results,
                            "max_volume_voxels": max_volume_voxels})
    return {
        "studies": [_public_study(repository.get_study(study_id))
                    for study_id in dict.fromkeys(studies.values())],
        "series": imported_series,
        "uploaded_file_count": len(uploads),
        "readable_dicom_file_count": len(uploads) - discovery.non_dicom_files,
        "valid_file_count": valid_file_count,
        "rejected_file_count": rejected_file_count,
        "valid_series_count": len(imported_series),
        "series_results": series_results,
        "uploaded_bytes": uploaded_bytes,
        "not_imported_instance_count": sum(issues.get(k, 0) for k in
                                            ("INVALID_INSTANCE_UID", "MISSING_INSTANCE_UID")),
        "issue_counts": issues,
        "warning": "Imported data remain local. The API omits DICOM identifiers and patient tags.",
    }


def start_ai_inference(repository: Repository, manager: Any, series_id: str,
                       model_id: str, device: str, parameters: dict[str, Any]) -> dict[str, Any]:
    """Create a background model job using only validated, already-rescaled HU."""
    series = repository.get_series(series_id)
    if not series:
        raise ServiceError(404, "CT series not found")
    try:
        model = manager.registry.get_metadata(model_id)
        if model.input_requirements.get("preprocessing_owner") == "adapter" and parameters:
            raise ServiceError(422, "This model requires its frozen preprocessing; caller overrides are not accepted")
        preprocessing = PreprocessingConfig(**model.preprocessing)
        patch_data = model.input_requirements.get("patch")
        patch = None
        if patch_data is not None:
            patch = PatchConfig(
                tuple(int(value) for value in patch_data["size_zyx"]),
                tuple(int(value) for value in patch_data.get("overlap_zyx", (0, 0, 0))),
            )
    except ModelRegistryError as exc:
        raise ServiceError(404, "Model is unavailable in the local registry") from exc
    except (KeyError, TypeError, ValueError) as exc:
        raise ServiceError(422, "Registered model input configuration is invalid") from exc
    hu_status = str(series.get("hu_status", ""))
    if hu_status != "RESCALE_APPLIED_ONCE_BY_PHASE1":
        raise ServiceError(409, "AI inference requires a validated Phase 1 HU volume")
    request = InferenceRequest(
        input_is_hu=True,
        hu_status=hu_status,
        preprocessing=preprocessing,
        patch=patch,
        parameters=parameters,
    )
    return manager.start(series_id, model_id, device, request)


def list_studies(repository: Repository) -> list[dict[str, Any]]:
    return [_public_study(item) for item in repository.list_studies()]


def get_study(repository: Repository, study_id: str) -> dict[str, Any]:
    item = repository.get_study(study_id)
    if not item:
        raise ServiceError(404, "Study not found")
    return _public_study(item)


def get_series(repository: Repository, series_id: str) -> tuple[dict[str, Any], sitk.Image]:
    item = repository.get_series(series_id)
    if not item:
        raise ServiceError(404, "Series not found")
    return item, repository.read_image(item["volume_file"])


def geometry_payload(series: dict[str, Any], image: sitk.Image) -> dict[str, Any]:
    return {"series_id": series["id"], "dimensions_xyz": list(image.GetSize()),
            "spacing_xyz_mm": list(image.GetSpacing()), "origin_lps_mm": list(image.GetOrigin()),
            "direction_lps": list(image.GetDirection()), "coordinate_system": "LPS",
            "slice_count": image.GetSize()[2], "geometry_status": series["geometry_status"],
            "hu_status": series["hu_status"]}


def windowed_slice_png(image: sitk.Image, z_index: int, window_level: float, window_width: float,
                       *, photometric: str = "MONOCHROME2") -> bytes:
    if not math.isfinite(window_level) or not math.isfinite(window_width) or window_width <= 0:
        raise ServiceError(422, "Window level and positive width must be finite")
    if not 0 <= z_index < image.GetSize()[2]:
        raise ServiceError(404, "Slice index is outside this series")
    plane = sitk.GetArrayViewFromImage(image)[z_index]
    low, high = window_level - window_width / 2, window_level + window_width / 2
    scaled = np.clip((plane.astype(np.float64) - low) / (high - low), 0.0, 1.0)
    pixels = np.rint(scaled * 255).astype(np.uint8)
    if photometric == "MONOCHROME1":
        pixels = 255 - pixels
    output = io.BytesIO()
    Image.fromarray(pixels, mode="L").save(output, format="PNG")
    return output.getvalue()


def hu_probe(image: sitk.Image, x: int, y: int, z: int) -> dict[str, Any]:
    size = image.GetSize()
    if any(index < 0 or index >= size[axis] for axis, index in enumerate((x, y, z))):
        raise ServiceError(422, "Voxel coordinate is outside the image")
    value = float(image.GetPixel(x, y, z))
    point = image.TransformIndexToPhysicalPoint((x, y, z))
    return {"voxel_xyz": [x, y, z], "physical_lps_mm": list(point), "hu": value,
            "hu_conversion": "Phase 1 rescale already applied; viewer performs no rescale"}


def _get_current_roi(repository: Repository, roi_id: str, image: sitk.Image) -> tuple[dict[str, Any], ROI]:
    record = repository.get_roi(roi_id)
    if not record:
        raise ServiceError(404, "ROI not found")
    mask = repository.read_image(record["mask_file"])
    roi = ROI(roi_id, mask, ROISource.MANUAL, "human-review", record["metadata"].get("protocol_id"))
    try:
        require_valid_roi(roi, image)
    except ROIValidationError as exc:
        raise ServiceError(409, "ROI geometry is invalid or does not match the CT series") from exc
    return record, roi


def create_roi_draft(repository: Repository, series_id: str, protocol_id: str | None) -> dict[str, Any]:
    _, image = get_series(repository, series_id)
    return repository.create_roi(series_id, create_empty_mask(image), protocol_id)


def read_mask_slice(repository: Repository, object_type: str, object_id: str, z_index: int,
                    revision: int | None = None) -> dict[str, Any]:
    if object_type == "roi":
        record = repository.get_roi(object_id, revision=revision)
    else:
        record = repository.get_segmentation(object_id, revision=revision)
    if not record:
        raise ServiceError(404, f"{object_type.title()} not found")
    mask = repository.read_image(record["mask_file"])
    if not 0 <= z_index < mask.GetSize()[2]:
        raise ServiceError(404, "Slice index is outside this mask")
    plane = sitk.GetArrayViewFromImage(mask)[z_index].astype(np.uint8, copy=False)
    packed = np.packbits(plane.reshape(-1), bitorder="little").tobytes()
    return {"object_id": object_id, "revision": record["revision"], "z_index": z_index,
            "width": int(mask.GetSize()[0]), "height": int(mask.GetSize()[1]),
            "packed_bits_base64": base64.b64encode(packed).decode("ascii"),
            "geometry": {"spacing_xyz_mm": list(mask.GetSpacing()),
                         "origin_lps_mm": list(mask.GetOrigin()),
                         "direction_lps": list(mask.GetDirection())}}


def _apply_mask_slice_updates(mask: sitk.Image, updates: MaskRevisionRequest) -> sitk.Image:
    array = sitk.GetArrayFromImage(mask)
    height, width = array.shape[1:]
    expected_length = (width * height + 7) // 8
    used: set[int] = set()
    for item in updates.slices:
        z = item.z_index
        if z >= array.shape[0] or z in used:
            raise ServiceError(422, "Slice update index is invalid or repeated")
        used.add(z)
        try:
            packed = base64.b64decode(item.packed_bits_base64, validate=True)
        except ValueError as exc:
            raise ServiceError(422, "Mask update contains invalid packed data") from exc
        if len(packed) != expected_length:
            raise ServiceError(422, "Mask update byte length does not match series dimensions")
        bits = np.unpackbits(np.frombuffer(packed, dtype=np.uint8), bitorder="little")
        if bits.size > width * height and np.any(bits[width * height:]):
            raise ServiceError(422, "Mask update has nonzero padding bits")
        array[z] = bits[:width * height].reshape(height, width)
    result = sitk.GetImageFromArray(array.astype(np.uint8))
    result.CopyInformation(mask)
    return result


def update_roi(repository: Repository, roi_id: str, updates: MaskRevisionRequest) -> dict[str, Any]:
    record = repository.get_roi(roi_id)
    if not record:
        raise ServiceError(404, "ROI not found")
    if record["revision"] != updates.expected_revision:
        raise ServiceError(409, "ROI revision changed; reload before saving")
    series, image = get_series(repository, record["series_id"])
    current_mask = repository.read_image(record["mask_file"])
    new_mask = _apply_mask_slice_updates(current_mask, updates)
    if not np.all(np.isin(sitk.GetArrayViewFromImage(new_mask), (0, 1))):
        raise ServiceError(422, "ROI mask must be binary")
    if not np.allclose(new_mask.GetSpacing(), image.GetSpacing()) or not np.allclose(
            new_mask.GetOrigin(), image.GetOrigin()) or not np.allclose(
            new_mask.GetDirection(), image.GetDirection()) or new_mask.GetSize() != image.GetSize():
        raise ServiceError(409, "ROI geometry does not match CT series")
    metadata = {**record["metadata"], "source": "MANUAL", "draft": True,
                "voxel_count": int(np.count_nonzero(sitk.GetArrayViewFromImage(new_mask)))}
    result = repository.add_roi_revision(roi_id, new_mask, updates.expected_revision, metadata)
    result["series_id"] = series["id"]
    result["geometry_status"] = "MATCHED"
    repository.add_review(series["id"], "roi", roi_id, "SAVE_DRAFT", result["revision_id"])
    return result


def run_baseline(repository: Repository, series_id: str, request: HUThresholdRequest) -> dict[str, Any]:
    _series, image = get_series(repository, series_id)
    roi_record = repository.get_roi(request.roi_id)
    if not roi_record or roi_record["series_id"] != series_id:
        raise ServiceError(404, "ROI for this series was not found")
    roi_mask = repository.read_image(roi_record["mask_file"])
    roi = ROI(request.roi_id, roi_mask, ROISource.MANUAL, "human-review",
              roi_record["metadata"].get("protocol_id"))
    try:
        result = segment_by_hu(
            image, roi, config=ThresholdConfig(request.lower_hu, request.upper_hu,
                                               request.postprocessing, request.iterations),
            input_is_hu=True, segmentation_id=uuid.uuid4().hex,
            input_volume_reference=series_id,
        )
    except (ValueError, ROIValidationError) as exc:
        raise ServiceError(422, "Baseline configuration or ROI is invalid") from exc
    config = dict(result.configuration)
    response = {"algorithm_name": result.algorithm_name,
                "algorithm_version": result.algorithm_version,
                "configuration": config, "voxel_count": result.voxel_count,
                "volume_mm3": result.volume_mm3, "volume_ml": result.volume_ml,
                "geometry_valid": result.geometry_valid, "warnings": list(result.warnings),
                "review_status": result.review_status.value, "status": "EXPERIMENTAL"}
    return repository.create_segmentation(series_id, request.roi_id, result.mask, config, response)


def update_segmentation(repository: Repository, segmentation_id: str,
                        updates: MaskRevisionRequest) -> dict[str, Any]:
    record = repository.get_segmentation(segmentation_id)
    if not record:
        raise ServiceError(404, "Segmentation not found")
    if record["revision"] != updates.expected_revision:
        raise ServiceError(409, "Segmentation revision changed; reload before saving")
    series, image = get_series(repository, record["series_id"])
    current = repository.read_image(record["mask_file"])
    new_mask = _apply_mask_slice_updates(current, updates)
    if not np.all(np.isin(sitk.GetArrayViewFromImage(new_mask), (0, 1))):
        raise ServiceError(422, "Segmentation mask must be binary")
    if new_mask.GetSize() != image.GetSize() or not np.allclose(
            new_mask.GetSpacing(), image.GetSpacing()) or not np.allclose(
            new_mask.GetOrigin(), image.GetOrigin()) or not np.allclose(
            new_mask.GetDirection(), image.GetDirection()):
        raise ServiceError(409, "Segmentation geometry does not match CT series")
    measurement = measure_mask_volume(new_mask, image)
    metadata = {"status": "EDITED_CANDIDATE", "voxel_count": measurement.voxel_count,
                "volume_mm3": measurement.volume_mm3, "volume_ml": measurement.volume_ml,
                "geometry_valid": measurement.status == "VALID",
                "warning": "Edited experimental mask; original baseline revision is preserved."}
    result = repository.add_segmentation_revision(segmentation_id, new_mask,
                                                  updates.expected_revision, metadata)
    result["series_id"] = series["id"]
    result["config"] = record["config"]
    result["roi_id"] = record["roi_id"]
    repository.add_review(series["id"], "segmentation", segmentation_id,
                          "SAVE_DRAFT", result["revision_id"])
    return result


def make_mask_png(repository: Repository, object_type: str, object_id: str,
                  z_index: int, *, revision: int | None = None, color: str = "red") -> bytes:
    if object_type == "roi":
        record = repository.get_roi(object_id, revision=revision)
    elif object_type == "segmentation":
        record = repository.get_segmentation(object_id, revision=revision)
    else:
        record = repository.get_ai_inference(object_id)
        if record and record["status"] != "COMPLETED":
            raise ServiceError(409, "AI inference has no completed mask")
    if not record or not record.get("mask_file"):
        raise ServiceError(404, f"{object_type.title()} not found")
    mask = repository.read_image(record["mask_file"])
    _series, image = get_series(repository, record["series_id"])
    if (mask.GetSize() != image.GetSize()
            or not np.allclose(mask.GetSpacing(), image.GetSpacing(), rtol=0, atol=1e-6)
            or not np.allclose(mask.GetOrigin(), image.GetOrigin(), rtol=0, atol=1e-5)
            or not np.allclose(mask.GetDirection(), image.GetDirection(), rtol=0, atol=1e-6)):
        raise ServiceError(409, "Mask geometry does not match CT series; overlay was not rendered")
    if not 0 <= z_index < mask.GetSize()[2]:
        raise ServiceError(404, "Slice index is outside this mask")
    plane = sitk.GetArrayViewFromImage(mask)[z_index] != 0
    rgba = np.zeros((*plane.shape, 4), dtype=np.uint8)
    rgb = (255, 60, 60) if color == "red" else (50, 150, 255)
    rgba[plane, :3] = rgb
    rgba[plane, 3] = 255
    output = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(output, format="PNG")
    return output.getvalue()


def create_export(repository: Repository, request: ExportCreate) -> dict[str, Any]:
    if request.object_type == "roi":
        record = repository.get_roi(request.object_id)
        series_id = record["series_id"] if record else None
    elif request.object_type == "segmentation":
        record = repository.get_segmentation(request.object_id)
        series_id = record["series_id"] if record else None
    else:
        record = repository.get_ai_inference(request.object_id)
        series_id = record["series_id"] if record else None
        if record and record["status"] != "COMPLETED":
            raise ServiceError(409, "Only completed AI inference can be exported")
    if not record:
        raise ServiceError(404, f"{request.object_type.title()} not found")
    export_id = uuid.uuid4().hex
    relative = f"exports/{export_id}.zip"
    archive = repository._file(relative)
    series = repository.get_series(series_id)
    assert series is not None
    if request.object_type == "roi":
        details = {"roi_metadata": record["metadata"],
                   "protocol_status": record["metadata"].get("protocol_status", "UNVERIFIED")}
    elif request.object_type == "segmentation":
        details = {"segmentation_metadata": record["metadata"],
                   "algorithm_configuration": record["config"],
                   "roi_reference": record["roi_id"]}
    else:
        details = {"inference_metadata": record["metadata"],
                   "model_configuration": record["configuration"],
                   "model_id": record["model_id"], "device": record["device"]}
    metadata = {"export_id": export_id, "object_type": request.object_type,
                "object_id": request.object_id, "revision": record.get("revision", 1),
                "series_id": series_id, "geometry": "preserved in MetaImage mask",
                "image_geometry": {key: series[key] for key in
                                    ("dimensions_xyz", "spacing_xyz_mm", "origin_lps_mm", "direction_lps")},
                "review_history": (repository.list_object_reviews(series_id, request.object_type,
                                                                   request.object_id)
                                   if request.object_type != "ai_inference" else []),
                "clinical_status": "NOT_VALIDATED", "patient_identifiers_included": False,
                **details}
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        if request.include_mask:
            mask_bytes = repository._file(record["mask_file"]).read_bytes()
            bundle.writestr("mask.mha", mask_bytes)
        bundle.writestr("manifest.json", json.dumps(metadata, indent=2).encode("utf-8"))
    repository.add_export(export_id, request.object_type, request.object_id, relative, metadata)
    return {**metadata, "download_url": f"/api/v1/exports/{export_id}/download"}


def export_metadata(repository: Repository, export_id: str) -> dict[str, Any]:
    item = repository.get_export(export_id)
    if not item:
        raise ServiceError(404, "Export not found")
    return {k: v for k, v in item.items() if k != "archive_file"} | {
        "download_url": f"/api/v1/exports/{export_id}/download"}


def export_path(repository: Repository, export_id: str) -> Path:
    item = repository.get_export(export_id)
    if not item:
        raise ServiceError(404, "Export not found")
    path = repository._file(item["archive_file"])
    if not path.is_file():
        raise ServiceError(404, "Export file is unavailable")
    return path
