# EXPERIMENT LOG — CARDIOFAT AI

**Document path:** `docs/evaluation/EXPERIMENT_LOG.md`  
**Project:** CardioFat AI  
**Version:** 1.0  
**Status:** Experiment Tracking Template

---

## 1. Purpose

Tài liệu này quy định cách quản lý và ghi nhận các thí nghiệm trong quá trình phát triển CardioFat AI.

Các thí nghiệm có thể bao gồm:

- DICOM loading and validation.
- HU conversion.
- Image preprocessing.
- Anatomical ROI generation.
- HU threshold selection.
- EAT segmentation.
- Deep learning training.
- Fine-tuning pretrained models.
- Postprocessing.
- Volume quantification.
- Model benchmarking.
- Clinical expert review.

Mỗi thí nghiệm phải có mã định danh riêng, cấu hình, dữ liệu sử dụng, kết quả và trạng thái.

**Nguyên tắc:** Không ghi nhận một thí nghiệm là thành công nếu chưa thực sự chạy và kiểm tra kết quả.

## 2. Experiment Management Principles

1. Mỗi thí nghiệm có một `experiment_id` duy nhất.
2. Không ghi đè kết quả của thí nghiệm cũ.
3. Mọi thay đổi cấu hình phải được ghi lại.
4. Dataset và Ground Truth phải có version.
5. Patient-level split phải được xác định trước.
6. Không sử dụng test set để tuning.
7. Không đưa metric giả vào experiment log.
8. Phải ghi nhận cả thí nghiệm thất bại.
9. Phải ghi rõ phần nào đã chạy, phần nào chưa chạy.
10. Kết quả phải có thể truy xuất về code, config, dataset và model.

## 3. Experiment ID Convention

Định dạng đề xuất:

```text
EXP-{CATEGORY}-{YYYYMMDD}-{SEQUENCE}
```

Ví dụ:

```text
EXP-DICOM-20261107-001
EXP-BASELINE-20261107-001
EXP-UNET2D-20261107-001
EXP-UNET3D-20261107-001
EXP-BENCHMARK-20261107-001
```

Category đề xuất:

| Category | Meaning |
|---|---|
| `DICOM` | DICOM loading and validation |
| `PREPROCESS` | Preprocessing |
| `ROI` | Anatomical ROI |
| `BASELINE` | HU threshold baseline |
| `UNET2D` | 2D U-Net |
| `UNET25D` | 2.5D U-Net |
| `UNET3D` | 3D U-Net |
| `UNETPP` | 3D U-Net++ |
| `FINETUNE` | Fine-tuning |
| `BENCHMARK` | Model comparison |
| `VOLUME` | Volume quantification |
| `CLINICAL` | Expert review or validation |

Ngày trong ID là ngày bắt đầu thí nghiệm.

## 4. Experiment Lifecycle

Mỗi thí nghiệm có một trong các trạng thái:

| Status | Meaning |
|---|---|
| `PLANNED` | Đã lên kế hoạch |
| `READY` | Đã chuẩn bị đủ dữ liệu và cấu hình |
| `RUNNING` | Đang thực hiện |
| `COMPLETED` | Đã chạy hoàn tất |
| `FAILED` | Chạy thất bại |
| `BLOCKED` | Bị chặn bởi vấn đề dữ liệu hoặc kỹ thuật |
| `INVALID` | Kết quả không hợp lệ |
| `REVIEWED` | Đã được xem xét |
| `ARCHIVED` | Đã lưu trữ |

Không được sử dụng `COMPLETED` để ngụ ý model đã đạt yêu cầu chất lượng. Trạng thái này chỉ thể hiện thí nghiệm đã chạy xong.

## 5. Experiment Metadata

Mỗi experiment cần có các thông tin sau:

