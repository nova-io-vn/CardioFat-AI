"""Background inference jobs that keep CT API and viewer requests responsive."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from time import perf_counter

from cardiofat.inference.models import ModelMetadata
from cardiofat.inference.pipeline import InferenceRequest, run_inference
from cardiofat.inference.progress import progress_record
from cardiofat.inference.registry import ModelRegistry, ModelRegistryError

from .repository import Repository
from .services import ServiceError


class InferenceJobManager:
    """Submit immutable AI runs and persist their status/results in local storage."""

    def __init__(self, repository: Repository, registry: ModelRegistry | None = None) -> None:
        self.repository = repository
        self.registry = registry or ModelRegistry(repository.root / "model-weights")
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="cardiofat-inference")

    def list_models(self) -> list[dict[str, object]]:
        return [self.public_model(item) for item in self.registry.list_metadata()]

    @staticmethod
    def public_model(metadata: ModelMetadata) -> dict[str, object]:
        return {
            "model_id": metadata.model_id,
            "name": metadata.name,
            "version": metadata.version,
            "architecture": metadata.architecture,
            "status": metadata.status.value,
            "runnable": bool(metadata.weight_path and metadata.weight_sha256
                             and metadata.status.value != "DISABLED"),
            "output_labels": list(metadata.output_labels),
            "target_label": metadata.target_label,
            "segmentation_type": metadata.segmentation_type,
            "source": metadata.source,
            "license": metadata.license,
            "supported_devices": list(metadata.supported_devices),
            "input_requirements": metadata.input_requirements,
            "preprocessing": metadata.preprocessing,
            "configuration": metadata.configuration,
            "clinical_status": "NOT_VALIDATED",
            "weights_path_exposed": False,
        }

    def start(
        self,
        series_id: str,
        model_id: str,
        device: str,
        request: InferenceRequest,
    ) -> dict[str, object]:
        try:
            metadata = self.registry.get_metadata(model_id)
        except ModelRegistryError as exc:
            raise ServiceError(404, "Model is not registered") from exc
        if metadata.status.value == "DISABLED":
            raise ServiceError(409, "Model is disabled")
        if device not in {"cpu", "cuda"} or device not in metadata.supported_devices:
            raise ServiceError(422, "Requested inference device is unsupported by this model")
        if self.repository.get_series(series_id) is None:
            raise ServiceError(404, "CT series not found")
        config = {
            "preprocessing": asdict(request.preprocessing),
            "patch": asdict(request.patch) if request.patch else None,
            "parameters": dict(request.parameters),
            "input_is_hu": request.input_is_hu,
            "hu_status": request.hu_status,
        }
        record = self.repository.create_ai_inference(series_id, model_id, device, config)
        self._pool.submit(self._run, record["id"], series_id, model_id, device, request)
        return record

    def _run(
        self,
        inference_id: str,
        series_id: str,
        model_id: str,
        device: str,
        request: InferenceRequest,
    ) -> None:
        started = perf_counter()
        self.repository.update_ai_inference(inference_id, "RUNNING", {})
        last_update = 0.0
        last_stage = ""
        last_percent = 0

        def report(stage: str, completed: int | None = None, total: int | None = None) -> None:
            nonlocal last_update, last_stage, last_percent
            record = progress_record(stage, completed, total)
            record["percent"] = max(last_percent, record["percent"])
            now = perf_counter()
            if stage == last_stage and now - last_update < .2 and completed != total:
                return
            self.repository.update_ai_inference(inference_id, "RUNNING", {"progress": record})
            last_update, last_stage, last_percent = now, stage, record["percent"]

        try:
            report("READING_CT")
            series = self.repository.get_series(series_id)
            if series is None:
                raise ValueError("Source series is unavailable")
            image = self.repository.read_image(series["volume_file"])
            load_started = perf_counter()
            report("LOADING_MODEL")
            metadata, adapter = self.registry.load(model_id, device)
            load_seconds = perf_counter() - load_started
            inference_started = perf_counter()
            result = run_inference(
                image, adapter, metadata, request, source_reference=series_id, device=device, progress=report,
            )
            result.metadata.update({
                "progress": progress_record("COMPLETED"),
                "model_load_seconds": load_seconds,
                "inference_and_quantification_seconds": perf_counter() - inference_started,
                "job_processing_seconds": perf_counter() - started,
                "timing_scope": "WORKER_START_TO_RESULT_BEFORE_PERSISTENCE_EXCLUDES_IMPORT_AND_QUEUE",
            })
            report("SAVING")
            self.repository.update_ai_inference(
                inference_id, "COMPLETED", result.metadata, result.mask,
            )
        except Exception:  # noqa: BLE001 - stored error must never contain paths or tags
            self.repository.update_ai_inference(inference_id, "FAILED", {
                "error_code": "INFERENCE_FAILED",
                "error_message": "Inference failed; details are intentionally sanitized.",
                "review_status": "PENDING_REVIEW",
                "expert_status": "UNVERIFIED",
                "clinical_status": "NOT_VALIDATED",
            })

    def shutdown(self) -> None:
        self._pool.shutdown(wait=True, cancel_futures=False)

    def get(self, inference_id: str) -> dict[str, object] | None:
        record = self.repository.get_ai_inference(inference_id)
        if not record:
            return None
        return {key: value for key, value in record.items() if key != "mask_file"}

    def list_for_series(self, series_id: str) -> list[dict[str, object]]:
        return [{key: value for key, value in item.items() if key != "mask_file"}
                for item in self.repository.list_ai_inferences(series_id)]
