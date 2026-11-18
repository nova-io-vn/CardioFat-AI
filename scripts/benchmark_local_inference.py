"""Time the real registered model on synthetic CT only; never reads patient data."""
from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np
import SimpleITK as sitk
import torch

from cardiofat.inference.local_model import registry_from_config
from cardiofat.inference.pipeline import InferenceRequest, run_inference


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--slices", type=int, default=48)
    args = parser.parse_args()
    if not 2 <= args.slices <= 128:
        parser.error("Synthetic benchmark slice count must be between 2 and 128")
    if args.output.exists():
        parser.error("Choose a new output report; existing results will not be overwritten")
    torch.set_num_threads(4)
    if args.device == "cuda":
        if not torch.cuda.is_available():
            parser.error("The installed PyTorch runtime cannot use CUDA")
        # Execute an actual kernel, not merely a driver enumeration.
        probe = torch.ones((64, 64), device="cuda")
        assert float((probe @ probe)[0, 0]) == 64.0
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
    y, x = np.ogrid[:512, :512]
    radius = ((x - 256) / 200) ** 2 + ((y - 256) / 180) ** 2
    plane = np.full((512, 512), -1000, dtype=np.float32)
    plane[radius < 1] = 35
    plane[radius < .3] = -90
    image = sitk.GetImageFromArray(np.repeat(plane[None], args.slices, axis=0))
    image.SetSpacing((.3515625, .3515625, 3.0))
    image.SetOrigin((11, -7, 25))
    start = perf_counter()
    registry = registry_from_config(args.model_config)
    metadata, adapter = registry.load("cardiofat-eat-pilot20", args.device)
    load_seconds = perf_counter() - start
    records = []
    for index in range(2):
        start = perf_counter()
        result = run_inference(
            image, adapter, metadata,
            InferenceRequest(input_is_hu=True, hu_status="RESCALE_APPLIED_ONCE_BY_PHASE1"),
            source_reference="synthetic-512-benchmark", device=args.device,
        )
        if args.device == "cuda":
            torch.cuda.synchronize()
        assert result.mask.GetSize() == image.GetSize()
        assert result.mask.GetSpacing() == image.GetSpacing()
        assert result.mask.GetOrigin() == image.GetOrigin()
        assert result.mask.GetDirection() == image.GetDirection()
        records.append({"run": index + 1, "inference_and_quantification_seconds": perf_counter() - start,
                        "volume_ml": result.measurement.volume_ml,
                        "geometry_check": "PASSED"})
        print(json.dumps(records[-1]), flush=True)
    report = {
        "timestamp_utc": datetime.now(UTC).isoformat(), "fixture": "SYNTHETIC_NOT_PATIENT_CT",
        "shape_zyx": [args.slices, 512, 512], "spacing_xyz_mm": list(image.GetSpacing()),
        "torch": torch.__version__, "cuda_build": torch.version.cuda, "device": args.device,
        "gpu": torch.cuda.get_device_name(0) if args.device == "cuda" else None,
        "model_load_and_integrity_seconds": load_seconds, "runs": records,
        "peak_cuda_allocated_mib": torch.cuda.max_memory_allocated() / 1024 ** 2 if args.device == "cuda" else None,
        "clinical_status": "NOT_VALIDATED",
        "scope": "Excludes DICOM import, queue, persistence, rendering; synthetic geometry only, not accuracy",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