| Field | Description |
|---|---|
| experiment_id | ID duy nhất |
| experiment_name | Tên thí nghiệm |
| category | Nhóm thí nghiệm |
| objective | Mục tiêu |
| hypothesis | Giả thuyết cần kiểm tra |
| status | Trạng thái |
| created_at | Thời gian tạo |
| started_at | Thời gian bắt đầu |
| completed_at | Thời gian kết thúc |
| owner | Người thực hiện |
| code_commit | Git commit |
| dataset_version | Version dataset |
| ground_truth_version | Version Ground Truth |
| split_version | Version data split |
| model_version | Model version |
| config_path | Đường dẫn config |
| result_path | Đường dẫn kết quả |

Không lưu thông tin định danh trực tiếp của bệnh nhân trong experiment metadata.

## 6. Dataset Tracking

### 6.1. Dataset metadata

Mỗi experiment phải ghi rõ:

- Dataset name.
- Dataset version.
- Data source.
- Number of patients.
- Number of studies.
- Number of series.
- Number of slices.
- Number of labelled cases.
- Number of excluded cases.
- Exclusion reasons.
- CT protocol.

Các số liệu chỉ được điền sau khi inventory thực tế.

### 6.2. Dataset manifest

Mỗi dataset version cần có manifest riêng.

Ví dụ:

```csv
patient_id,study_id,series_id,split,gt_version,eligible
P001,S001,CT001,train,GT-v1,true
P002,S002,CT002,validation,GT-v1,true
P003,S003,CT003,test,GT-v1,true
```

Đây là dữ liệu minh họa, không phải dữ liệu bệnh nhân thực tế.

### 6.3. Dataset integrity

Khi dataset thay đổi:

- Tăng dataset version.
- Ghi lại thay đổi.
- Ghi lại case được thêm hoặc loại.
- Không âm thầm thay đổi split.
- Không thay đổi test set sau khi xem kết quả mà không ghi nhận.

## 7. Configuration Tracking

Mỗi experiment cần lưu cấu hình độc lập.

Ví dụ cấu trúc:

```json
{
  "experiment_id": "EXP-BASELINE-YYYYMMDD-001",
  "method": "HU_THRESHOLD_ROI",
  "dataset_version": "DATASET-v1",
  "ground_truth_version": "GT-v1",
  "split_version": "SPLIT-v1",
  "input": {
    "modality": "CT",
    "format": "DICOM"
  },
  "preprocessing": {
    "hu_conversion": "DICOM_RESCALING",
    "resampling": null,
    "normalization": null
  },
  "segmentation": {
    "method": "THRESHOLD",
    "hu_min": null,
    "hu_max": null,
    "roi_source": "PENDING_VERIFICATION"
  },
  "evaluation": {
    "metrics": [
      "dice",
      "iou",
      "volume_mae"
    ]
  }
}
```

Giá trị `null` thể hiện thông số chưa được xác định. Không thay bằng giá trị phỏng đoán.

Cấu hình thực tế phải ghi lại chính xác những gì chương trình đã sử dụng.

## 8. Baseline Experiment Template

### 8.1. Experiment information

| Field | Value |
|---|---|
| Experiment ID | Pending |
| Experiment name | HU Threshold Baseline |
| Status | PLANNED |
| Objective | Establish initial EAT segmentation baseline |
| Dataset version | Pending |
| Ground Truth version | Pending |
| Code commit | Pending |
| Owner | Pending |

### 8.2. Hypothesis

HU threshold kết hợp anatomical ROI có thể tạo ra một baseline dễ kiểm tra cho EAT segmentation và volume quantification.

Đây là giả thuyết cần thực nghiệm, không phải kết quả đã được xác nhận.

### 8.3. Variables

Các biến có thể khảo sát:

- HU lower bound.
- HU upper bound.
- ROI source.
- ROI correction.
- Resampling configuration.
- Postprocessing.
- Voxel connectivity.

Chỉ thay đổi những biến được định nghĩa rõ trong từng experiment.

### 8.4. Expected outputs

- EAT candidate mask.
- Overlay image.
- Voxel count.
- EAT volume.
- Processing time.
- Error logs.
- Visual review status.

