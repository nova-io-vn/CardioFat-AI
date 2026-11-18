"""Export every validated technical series to a new private HU-volume revision."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import SimpleITK as sitk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardiofat.dicom.loader import load_series
from cardiofat.dicom.series_discovery import discover_series
from cardiofat.roi.validation import geometries_match


def export_volumes(source: Path, destination: Path) -> dict:
    """Retain source geometry and HU exactly; never reapply rescale or repair geometry."""
    if destination.exists() or destination.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Use a new private output directory outside the repository")
    if destination.resolve().is_relative_to(source.resolve()):
        raise ValueError("Do not export into the input directory")
    discovery = discover_series(source)
    destination.mkdir(parents=True)
    records = []
    for index, series in enumerate(discovery.series, 1):
        case_id = f"vl-full-{index:03d}"
        record = {"case_id": case_id}
        try:
            volume = load_series(series)
            clean = sitk.GetImageFromArray(volume.hu_array_zyx)
            clean.CopyInformation(volume.image)
            path = destination / f"{case_id}_hu.mha"
            sitk.WriteImage(clean, str(path), True)
            restored = sitk.ReadImage(str(path))
            if not geometries_match(clean, restored) or not np.array_equal(
                sitk.GetArrayFromImage(restored), volume.hu_array_zyx
            ):
                raise ValueError("HU/geometry read-back failed")
            record.update(status="VERIFIED", source_slices=len(volume.source_files),
                          dimensions_xyz=clean.GetSize(), spacing_xyz_mm=clean.GetSpacing(),
                          origin_lps_mm=clean.GetOrigin(), direction=clean.GetDirection(),
                          source_sha256=[hashlib.sha256(p.read_bytes()).hexdigest() for p in volume.source_files],
                          hu_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          hu_status="RESCALE_APPLIED_ONCE_BY_PHASE1")
        except Exception as exc:  # noqa: BLE001 - never publish raw paths/tags
            record.update(status="REFUSED", error_type=type(exc).__name__)
        records.append(record)
    report = {"format": "cardiofat-private-hu-v1", "cases": records,
              "clinical_status": "NOT_VALIDATED", "rescale_applied_on_export": False}
    (destination / "HU_MANIFEST.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    result = export_volumes(args.source, args.destination)
    print(json.dumps({"verified_cases": sum(c["status"] == "VERIFIED" for c in result["cases"]),
                      "refused_cases": sum(c["status"] == "REFUSED" for c in result["cases"])}))
