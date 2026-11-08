"""Read-only source inspection and non-overwriting, private derived pilot QA."""

import argparse
import hashlib
import hmac
import json
import secrets
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np
import SimpleITK as sitk
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardiofat.dataset.local_review import write_local_review
from cardiofat.dataset.visual_lab_alignment import (
    propose_translation,
    red_uncertainty_bounds,
    translate_plane,
)
from cardiofat.dicom.loader import load_series
from cardiofat.dicom.series_discovery import discover_series
from cardiofat.segmentation.volume import measure_mask_volume
from cardiofat.utils.dicom_io import read_dicom


def key(path: Path) -> tuple[str, str]:
    return path.parent.name.casefold(), path.stem.casefold().removesuffix("_an")


def build(dataset: Path, destination: Path) -> dict:
    """Require explicit CLI opt-in for exact-verified integer translation.

    Outputs are provisional annotation-decoding bounds, not final EAT labels.
    A series qualifies for bounds only if every source slice has a verified
    FatImages match and no red-bearing annotation pixel is clipped.
    """
    repo = Path(__file__).resolve().parents[1]
    if destination.resolve().is_relative_to(repo) or destination.exists():
        raise ValueError("Use a new private output directory outside the repository")
    destination.mkdir(parents=True)
    salt = secrets.token_bytes(32)
    (destination / "private-token-key.bin").write_bytes(salt)
    indexes = {}
    for category in ("FatImages", "GroundTruth-CombinedRange"):
        index = {}
        for p in (dataset / category).rglob("*"):
            if p.is_file() and p.suffix.lower() == ".bmp":
                if key(p) in index:
                    raise ValueError("Ambiguous normalized source keys")
                index[key(p)] = p
        indexes[category] = index
    discovery = discover_series(dataset / "Dicom-Originals")
    report = {"source": "Visual Lab Cardiac Fat Database", "status": "PROVISIONAL_QA",
              "originals_modified": False, "training_ready": False,
              "source_issue_counts": dict(Counter(i.code for i in discovery.issues)), "cases": []}
    for number, series in enumerate(discovery.series, 1):
        record = {"case_id": f"vl-case-{number:03d}", "slice_count": len(series.files),
                  "slices": [], "training_eligible": False}
        try:
            volume = load_series(series)
            image = volume.image
            arrays = {name: np.zeros_like(volume.hu_array_zyx, dtype=np.uint8)
                      for name in ("red_certain", "red_possible", "uncertain")}
            patient_ids = set()
            source_unchanged = True
            for z, p in enumerate(volume.source_files):
                before = hashlib.sha256(p.read_bytes()).hexdigest()
                ds = read_dicom(p, stop_before_pixels=True)
                patient_ids.add(str(getattr(ds, "PatientID", "")).strip())
                fat_path = indexes["FatImages"].get(key(p))
                gt_path = indexes["GroundTruth-CombinedRange"].get(key(p))
                evidence = {"z": z, "source_sha256": before}
                record["slices"].append(evidence)
                if fat_path is None or gt_path is None:
                    evidence["status"] = "MISSING_CORRESPONDENCE_CANDIDATE"
                    continue
                hashes = {q: hashlib.sha256(q.read_bytes()).hexdigest() for q in (fat_path, gt_path)}
                with Image.open(fat_path) as im:
                    fat = np.asarray(im)
                with Image.open(gt_path) as im:
                    rgb = np.asarray(im)
                t = propose_translation(volume.hu_array_zyx[z], fat)
                evidence.update(asdict(t))
                evidence["fat_sha256"], evidence["annotation_sha256"] = hashes[fat_path], hashes[gt_path]
                # Exact independent intensity agreement; never accept by Dice alone.
                accepted = (t.candidate_unique_peak and t.source_nonzero == t.preserved_nonzero
                            and t.matching_intensity == t.source_nonzero)
                lower, upper, uncertainty = red_uncertainty_bounds(rgb)
                pure_count = int(lower.sum())
                pure_matching = int(np.count_nonzero((lower > 0) & (rgb[..., 0] == fat)))
                evidence["pure_red_pixels"] = pure_count
                evidence["pure_red_matches_fat_intensity"] = pure_matching
                # Independently verify annotation-to-FatImages alignment too.
                # Matching filenames and a verified FatImages->DICOM transform
                # alone do not establish annotation correspondence.
                if pure_matching != pure_count:
                    accepted = False
                    evidence["annotation_intensity_mismatch"] = True
                shifted = [translate_plane(a, t.dy, t.dx) for a in (lower, upper, uncertainty)]
                if int(shifted[1].sum()) != int(upper.sum()):
                    accepted = False
                    evidence["clipped_red_support"] = True
                evidence["status"] = "EXACT_INTENSITY_TRANSLATION" if accepted else "REFUSED"
                if accepted:
                    for name, a in zip(arrays, shifted, strict=True):
                        arrays[name][z] = a
                source_unchanged &= hashlib.sha256(p.read_bytes()).hexdigest() == before
                source_unchanged &= all(hashlib.sha256(q.read_bytes()).hexdigest() == digest
                                        for q, digest in hashes.items())
            if len(patient_ids) == 1 and "" not in patient_ids:
                patient_id = next(iter(patient_ids))
                record["patient_group"] = "patient-" + hmac.new(salt, patient_id.encode(), "sha256").hexdigest()[:24]
                record["patient_group_basis"] = "SOURCE_PATIENT_ID; custodian identity verification pending"
            record["source_files_unchanged"] = bool(source_unchanged)
            complete = all(s["status"] == "EXACT_INTENSITY_TRANSLATION" for s in record["slices"])
            record["all_slices_matched"] = complete
            record["matched_slices"] = sum(s["status"] == "EXACT_INTENSITY_TRANSLATION" for s in record["slices"])
            if complete:
                out = destination / record["case_id"]
                out.mkdir()
                sitk.WriteImage(image, str(out / "hu.mha"), True)
                measurements = {}
                for name, a in arrays.items():
                    mask = sitk.GetImageFromArray(a)
                    mask.CopyInformation(image)
                    path = out / f"{name}.mha"
                    sitk.WriteImage(mask, str(path), True)
                    restored = sitk.ReadImage(str(path))
                    measurement = measure_mask_volume(restored, image)
                    if measurement.status != "VALID" or not np.array_equal(sitk.GetArrayFromImage(restored), a):
                        raise ValueError("Derived mask read-back validation failed")
                    measurements[name] = asdict(measurement)
                record["measurements"] = measurements
                record["status"] = "MAPPED_BUT_MIXED_COLOR_REVIEW_REQUIRED"
                # Local overlay only, never placed in reports/Git or sent externally.
                z = int(np.argmax(arrays["red_possible"].sum(axis=(1, 2))))
                gray = np.clip((volume.hu_array_zyx[z] + 200) / 500, 0, 1) * 255
                overlay = np.repeat(gray[..., None], 3, axis=2)
                for name, color in (("red_certain", (255, 0, 0)), ("uncertain", (255, 220, 0))):
                    select = arrays[name][z] > 0
                    overlay[select] = .5 * overlay[select] + .5 * np.asarray(color)
                Image.fromarray(overlay.astype(np.uint8)).save(out / "LOCAL_REVIEW_ONLY.png")
                record["overlay_slice_index"] = z
                write_local_review(image, sitk.ReadImage(str(out / "red_certain.mha")),
                                   sitk.ReadImage(str(out / "uncertain.mha")), out / "LOCAL_REVIEW.html")
            else:
                record["status"] = "INCOMPLETE_OR_MISMATCHED; NO_VOLUME"
        except Exception as exc:  # noqa: BLE001 - never expose filenames or patient tags
            record["status"] = "REFUSED; TECHNICAL_VALIDATION_FAILED"
            record["error_type"] = type(exc).__name__
        report["cases"].append(record)
        (destination / "qa.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--allow-verified-integer-translation", action="store_true", required=True)
    args = parser.parse_args()
    report = build(args.dataset, args.destination)
    print(json.dumps({"case_count": len(report["cases"]),
                      "statuses": dict(Counter(c["status"] for c in report["cases"])),
                      "training_ready": False}))


if __name__ == "__main__":
    main()