## 9. Deep Learning Experiment Template

### 9.1. Experiment information

| Field | Value |
|---|---|
| Experiment ID | Pending |
| Architecture | Pending |
| Model version | Pending |
| Initialization | Pending |
| Checkpoint | Pending |
| Dataset version | Pending |
| Ground Truth version | Pending |
| Split version | Pending |
| Training status | Not started |

### 9.2. Training configuration

| Parameter | Value |
|---|---|
| Input dimensions | Pending |
| Input channels | Pending |
| Output classes | Pending |
| Loss function | Pending |
| Optimizer | Pending |
| Learning rate | Pending |
| Batch size | Pending |
| Epochs | Pending |
| Augmentation | Pending |
| Random seed | Pending |
| Hardware | Pending |

### 9.3. Training observations

Ghi lại:

- Training loss.
- Validation loss.
- Training metrics.
- Validation metrics.
- Overfitting signs.
- Training failures.
- Checkpoint selection criteria.

Không sử dụng test metrics để chọn checkpoint.

## 10. Results Recording

### 10.1. Segmentation results

| Metric | Result |
|---|---|
| Dice | Pending |
| IoU | Pending |
| Precision | Pending |
| Recall | Pending |
| HD95 | Pending |

### 10.2. Volume results

| Metric | Result |
|---|---|
| Reference volume | Pending |
| Predicted volume | Pending |
| Absolute error | Pending |
| Relative error | Pending |
| Mean bias | Pending |

### 10.3. Runtime results

| Metric | Result |
|---|---|
| DICOM loading time | Pending |
| Preprocessing time | Pending |
| Inference time | Pending |
| Postprocessing time | Pending |
| Total runtime | Pending |
| Peak RAM | Pending |
| Peak GPU memory | Pending |

### 10.4. Result interpretation

Mỗi experiment phải trả lời:

1. Mục tiêu có đạt được không?
2. Giả thuyết có được hỗ trợ không?
3. Kết quả có hợp lệ không?
4. Có lỗi dữ liệu không?
5. Có dấu hiệu overfitting không?
6. Có khác biệt giữa các bệnh nhân không?
7. Cần làm thí nghiệm tiếp theo nào?

## 11. Failure Experiment Recording

Thí nghiệm thất bại cũng phải được lưu.

### 11.1. Failure information

| Field | Description |
|---|---|
| experiment_id | ID thí nghiệm |
| failure_type | Loại lỗi |
| error_message | Thông báo lỗi |
| affected_stage | Giai đoạn phát sinh |
| reproducible | Có tái hiện được không |
| suspected_cause | Nguyên nhân giả thuyết |
| investigation | Nội dung kiểm tra |
| resolution | Hướng xử lý |
| status | Trạng thái |

### 11.2. Failure categories

- `DICOM_READ_ERROR`
- `SERIES_MISMATCH`
- `HU_CONVERSION_ERROR`
- `GEOMETRY_ERROR`
- `MASK_ALIGNMENT_ERROR`
- `GROUND_TRUTH_ERROR`
- `OUT_OF_MEMORY`
- `MODEL_INFERENCE_ERROR`
- `METRIC_CALCULATION_ERROR`
- `DATA_LEAKAGE`
- `OTHER`

Không xóa log của experiment thất bại khi tạo experiment mới.

## 12. Experiment Comparison

Khi so sánh nhiều experiment:

- Sử dụng cùng dataset version.
- Sử dụng cùng Ground Truth version.
- Sử dụng cùng patient-level split.
- Sử dụng cùng metric implementation.
- Ghi lại preprocessing khác biệt.
- Ghi lại phần cứng và môi trường.
- Không lựa chọn kết quả thuận lợi bằng cách bỏ qua case thất bại.

Nếu các điều kiện không giống nhau, cần ghi rõ giới hạn của phép so sánh.

### Comparison table

