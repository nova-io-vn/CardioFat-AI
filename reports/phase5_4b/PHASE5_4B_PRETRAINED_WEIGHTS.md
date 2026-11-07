# Phase 5.4B — Pretrained Weights and Rights

No file was downloaded or inspected locally. Status below is based on public paper, repository, and artifact metadata pages checked on 2026-11-07.

| Candidate | Weight status found | Weight provenance/license | Decision |
|---|---|---|---|
| He et al. 2020 3D attention U-Net for direct EAT | No public checkpoint or official repository identified in this review | Unknown; paper results cannot establish redistribution rights | Not available for registration |
| Hoori et al. 2021 DeepLab v3+ plus postprocessing | No public checkpoint or official repository identified in this review | Unknown | Not available for registration |
| Theis et al. 2024 EAT Assessment | Weights are described as shareable for research on request; not a public download | Research-only access statement; would require direct author permission and artifact terms. Repository source code is Apache-2.0, which does not automatically license weights/data | Not presently available; single-slice workflow also does not satisfy whole-volume need |
| U-Net Family LDCT experiments | Public code/config files are visible; no trained checkpoint appears in the listed files | No repository license file visible; trained checkpoint rights unknown | Do not use weights; obtain rights/artifacts before any evaluation |
| 2025 multicentre NCCT U-Net++ pericardium pipeline | No public code/checkpoint identified in this review | Paper open-access license does not prove weights are released or licensed | No usable checkpoint found |
| DeepHeartSeg release | Zenodo lists one 331 MB ZIP release; repository README says sample CT/masks and pipeline model weights are in the release/repository | GitHub page displays MIT, but README says research reproducibility, not clinical care or commercial use; Zenodo's visible license field is blank. Exact weight files, model targets, and terms require author clarification | Do not register or redistribute; potential research review only after rights and target verification |
| TotalSegmentator trunk_cavities | Official software obtains task weights through its package; task is listed with a pericardium class | Main software Apache-2.0. Verify the precise task model's license and version at the time of acquisition; this output remains pericardium, not EAT | Only a potential auxiliary pericardium model; not an EAT checkpoint |
| nnU-Net / MONAI | Frameworks do not supply EAT weights by virtue of installation | Framework license does not confer license to third-party model artifacts | Training frameworks only; no EAT checkpoint |

## Artifact acceptance checklist for any future candidate

Before a model can be added as AVAILABLE in the local registry, obtain and record:

1. Exact artifact URL/source, release/version, download date and cryptographic SHA-256.
2. Written weight license/permission distinct from the source-code license, including research, redistribution, and commercial scope as applicable.
3. Model card and paper describing training cohort, modality/acquisition, label definitions, preprocessing, input/output shape, and reported evaluation.
4. Exact output target: EAT, pericardium, heart, or general fat. Do not encode a proxy as an EAT target.
5. Framework/runtime and supported Python/PyTorch versions.
6. Input spacing/orientation/intensity requirements and complete inverse spatial transform.
7. Whether weights are complete, reproducible, and free of patient data.
8. Expert-confirmed target protocol and authorized independent reference data before local accuracy evaluation.

The Phase 5.4A registry can store weight path, checksum, source, license string, model version/configuration and device support, but its fields do not independently verify the legal meaning of a license or that a checkpoint really matches the claimed task. Human provenance review remains required.
