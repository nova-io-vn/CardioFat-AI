"""API request schemas with bounded, non-identifying payloads."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HUThresholdRequest(StrictSchema):
    roi_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    lower_hu: float = Field(allow_inf_nan=False, ge=-10000, le=10000)
    upper_hu: float = Field(allow_inf_nan=False, ge=-10000, le=10000)
    postprocessing: Literal["none", "opening", "closing", "largest_component"] = "none"
    iterations: int = Field(default=1, ge=1, le=10)


class MaskSliceUpdate(StrictSchema):
    z_index: int = Field(ge=0)
    packed_bits_base64: str = Field(min_length=1, max_length=500_000)


class MaskRevisionRequest(StrictSchema):
    slices: list[MaskSliceUpdate] = Field(min_length=1, max_length=512)
    expected_revision: int = Field(ge=1)


class ROIRevisionCreate(StrictSchema):
    protocol_id: str | None = Field(default=None, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class ReviewCreate(StrictSchema):
    object_type: Literal["roi", "segmentation"]
    object_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    action: Literal["BEGIN_REVIEW", "ACCEPT", "REJECT", "REQUEST_REVISION", "SAVE_DRAFT"]


class ReviewUpdate(StrictSchema):
    action: Literal["BEGIN_REVIEW", "ACCEPT", "REJECT", "REQUEST_REVISION", "SAVE_DRAFT"]


class ExportCreate(StrictSchema):
    object_type: Literal["roi", "segmentation", "ai_inference"]
    object_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    include_mask: bool = True


class AIInferenceCreate(StrictSchema):
    model_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.-]+$")
    device: Literal["cpu", "cuda"] = "cpu"
    parameters: dict[str, str | int | float | bool] = Field(default_factory=dict, max_length=64)
