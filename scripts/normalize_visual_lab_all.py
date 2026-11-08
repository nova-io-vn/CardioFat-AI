"""Recover all usable Visual Lab cases, retaining unverified slices as ignore."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import SimpleITK as sitk
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardiofat.dataset.local_review import write_local_review
from cardiofat.dataset.visual_lab_alignment import (
    find_exact_translation_fast,
    translate_plane,
)
from cardiofat.dicom.loader import load_series
from cardiofat.dicom.series_discovery import discover_series
from cardiofat.utils.dicom_io import read_dicom


def inspect_colors(rgb):
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    gray = (red == green) & (green == blue)
    pure_red = (red > 0) & (green == 0) & (blue == 0)
    pure_green = (green > 0) & (red == 0) & (blue == 0)
    known_fat = pure_red | pure_green
    labels = pure_red.astype(np.uint8)
    labels[(red > 0) & ~gray & ~pure_red] = 2
    return labels, known_fat, rgb.max(axis=2)


def recover(dataset: Path, technical_dicom: Path, destination: Path, selected_case_ids: set[str] | None = None):
    if destination.exists() or destination.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Use a new private derivative outside the repository")
    destination.mkdir(parents=True)
    fat_by_folder, gt_by_folder = {}, {}
    for category, index in (("FatImages", fat_by_folder), ("GroundTruth-CombinedRange", gt_by_folder)):
        for p in sorted((dataset / category).rglob("*")):
            if p.is_file() and p.suffix.lower() == ".bmp":
                index.setdefault(p.parent.name.casefold(), []).append(p)
    summary = {"cases": [], "training_executed": False, "originals_modified": False,
               "label_policy": "vl-mixed-and-missing-ignore-v2"}
    series_list = discover_series(technical_dicom).series
    for number, series in enumerate(series_list, 1):
        case = {"case_id": f"vl-full-{number:03d}", "slices": []}
        if selected_case_ids is not None and case["case_id"] not in selected_case_ids:
            continue
        try:
            volume = load_series(series)
            hu = volume.hu_array_zyx
            folder = volume.source_files[0].parent.name.casefold()
            fat_files = fat_by_folder.get(folder, [])
            gt_files = gt_by_folder.get(folder, [])
            fats = []
            for p in fat_files:
                with Image.open(p) as im:
                    array = np.asarray(im)
                if array.shape == hu.shape[1:] and array.ndim == 2 and np.any(array):
                    fats.append((p, array))
            anchor = None
            # A proposed offset is never sufficient: all later slice matches
            # independently require exact nonzero grayscale intensity agreement.
            case["anchor_frames_checked"] = 0
            case["anchor_search_exhaustive"] = False
            for fat_path, fat in fats:
                case["anchor_frames_checked"] += 1
                for z in range(len(hu)):
                    t = find_exact_translation_fast(hu[z], fat)
                    if (t is not None and t.candidate_unique_peak and t.matching_intensity == t.source_nonzero
                            and t.source_nonzero == t.preserved_nonzero):
                        anchor = (t.dy, t.dx)
                        break
                if anchor is not None:
                    break
            if anchor is None:
                case["anchor_search_exhaustive"] = True
                case.update(status="NO_EXACT_TRANSLATION_ANCHOR", source_slice_count=len(hu))
                summary["cases"].append(case)
                (destination / "qa.json").write_text(json.dumps(summary, indent=2))
                print(json.dumps({"case": number, "status": case["status"]}), flush=True)
                continue
            dy, dx = anchor
            expected = np.where((hu >= -200) & (hu <= -30), np.floor((hu + 200) * 1.5), 0).astype(np.uint8)
            fat_matches = {}
            for p, a in fats:
                shifted = translate_plane(a, dy, dx)
                yy, xx = np.where(shifted > 0)
                if len(yy) != np.count_nonzero(a) or len(yy) == 0:
                    continue
                sample = np.linspace(0, len(yy) - 1, min(64, len(yy)), dtype=int)
                candidate = np.flatnonzero(np.all(expected[:, yy[sample], xx[sample]] == shifted[yy[sample], xx[sample]], axis=1))
                candidate = [int(z) for z in candidate if np.array_equal(expected[z, yy, xx], shifted[yy, xx])]
                if len(candidate) == 1:
                    fat_matches.setdefault(candidate[0], []).append((p, a))
            annotations = []
            for p in gt_files:
                with Image.open(p) as im:
                    rgb = np.asarray(im)
                if rgb.shape != (*hu.shape[1:], 3):
                    continue
                labels, known, intensity = inspect_colors(rgb)
                yy, xx = np.where(known)
                if len(yy):
                    annotations.append((p, labels, yy, xx, intensity[yy, xx]))
            labels_zyx = np.full(hu.shape, 2, dtype=np.uint8)
            used_annotations = set()
            for z in range(len(hu)):
                entry = {"z": z, "status": "IGNORE_NO_UNIQUE_CORRESPONDENCE"}
                case["slices"].append(entry)
                options = fat_matches.get(z, [])
                unique_fats = {hashlib.sha256(a.tobytes()).hexdigest(): (p, a) for p, a in options}
                if len(unique_fats) != 1:
                    continue
                p, fat = next(iter(unique_fats.values()))
                matches = {}
                for gp, lab, yy, xx, vals in annotations:
                    if np.array_equal(fat[yy, xx], vals):
                        matches[hashlib.sha256(lab.tobytes()).hexdigest()] = (gp, lab)
                if len(matches) != 1:
                    continue
                _, (gp, lab) = next(iter(matches.items()))
                annotation_hash = hashlib.sha256(gp.read_bytes()).hexdigest()
                if annotation_hash in used_annotations:
                    continue
                transformed = translate_plane(lab, dy, dx)
                if np.count_nonzero(transformed) != np.count_nonzero(lab):
                    continue
                coverage = translate_plane(np.ones(lab.shape, dtype=np.uint8), dy, dx) > 0
                transformed[~coverage] = 2
                used_annotations.add(annotation_hash)
                labels_zyx[z] = transformed
                entry.update(status="EXACT_CONTENT_MATCH", dy=dy, dx=dx,
                             fat_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                             annotation_sha256=annotation_hash)
            matched = sum(s["status"] == "EXACT_CONTENT_MATCH" for s in case["slices"])
            case.update(source_slice_count=len(hu), matched_slices=matched,
                        ignored_entire_slices=len(hu)-matched,
                        foreground_voxels=int(np.count_nonzero(labels_zyx == 1)))
            if matched and case["foreground_voxels"]:
                out = destination / case["case_id"]
                out.mkdir()
                mask = sitk.GetImageFromArray(labels_zyx)
                mask.CopyInformation(volume.image)
                sitk.WriteImage(volume.image, str(out / "hu.mha"), True)
                sitk.WriteImage(mask, str(out / "labels_with_ignore.mha"), True)
                reread = sitk.ReadImage(str(out / "labels_with_ignore.mha"))
                if not np.array_equal(sitk.GetArrayFromImage(reread), labels_zyx):
                    raise ValueError("Mask read-back failed")
                ds = read_dicom(volume.source_files[0], stop_before_pixels=True)
                case["patient_group"] = str(ds.PatientID)
                case["status"] = "RESEARCH_PARTIAL_LABELS_READY"
                # Ignore includes missing slices. This is a local preview, not GT.
                write_local_review(volume.image, sitk.Cast(mask == 1, sitk.sitkUInt8),
                                   sitk.Cast(mask == 2, sitk.sitkUInt8), out / "LOCAL_REVIEW.html")
            else:
                case["status"] = "NO_VERIFIED_ANNOTATED_FOREGROUND"
        except Exception as exc:  # noqa: BLE001 - sanitize paths/tags from all errors
            case.update(status="REFUSED", error_type=type(exc).__name__)
        summary["cases"].append(case)
        (destination / "qa.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps({"case": number, "status": case["status"], "matched": case.get("matched_slices", 0)}), flush=True)
    print(json.dumps({"cases": len(summary["cases"]), "statuses": dict(Counter(c["status"] for c in summary["cases"]))}))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("technical_dicom", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--case-id", action="append", help="Recheck selected opaque case codes in a fresh revision")
    args = parser.parse_args()
    recover(args.dataset, args.technical_dicom, args.destination, set(args.case_id) if args.case_id else None)
