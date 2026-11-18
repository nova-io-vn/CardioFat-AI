"""Typed model and inference metadata without a framework dependency."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ModelStatus(StrEnum):
    EXPERIMENTAL = "EXPERIMENTAL"
    AVAILABLE = "AVAILABLE"
    DISABLED = "DISABLED"


class InferenceStatus(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


@dataclass(frozen=True)
class ModelMetadata:
    """Model card fields needed to load and safely describe a segmentation model."""

    model_id: str
    name: str
    version: str
    architecture: str
    output_labels: tuple[int, ...]
    target_label: int
    status: ModelStatus = ModelStatus.EXPERIMENTAL
    weight_path: str | None = None
    weight_sha256: str | None = None
    source: str | None = None
    license: str | None = None
    supported_devices: tuple[str, ...] = ("cpu",)
    input_requirements: dict[str, Any] = field(default_factory=dict)
    preprocessing: dict[str, Any] = field(default_factory=dict)
    configuration: dict[str, Any] = field(default_factory=dict)
    clinical_status: str = "NOT_VALIDATED"
    segmentation_type: str = "UNSPECIFIED"

    def __post_init__(self) -> None:
        if self.segmentation_type not in {"UNSPECIFIED", "EAT", "PERICARDIUM", "HEART", "GENERAL_FAT", "SYNTHETIC"}:
            raise ValueError("Unknown segmentation type")
        if self.status is ModelStatus.AVAILABLE and self.segmentation_type == "UNSPECIFIED":
            raise ValueError("AVAILABLE models require explicit segmentation type")
        if not _TOKEN.fullmatch(self.model_id):
            raise ValueError("Model ID must be a safe token")
        if not self.name.strip() or not self.version.strip() or not self.architecture.strip():
            raise ValueError("Model name, version, and architecture are required")
        if not self.output_labels or len(set(self.output_labels)) != len(self.output_labels):
            raise ValueError("Output labels must be non-empty and unique")
        if self.target_label not in self.output_labels:
            raise ValueError("Target label must be present in output labels")
        if not self.supported_devices or any(d not in {"cpu", "cuda"} for d in self.supported_devices):
            raise ValueError("Supported devices may contain only cpu and cuda")
        if self.weight_sha256 and not re.fullmatch(r"[0-9a-fA-F]{64}", self.weight_sha256):
            raise ValueError("Weight SHA-256 must contain 64 hexadecimal characters")
        if self.status is ModelStatus.AVAILABLE and not all(
            (self.weight_path, self.weight_sha256, self.source, self.license)
        ):
            raise ValueError("AVAILABLE models require weights, checksum, source, and license")
        if self.clinical_status != "NOT_VALIDATED":
            raise ValueError("Model registry cannot certify clinical validation")


@dataclass(frozen=True)
class InferenceStatusRecord:
    """Public job status and non-identifying failure information."""

    inference_id: str
    status: InferenceStatus
    error_code: str | None = None
    message: str | None = None
