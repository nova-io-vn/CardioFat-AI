"""Framework-neutral segmentation model adapter contract."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

import numpy as np


class SegmentationModelAdapter(Protocol):
    """Adapter consumes normalized float32 ZYX arrays and returns class scores CZYX."""

    def load(
        self,
        *,
        weight_path: Path | None,
        device: str,
        configuration: dict[str, Any],
    ) -> None:
        """Load resources explicitly; implementations must never download weights."""

    def predict_scores(
        self, volume_zyx: np.ndarray, parameters: dict[str, Any]
    ) -> np.ndarray:
        """Return finite class scores with shape (classes, z, y, x)."""