| Experiment ID | Method | Dataset | Dice | Volume MAE | Runtime | Status |
|---|---|---|---:|---:|---:|---|
| Pending | HU + ROI | Pending | N/A | N/A | N/A | PLANNED |
| Pending | 2D U-Net | Pending | N/A | N/A | N/A | PLANNED |
| Pending | 2.5D U-Net | Pending | N/A | N/A | N/A | PLANNED |
| Pending | 3D U-Net | Pending | N/A | N/A | N/A | PLANNED |

Chỉ thêm kết quả thực tế sau khi chạy.

## 13. Experiment Directory Structure

Đề xuất:

```text
experiments/
├── README.md
├── configs/
│   ├── baseline/
│   └── models/
├── manifests/
│   ├── datasets/
│   └── splits/
├── runs/
│   └── EXP-YYYYMMDD-001/
│       ├── config.json
│       ├── metadata.json
│       ├── metrics.json
│       ├── logs/
│       ├── predictions/
│       ├── checkpoints/
│       └── report.md
└── reports/
    └── experiment_summary.md
```

Các thư mục chứa prediction, checkpoint hoặc dữ liệu có thể nhạy cảm cần được quản lý quyền truy cập và không được commit công khai nếu chưa được phép.

## 14. Experiment Log Entry Template

Mỗi experiment có thể được ghi bằng mẫu sau:

```markdown
# EXPERIMENT: EXP-YYYYMMDD-001

## Objective
[What are we testing?]

## Hypothesis
[What do we expect and why?]

## Dataset
- Dataset version:
- Ground Truth version:
- Split version:
- Patient count:

## Method
- Architecture:
- Preprocessing:
- Parameters:
- Checkpoint:

## Environment
- OS:
- Python:
- Framework:
- CPU:
- GPU:
- RAM:

## Execution
- Started at:
- Completed at:
- Status:

## Results
- Dice:
- IoU:
- Volume MAE:
- Runtime:

## Observations
[What happened?]

## Failure cases
[What failed and why?]

## Conclusion
[What can we conclude from this experiment?]

## Next action
[Next experiment or required investigation]
```

## 15. Instructions for Codex

Khi xây dựng experiment tracking:

1. Tạo experiment ID tự động nhưng bảo đảm duy nhất.
2. Lưu config trước khi chạy.
3. Lưu dataset và Ground Truth version.
4. Lưu code commit nếu có.
5. Lưu môi trường và dependency versions.
6. Lưu metrics sau khi chạy.
7. Ghi lại exception và failure status.
8. Không ghi thông tin định danh bệnh nhân.
9. Không ghi metric nếu không tính được.
10. Không ghi kết quả dự kiến như kết quả thực tế.
11. Không ghi đè experiment cũ.
12. Tạo report có thể truy xuất từ experiment ID.

### Suggested implementation

```text
app/
└── experiments/
    ├── experiment_manager.py
    ├── experiment_id.py
    ├── config_snapshot.py
    ├── metadata_collector.py
    ├── result_logger.py
    └── report_generator.py
```

Đây là cấu trúc tham khảo, không yêu cầu triển khai toàn bộ ngay trong MVP.

## 16. Current Experiment Status

| Experiment | Status | Notes |
|---|---|---|
| DICOM validation | PLANNED | Chưa ghi nhận kết quả thực nghiệm |
| HU conversion | PLANNED | Cần xác minh DICOM metadata |
| ROI baseline | PLANNED | Cần xác minh ROI |
| HU threshold baseline | PLANNED | Chưa chốt threshold |
| 2D U-Net | PLANNED | Pending Ground Truth |
| 2.5D U-Net | PLANNED | Pending Ground Truth |
| 3D U-Net | PLANNED | Pending Ground Truth |
| 3D U-Net++ | PLANNED | Pending Ground Truth |
| Benchmark | PLANNED | Pending valid dataset |

**Conclusion**

