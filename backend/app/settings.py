"""Local-only backend settings."""

from __future__ import annotations

import os
from pathlib import Path


def default_storage_dir() -> Path:
    configured = os.environ.get("CARDIOFAT_STORAGE_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "CardioFatAI"
    return Path.home() / ".local" / "share" / "cardiofat-ai"


STORAGE_DIR = default_storage_dir()
MAX_UPLOAD_BYTES = int(os.environ.get("CARDIOFAT_MAX_UPLOAD_BYTES", str(512 * 1024 * 1024)))
MAX_UPLOAD_FILES = int(os.environ.get("CARDIOFAT_MAX_UPLOAD_FILES", "5000"))
# Bounded resource limit: 256 single-frame 512x512 slices. Not a clinical criterion.
# A 188-slice CT is ~49.3M voxels and was incorrectly excluded by the old 25M default.
MAX_VOLUME_VOXELS = int(os.environ.get("CARDIOFAT_MAX_VOLUME_VOXELS", str(64 * 1024 * 1024)))
ALLOWED_WINDOW_WIDTH = (1.0, 10000.0)
ALLOWED_WINDOW_LEVEL = (-10000.0, 10000.0)


def validate_local_bind(host: str) -> None:
    """Reject non-loopback binding until an authenticated deployment is designed."""
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Unauthenticated backend must bind to loopback only")
