"""Simple binary mask metrics with an explicit empty-mask policy."""

from __future__ import annotations

from typing import Literal

import numpy as np
import SimpleITK as sitk

from cardiofat.roi.validation import geometries_match, has_valid_geometry

EmptyMaskPolicy = Literal["raise", "nan", "zero"]


def binary_metrics(
    prediction: sitk.Image,
    reference: sitk.Image,
    *,
    empty_mask_policy: EmptyMaskPolicy,
) -> dict[str, float]:
    """Return Dice and IoU without assigning an implicit both-empty score."""
    if empty_mask_policy not in {"raise", "nan", "zero"}:
        raise ValueError("empty_mask_policy must be raise, nan, or zero")
    if (not has_valid_geometry(prediction) or not has_valid_geometry(reference)
            or not geometries_match(prediction, reference)):
        raise ValueError("Prediction and reference mask geometry mismatch")
    pred = sitk.GetArrayViewFromImage(prediction) != 0
    ref = sitk.GetArrayViewFromImage(reference) != 0
    pred_count, ref_count = int(pred.sum()), int(ref.sum())
    if pred_count == 0 and ref_count == 0:
        if empty_mask_policy == "raise":
            raise ValueError("Both masks are empty; explicit metric policy required")
        value = float("nan") if empty_mask_policy == "nan" else 0.0
        return {"dice": value, "iou": value}
    intersection = int(np.count_nonzero(pred & ref))
    union = pred_count + ref_count - intersection
    return {"dice": 2.0 * intersection / (pred_count + ref_count),
            "iou": intersection / union}
