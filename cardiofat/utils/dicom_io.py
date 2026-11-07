"""DICOM reader wrapper that prevents parser warnings from leaking tag values."""

from __future__ import annotations

import logging
import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pydicom


@contextmanager
def suppress_dicom_warnings() -> Iterator[None]:
    """Temporarily suppress raw pydicom warnings, including logger output."""
    pydicom_logger = logging.getLogger("pydicom")

    class _DiscardPydicomRecord(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            return False

    log_filter = _DiscardPydicomRecord()
    pydicom_logger.addFilter(log_filter)
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=UserWarning, module=r"pydicom(?:\.|$)")
            yield
    finally:
        pydicom_logger.removeFilter(log_filter)


def read_dicom(path: str | Path, **kwargs: Any):
    """Read a DICOM file without printing parser warnings that may contain tags."""
    with suppress_dicom_warnings():
        return pydicom.dcmread(path, **kwargs)
