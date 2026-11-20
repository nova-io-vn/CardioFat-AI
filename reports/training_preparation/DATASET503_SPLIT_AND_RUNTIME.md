# Dataset503 case split and processing time

The experimental 2D nnU-Net was fine-tuned for 20 epochs starting from the pilot checkpoint. The split covers 20 cases.

| Partition | Cases | Use |
|---|---:|---|
| Training | 16 | Includes ten reviewed, model-assisted masks |
| Development validation | 2 | Partially annotated source references |
| Independent test | 2 | Reserved locally and still unevaluated |

The local FP32 CUDA evaluation yielded case-mean Dice **0.84750** and IoU **0.73652**. The evaluation excluded ignored voxels. Complete-reference volume agreement and clinical performance remain unmeasured.

| Measured stage | Workload | Time |
|---|---|---:|
| Fine-tuning epochs | Kaggle T4, first epoch start to last epoch end | 67.37 min |
| Local inference and quantification | Validation case V1, 41 slices, one run | 20.86 s |
| Local inference and quantification | Validation case V2, 36 slices, one run | 18.53 s |
| Local inference and quantification | 16-slice synthetic volume, two warm runs | 5.23 s and 5.17 s |

Local runs used a GTX 1650 Ti. The fine-tuning interval excludes setup, preprocessing, queueing and final validation. Local timings exclude import, interactive review, mask correction and saving the report. A paired study with clinicians is needed to measure total turnaround and compare manual and AI-assisted review time.

![Measured Dataset503 inference and training time](DATASET503_RUNTIME.png)