Experiment Log là nguồn ghi nhận chính thức về tiến độ thực nghiệm của CardioFat AI. Mọi kết luận về hiệu quả model phải truy xuất được về experiment cụ thể, dữ liệu sử dụng, cấu hình và kết quả thực tế.

**End of document.**

## EXP-NNUNET2D-20261107-001

Status: PLANNED / execution NOT_RUN. Partial-label Dataset502_CardioFatPartialV2; owner-approved patient split 6/2/2. Proposed nnunetv2 2.8.1, 2D, nnUNetTrainer, fold 0, seed 20261107, no pretrained checkpoint. Training GPU, runtime environment and time budget pending. No metric exists. Configuration, source snapshot, provenance and limitations are recorded in [experiment configuration](../../experiments/configs/EXP-NNUNET2D-20261107-001.json) and [handoff report](../../reports/training_preparation/COLAB_PREPARATION_REPORT.md).


## Authorized Colab execution update (2026-11-07)

Owner-authorized transfer of the 8-case development bundle completed; ZIP/manifest/file hashes and all 8 physical image/mask grids passed on Colab T4. PyPI nnunetv2 2.8.1 failed the ignore/HU fingerprint regression. The owner approved official source commit `4d545737e61fffe3399bcca83501e853b8cdec1a`; the fresh-interpreter regression passed after installation. Planning/preprocessing completed with the fixed fold-0 split.

EXP-NNUNET2DPILOT-20261107-001 COMPLETED 20 epochs using official nnUNetTrainer_20epochs, no pretrained weights, Tesla T4. Total recorded training/validation QA time: 3749.14 s. Two partial-reference development validation cases yielded foreground-mean Dice 0.82448 and IoU 0.70426. These are not independent-test or complete-reference volume accuracy results. Both checkpoints and all artifact member hashes were verified. The frozen final checkpoint is integrated locally as EXPERIMENTAL on CPU. Ten unmapped cases remain excluded; both independent-test cases remain unevaluated. Clinical status: NOT_VALIDATED. See reports/training_preparation/PILOT20_TRAINING_AND_INTEGRATION_REPORT.md.

## EXP-FINETUNE-20261120-001

- Status: COMPLETED, development evaluation only. Clinical status: NOT_VALIDATED.
- Objective and hypothesis: evaluate whether reviewed model-assisted training labels can improve overlap on retained partial references. Owner: CardioFat AI project owner.
- Dataset/split: Dataset503, 16 training and 2 validation cases, with 2 reserved case groups retained locally. The original validation members and checksums were retained. Ten added owner-reviewed model-assisted cases were restricted to training. Validation ignored label 2.
- Training: Kaggle Version 2, one T4 used, frozen pilot initialization, fresh optimizer, initial LR 0.001, 20 epochs, seed 20261120, 2D fold 0, nnU-Net commit `4d545737e61fffe3399bcca83501e853b8cdec1a`. The checkpoint was supplied as extracted members; its original Kaggle archive checksum could not be verified. The epoch span from checkpoint timestamps was 4042.24 s. Setup, preprocessing, and final validation are outside that interval.
- Local evaluation: base commit `28fdd6d` and uncommitted worktree, Windows Python 3.12, PyTorch 2.14.1+cu130, GTX 1650 Ti, FP32 CUDA. Both cases passed input checksums and grid checks. Case-mean Dice 0.84750 and IoU 0.73652, zero case failures. The historical pilot used a different evaluation path. These results do not establish a controlled improvement or independent performance.
- Runtime: inference and quantification took 20.86 s and 18.53 s on 41- and 36-slice validation cases. Two warm runs on one synthetic 16-slice volume took 5.23 s and 5.17 s. Import, review, correction and reporting were outside the inference timer. See [Dataset503 case split and runtime](../../reports/training_preparation/DATASET503_SPLIT_AND_RUNTIME.md).
- Next action: independently verify source identity grouping and compare the frozen models with complete clinician references. Held-out overlap, full-reference volume error and systematic anatomical false positives remain unmeasured.
