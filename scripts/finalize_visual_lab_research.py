"""Create an explicitly partial-label research pilot; no training or upload."""

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

import numpy as np
import SimpleITK as sitk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardiofat.training.preparation import TrainingCase, export_nnunet_dataset


def finalize(qa_root: Path, destination: Path):
    qa = json.loads((qa_root / "qa.json").read_text(encoding="utf-8"))
    accepted = [c for c in qa["cases"] if c.get("all_slices_matched") and c.get("source_files_unchanged")]
    if len(accepted) != 4 or len({c.get("patient_group") for c in accepted}) != 4:
        raise ValueError("This reviewed pilot plan requires exactly four distinct source patient groups")
    # Fixed before any training; no metric-driven selection or slice randomization.
    order = sorted(c["case_id"] for c in accepted)
    random.Random(20261107).shuffle(order)
    partitions = {name: "training" if i < 2 else "validation" if i == 2 else "test"
                  for i, name in enumerate(order)}
    cases = []
    for record in accepted:
        case_id = record["case_id"]
        image = sitk.ReadImage(str(qa_root / case_id / "hu.mha"))
        lower = sitk.ReadImage(str(qa_root / case_id / "red_certain.mha"))
        uncertain = sitk.ReadImage(str(qa_root / case_id / "uncertain.mha"))
        values = sitk.GetArrayFromImage(lower).astype(np.uint8)
        values[sitk.GetArrayViewFromImage(uncertain) > 0] = 2
        labels = sitk.GetImageFromArray(values)
        labels.CopyInformation(image)
        cases.append(TrainingCase(
            case_id, record["patient_group"], partitions[case_id], image, labels,
            "vl-mixed-ignore-v1", "exact-integer-translation-v2", True, True, True,
            "RESCALE_APPLIED_ONCE_BY_PHASE1", ignore_label=2,
        ))
    result = export_nnunet_dataset(cases, destination)
    plan = {"version": "vl-pilot-split-v1", "purpose": "RESEARCH_FEASIBILITY_ONLY",
            "seed": 20261107, "clinical_validation": "NOT_VALIDATED",
            "source_qa_sha256": hashlib.sha256((qa_root / "qa.json").read_bytes()).hexdigest(),
            "annotation_confirmation": "USER_REPORTED_PHYSICIAN_CONFIRMATION",
            "patient_group_basis": "HMAC_SOURCE_PATIENT_ID; not independent identity adjudication",
            "label_policy": "0 background;1 pure red EAT;2 red-bearing mixed colors ignored",
            "full_volume_benchmark_eligible": False,
            "assignments": [{"case_id": c.case_id, "patient_group": c.patient_group,
                             "partition": c.partition} for c in cases],
            "excluded_cases": [{"case_id": c["case_id"], "reason": c["status"]}
                               for c in qa["cases"] if not c.get("all_slices_matched")]}
    (result / "pilot_split_manifest.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qa_root", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--accept-research-ignore-policy-v1", action="store_true", required=True)
    args = parser.parse_args()
    if args.destination.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error("Write medical datasets outside the repository")
    plan = finalize(args.qa_root, args.destination)
    print(json.dumps({"cases": len(plan["assignments"]), "train": 2, "validation": 1, "test": 1,
                      "research_partial_labels_only": True, "training_executed": False}))


if __name__ == "__main__":
    main()
