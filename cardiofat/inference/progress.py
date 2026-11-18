"""Progress from completed workflow stages and real inference tiles, never a timer."""
from collections.abc import Callable

ProgressCallback = Callable[[str, int | None, int | None], None]

STAGES = {
    "QUEUED": 0, "READING_CT": 1, "LOADING_MODEL": 3, "PREPROCESSING": 10,
    "PREDICTING": 10, "RESTORING_GEOMETRY": 92, "QUANTIFYING": 95,
    "SAVING": 98, "COMPLETED": 100,
}


def progress_record(stage: str, completed: int | None = None, total: int | None = None) -> dict:
    """Return explicitly weighted stage progress; this percentage is not time remaining."""
    percent = STAGES[stage]
    if completed is not None or total is not None:
        if completed is None or total is None or total <= 0 or not 0 <= completed <= total:
            raise ValueError("Invalid inference work-unit counts")
        if stage == "PREDICTING":
            percent = 10 + int(80 * completed / total)
    return {"stage": stage, "percent": percent, "completed_units": completed, "total_units": total,
            "unit": "patch" if total is not None else None,
            "basis": "WEIGHTED_WORKFLOW_STAGES_AND_COMPLETED_PATCHES", "is_eta": False}
