"""Pairwise inter-annotator agreement on a confirmed common physical grid."""

from __future__ import annotations

import json
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Literal

import numpy as np
import SimpleITK as sitk
from scipy import ndimage

from cardiofat.segmentation.volume import measure_mask_volume

from .models import Annotation, AnnotationStatus
from .validation import validate_annotation

EmptyPolicy = Literal["raise", "undefined"]


@dataclass(frozen=True)
class PairAgreement:
    case_id: str
    protocol_version: str
    left_annotator: str
    left_annotation_id: str
    left_version: int
    left_voxel_count: int
    left_volume_ml: float | None
    right_annotator: str
    right_annotation_id: str
    right_version: int
    right_voxel_count: int
    right_volume_ml: float | None
    dice: float | None
    iou: float | None
    absolute_volume_difference_ml: float | None
    relative_volume_difference_percent: float | None
    mean_surface_distance_mm: float | None
    hd95_mm: float | None
    status: str
    notes: tuple[str, ...]


def compare_annotations(
    annotations: list[Annotation] | tuple[Annotation, ...],
    source_ct: sitk.Image,
    *,
    empty_policy: EmptyPolicy = "undefined",
    source_ct_confirmed: bool = False,
) -> tuple[PairAgreement, ...]:
    """Compute pairwise agreement; reject cross-case/protocol/grid comparisons.

    Relative volume difference is symmetric: absolute difference divided by
    the mean of the two volumes, expressed as percent. Empty overlap/surface
    cases return undefined metrics by default, never an implicit perfect score.
    """
    if empty_policy not in {"raise", "undefined"}:
        raise ValueError("empty_policy must be 'raise' or 'undefined'")
    if not source_ct_confirmed:
        raise ValueError("Caller must confirm the source CT/case mapping before agreement analysis")
    if len(annotations) < 2:
        raise ValueError("At least two annotations are required")
    first = annotations[0]
    annotators = [annotation.reviewer_pseudonym for annotation in annotations]
    if any(value is None for value in annotators) or len(set(annotators)) != len(annotators):
        raise ValueError("Each annotation requires a distinct pseudonymous annotator identifier")
    for annotation in annotations:
        if (annotation.case_id, annotation.study_reference, annotation.series_reference,
                annotation.protocol_version) != (
                first.case_id, first.study_reference, first.series_reference, first.protocol_version):
            raise ValueError("Annotations must refer to the same case, series, and protocol version")
        if annotation.status not in {AnnotationStatus.PENDING_REVIEW, AnnotationStatus.EXPERT_REVIEWED}:
            raise ValueError("Draft or rejected annotations cannot enter agreement analysis")
        report = validate_annotation(annotation, source_ct)
        blocking_errors = [item for item in report.errors if item != "Annotation mask is empty"]
        if not report.physical_alignment or blocking_errors:
            raise ValueError("Annotation geometry or mask validation failed: " + "; ".join(blocking_errors))
    spacing_zyx = tuple(reversed(tuple(float(v) for v in source_ct.GetSpacing())))
    surfaces: dict[int, np.ndarray] = {}
    arrays: dict[int, np.ndarray] = {}
    for index, annotation in enumerate(annotations):
        binary = sitk.GetArrayViewFromImage(annotation.mask).astype(bool, copy=True)
        arrays[index] = binary
        if binary.any():
            surface = binary & ~ndimage.binary_erosion(
                binary, structure=ndimage.generate_binary_structure(3, 1), border_value=0
            )
            surfaces[index] = surface
    results: list[PairAgreement] = []
    for left_idx, right_idx in combinations(range(len(annotations)), 2):
        left, right = annotations[left_idx], annotations[right_idx]
        a, b = arrays[left_idx], arrays[right_idx]
        count_a, count_b = int(a.sum()), int(b.sum())
        volume_a = measure_mask_volume(left.mask, source_ct).volume_ml if count_a else 0.0
        volume_b = measure_mask_volume(right.mask, source_ct).volume_ml if count_b else 0.0
        both_empty = count_a == count_b == 0
        one_empty = (count_a == 0) != (count_b == 0)
        notes: list[str] = []
        if both_empty or one_empty:
            if empty_policy == "raise":
                raise ValueError("Empty annotation encountered; agreement undefined by requested policy")
            dice = iou = abs_diff = rel_diff = mean_surface = hd95 = None
            if one_empty:
                dice = 0.0
                iou = 0.0
                nonempty_volume = volume_a if count_a else volume_b
                abs_diff = nonempty_volume
                rel_diff = 200.0 if nonempty_volume and nonempty_volume > 0 else None
                notes.append("ONE_MASK_EMPTY; OVERLAP_IS_ZERO; SURFACE_DISTANCE_UNDEFINED")
            else:
                notes.append("BOTH_MASKS_EMPTY; METRICS_UNDEFINED")
        else:
            intersection = int(np.count_nonzero(a & b))
            union = count_a + count_b - intersection
            dice = 2.0 * intersection / (count_a + count_b)
            iou = intersection / union
            abs_diff = abs(volume_a - volume_b)
            mean_volume = (volume_a + volume_b) / 2.0
            rel_diff = abs_diff / mean_volume * 100.0 if mean_volume > 0 else None
            distance_a = ndimage.distance_transform_edt(~surfaces[left_idx], sampling=spacing_zyx)
            distance_b = ndimage.distance_transform_edt(~surfaces[right_idx], sampling=spacing_zyx)
            directed_ab = distance_b[surfaces[left_idx]]
            directed_ba = distance_a[surfaces[right_idx]]
            all_distances = np.concatenate((directed_ab, directed_ba))
            mean_surface = float(np.mean(all_distances))
            hd95 = float(np.percentile(all_distances, 95))
        results.append(PairAgreement(
            first.case_id, first.protocol_version, left.reviewer_pseudonym or "UNASSIGNED",
            left.annotation_id, left.version, count_a, volume_a,
            right.reviewer_pseudonym or "UNASSIGNED", right.annotation_id, right.version,
            count_b, volume_b, dice, iou, abs_diff, rel_diff,
            mean_surface, hd95, "UNDEFINED_EMPTY_MASK" if dice is None else "COMPUTED",
            tuple(notes),
        ))
    return tuple(results)


def write_agreement_report(results: tuple[PairAgreement, ...] | list[PairAgreement],
                           path: str | Path) -> Path:
    """Write a non-overwriting JSON pairwise report with opaque reviewer IDs."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "format": "cardiofat-annotator-agreement-v1",
        "metric_definitions": {
            "relative_volume_difference": "100 * abs(Va - Vb) / ((Va + Vb) / 2); undefined when both empty",
            "surface_distance": "Euclidean distance in mm using physical voxel spacing; direction is orthonormal",
            "hd95": "95th percentile of pooled bidirectional surface distances",
            "empty_masks": "both empty => all metrics undefined; one empty => Dice/IoU zero, surface metrics undefined",
        },
        "results": [
            {name: getattr(row, name) for name in PairAgreement.__dataclass_fields__}
            for row in results
        ],
        "clinical_interpretation": "NOT_PROVIDED; metric agreement does not establish anatomical correctness",
    }
    with target.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, allow_nan=False)
    return target
