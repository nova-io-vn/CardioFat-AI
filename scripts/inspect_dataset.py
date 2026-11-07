"""Run read-only Phase 2 inspection and write anonymized Markdown reports."""

from __future__ import annotations

import argparse
from pathlib import Path

from cardiofat.dataset.correspondence import assess_filename_correspondence
from cardiofat.dataset.dicom_inspector import inspect_dicom_directory
from cardiofat.dataset.ground_truth_inspector import (
    GROUND_TRUTH_CATEGORIES,
    inspect_ground_truth,
)
from cardiofat.dataset.image_inspector import inspect_image_category
from cardiofat.dataset.inventory import inventory_dataset
from cardiofat.dataset.quality_control import build_quality_issues
from cardiofat.dataset.reports import (
    render_dicom,
    render_ground_truth,
    render_images,
    render_inventory,
    render_quality,
    render_summary,
)


def resolve_dataset_root(explicit: str | None) -> Path:
    if explicit:
        root = Path(explicit)
        if not root.is_dir():
            raise NotADirectoryError("Specified dataset root is unavailable")
        return root
    candidates = [Path(name) for name in ("dataset", "datasets") if Path(name).is_dir()]
    if len(candidates) != 1:
        if not candidates:
            raise FileNotFoundError("Neither dataset/ nor datasets/ exists at the project root")
        raise RuntimeError("Both dataset/ and datasets/ exist; select the verified root explicitly")
    return candidates[0]


def run(root: Path, output: Path, *, hash_bmp: bool, hash_byte_limit: int) -> None:
    inventory = inventory_dataset(root, hash_bmp_duplicates=hash_bmp,
                                  hash_byte_limit=hash_byte_limit)
    dicom = inspect_dicom_directory(root / "Dicom-Originals")
    image_categories = ("FatImages", *GROUND_TRUTH_CATEGORIES)
    images = tuple(inspect_image_category(root / category, category)
                   for category in image_categories)
    findings = inspect_ground_truth(root)
    droot = root / "Dicom-Originals"
    correspondences = tuple(
        (category, assess_filename_correspondence(droot, root / category))
        for category in ("FatImages", *GROUND_TRUTH_CATEGORIES)
    )
    issues = build_quality_issues(inventory, dicom, images, correspondences[0][1])
    reports = {
        "DATASET_INVENTORY.md": render_inventory(inventory),
        "DICOM_INSPECTION.md": render_dicom(dicom),
        "IMAGE_INSPECTION.md": render_images(images),
        "GROUND_TRUTH_ANALYSIS.md": render_ground_truth(findings, correspondences),
        "DATA_QUALITY_REPORT.md": render_quality(issues),
        "PHASE2_SUMMARY.md": render_summary(
            inventory.root_label, inventory, dicom, images, findings, correspondences, issues
        ),
    }
    output.mkdir(parents=True, exist_ok=True)
    for name, content in reports.items():
        (output / name).write_text(content, encoding="utf-8")
    print(f"Dataset categories inspected: {len(inventory.categories)}")
    print(f"DICOM files: {dicom.candidate_files}; readable headers: {dicom.readable_headers}; series: {dicom.series}")
    print(f"BMP categories inspected: {len(images)}; readable files: {sum(item.readable_count for item in images)}")
    print(f"Reports written: {len(reports)} under {output.as_posix()}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", help="Dataset root; defaults to the unique root-level dataset(s) folder")
    parser.add_argument("--output", default="reports/phase2", help="Output directory for anonymized Markdown reports")
    parser.add_argument("--hash-bmp-duplicates", action="store_true",
                        help="Compute SHA-256 for BMP files only if under the byte limit")
    parser.add_argument("--hash-byte-limit", type=int, default=3_000_000_000)
    args = parser.parse_args()
    root = resolve_dataset_root(args.dataset_root)
    run(root, Path(args.output), hash_bmp=args.hash_bmp_duplicates,
        hash_byte_limit=args.hash_byte_limit)


if __name__ == "__main__":
    main()
