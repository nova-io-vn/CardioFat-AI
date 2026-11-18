"""Export approved, already aligned local HU/mask volumes; never start training."""

import argparse
import json
import sys
from pathlib import Path

import SimpleITK as sitk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardiofat.training.preparation import TrainingCase, export_nnunet_dataset


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Private local JSON manifest; never commit it")
    parser.add_argument("destination", type=Path, help="New nnU-Net dataset directory outside repository")
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[1]
    if args.destination.resolve().is_relative_to(repository):
        parser.error("Medical training exports must be stored outside the repository")
    try:
        payload = json.loads(args.manifest.read_text(encoding="utf-8"))
        cases = []
        for record in payload["cases"]:
            metadata = {k: v for k, v in record.items() if k not in {"hu_image", "mask"}}
            cases.append(TrainingCase(**metadata, hu_image=sitk.ReadImage(record["hu_image"]),
                                      mask=sitk.ReadImage(record["mask"])))
        export_nnunet_dataset(cases, args.destination)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError):
        print("Export refused: check readiness, geometry, split and local input files. No training started.")
        return 1
    print(f"Export completed for {len(cases)} approved cases. No training started.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
