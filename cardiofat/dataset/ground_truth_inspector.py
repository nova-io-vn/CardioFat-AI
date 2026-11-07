"""Ground Truth appearance analysis; semantics remain unknown without protocol."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .image_inspector import ImageCategoryInspection, inspect_image_category

GROUND_TRUTH_CATEGORIES = (
    "GroundTruth-CombinedRange",
    "GroundTruth-HigherRange",
    "GroundTruth-FatRange",
)


@dataclass(frozen=True)
class GroundTruthFinding:
    category: str
    verification_status: str
    observed_representation: str
    semantic_interpretation: str
    training_eligibility: str
    evaluation_eligibility: str
    image_inspection: ImageCategoryInspection


def inspect_ground_truth(root: str | Path) -> tuple[GroundTruthFinding, ...]:
    """Inspect pixel representation but do not infer anatomical label meaning."""
    findings = []
    for category in GROUND_TRUTH_CATEGORIES:
        details = inspect_image_category(Path(root) / category, category)
        if details.readable_count == 0:
            representation = "UNKNOWN — no readable BMP files"
        else:
            representation = (
                "PARTIALLY_VERIFIED — encoding modes "
                + ", ".join(f"{mode}={count}" for mode, count in details.modes)
                + "; bit depths "
                + ", ".join(f"{depth}={count}" for depth, count in details.bit_depths)
                + "; observed appearances "
                + ", ".join(f"{kind}={count}" for kind, count in details.appearance_counts)
                + f"; maximum unique pixel values/colors in one file={details.unique_value_count_max}"
            )
        findings.append(GroundTruthFinding(
            category=category,
            verification_status="UNKNOWN",
            observed_representation=representation,
            semantic_interpretation="UNKNOWN — no verified annotation protocol or label mapping inspected",
            training_eligibility="NOT APPROVED — semantics, provenance, and alignment are unverified",
            evaluation_eligibility="NOT APPROVED — independent reference eligibility is unverified",
            image_inspection=details,
        ))
    return tuple(findings)
