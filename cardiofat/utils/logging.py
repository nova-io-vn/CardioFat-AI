"""Logging helpers that avoid emitting DICOM patient identifiers."""

import logging


def get_logger(name: str) -> logging.Logger:
    """Return a named logger; callers should log safe codes, never DICOM tags."""
    return logging.getLogger(name)
