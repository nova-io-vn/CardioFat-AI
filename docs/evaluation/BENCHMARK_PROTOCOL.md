# BENCHMARK PROTOCOL — CARDIOFAT AI

**Document path:** `docs/evaluation/BENCHMARK_PROTOCOL.md`  
**Project:** CardioFat AI  
**Version:** 1.0  
**Status:** Protocol Draft — Pending Dataset Verification

---

## 1. Purpose

Tài liệu này định nghĩa quy trình benchmark để đánh giá hiệu quả của các phương pháp segmentation và quantification EAT trong CardioFat AI.

Mục tiêu:

1. Đánh giá khả năng phân đoạn đúng vùng EAT.
2. Đánh giá độ chính xác của thể tích EAT được tính toán.
3. So sánh các kiến trúc model và phương pháp xử lý ảnh.
4. Đánh giá thời gian xử lý và yêu cầu tài nguyên.
5. Xác định các trường hợp model thất bại.
6. Bảo đảm kết quả có thể tái lập.

Benchmark không tự động chứng minh khả năng sử dụng lâm sàng. Việc xác nhận lâm sàng được quy định riêng trong `CLINICAL_VALIDATION_PROTOCOL.md`.

## 2. Benchmark Scope

### 2.1. Methods to compare

Các phương pháp có thể đưa vào benchmark:

| Method ID | Method | Description |
|---|---|---|
| `B01` | HU threshold + anatomical ROI | Baseline xử lý ảnh |
| `B02` | Manual ROI + HU threshold | Baseline bán tự động |
| `M01` | 2D U-Net | Slice-based segmentation |
| `M02` | 2.5D U-Net | Multi-slice segmentation |
| `M03` | 3D U-Net | Volume segmentation |
| `M04` | 3D U-Net++ | Nested 3D segmentation |
| `M05` | Pretrained candidate | Model pretrained đã xác minh |

Không bắt buộc phải triển khai toàn bộ phương pháp.

Chỉ đưa một phương pháp vào benchmark chính thức khi đã xác định được input, output và điều kiện chạy.

### 2.2. Benchmark tasks

Benchmark bao gồm:

- EAT segmentation.
- Anatomical ROI segmentation, nếu có Ground Truth riêng.
- EAT volume quantification.
- Runtime evaluation.
- Resource evaluation.
- Failure case analysis.

Không được đánh đồng kết quả anatomical ROI segmentation với EAT segmentation.

## 3. Dataset Requirements

### 3.1. Dataset eligibility

Một case chỉ được đưa vào benchmark segmentation chính thức khi:

- Xác định được patient ID đã pseudonymize.
- Xác định được CT study và series.
- Xác định được modality và protocol.
- DICOM series hợp lệ.
- HU conversion được kiểm tra.
- Geometry được xác minh.
- Có Ground Truth phù hợp với task.
- Mask được xác nhận đúng semantic meaning.
- Ảnh và mask được xác nhận tương ứng.

### 3.2. Dataset categories

| Category | Purpose | Can be used for |
|---|---|---|
| Verified labelled CT | CT có Ground Truth đã xác minh | Training, validation hoặc test theo split |
| Unlabelled CT | CT chưa có Ground Truth | Inference exploration, preprocessing testing |
| Excluded CT | CT không đạt điều kiện | Không đưa vào benchmark chính |

Unlabelled CT không được sử dụng để tính Dice, IoU hoặc volume error nếu không có reference mask/volume phù hợp.

### 3.3. Case exclusion criteria

Loại khỏi benchmark chính thức nếu:

- DICOM không đọc được.
- Series không đồng nhất.
- Thiếu metadata cần thiết để xác định geometry.
- Mask không tương ứng với ảnh.
- Ground Truth chưa rõ semantic meaning.
- Không xác định được patient-level identity để chống leakage.
- Dữ liệu vi phạm điều kiện sử dụng.

Mọi trường hợp bị loại phải được ghi vào exclusion log cùng lý do.

Không được âm thầm xóa case khỏi thống kê.

## 4. Data Splitting

### 4.1. Patient-level split

Dữ liệu phải được chia theo bệnh nhân, không chia ngẫu nhiên theo slice.

Ví dụ:

```text
Patient A
  ├── Study 1
  ├── Study 2
  └── All slices
       → One split only
```

Tất cả study và series thuộc cùng một bệnh nhân phải được quản lý để tránh leakage.

### 4.2. Split strategy

Có thể sử dụng:

- Training set.
- Validation set.
- Test set.

Tỷ lệ chia chưa được cố định vì cần biết số lượng patient có Ground Truth hợp lệ.

Không tự động áp dụng tỷ lệ 70/15/15 nếu dataset quá nhỏ hoặc không đáp ứng điều kiện phân tầng.

Nếu dữ liệu nhỏ, có thể xem xét patient-level cross-validation. Khi đó cần mô tả rõ:

- Số folds.
- Cách tạo folds.
- Cách lựa chọn hyperparameters.
- Cách tổng hợp metric.
- Cách tránh sử dụng test information trong quá trình phát triển.

### 4.3. Split manifest

Mỗi lần benchmark cần có manifest:

| patient_id | study_id | split | gt_version | eligible |
|---|---|---|---|---|
| P001 | S001 | train | GT-v1 | true |
| P002 | S002 | validation | GT-v1 | true |
| P003 | S003 | test | GT-v1 | true |

Đây chỉ là ví dụ cấu trúc, không phải dữ liệu bệnh nhân thực tế.

Manifest phải sử dụng ID pseudonymized và không chứa thông tin định danh trực tiếp.

## 5. Ground Truth Requirements

Trước benchmark:

1. Xác minh định nghĩa EAT.
2. Xác minh label mapping.
3. Xác minh image-mask alignment.
4. Xác minh voxel spacing.
5. Kiểm tra các vùng không chắc chắn.
6. Ghi lại annotation version.
7. Ghi nhận trạng thái review.

Nếu Ground Truth được hiệu chỉnh, phải tăng version và ghi lại ảnh hưởng đến benchmark.

Không được thay đổi Ground Truth test sau khi xem kết quả model mà không ghi nhận rõ ràng.

### 5.1. Reference volume

Reference volume phải được tính từ Ground Truth mask đã xác minh và physical geometry tương ứng.

\[
V_{GT} = \frac{N_{GT}\times S_x\times S_y\times S_z}{1000}
\]

Trong đó:

- \(N_{GT}\): số voxel được gán nhãn EAT.
- \(S_x,S_y,S_z\): voxel spacing theo mm.
- \(V_{GT}\): thể tích mL.

Nếu spacing không đồng nhất theo trục Z, phải sử dụng phương pháp tính thể tích phù hợp với hình học từng lát cắt thay vì mặc định một spacing cố định.

## 6. Preprocessing Standardization

Mọi phương pháp cần được đánh giá trên cùng dữ liệu gốc và các điều kiện preprocessing được ghi lại.

Các thông tin cần lưu:

- DICOM series ID.
- Original dimensions.
- Original spacing.
- Original origin.
- Original direction.
- HU conversion method.
- Resampling configuration.
- Intensity normalization.
- ROI configuration.
- Interpolation method.
- Software version.

Không được áp dụng preprocessing khác nhau một cách không kiểm soát giữa các model.

Nếu mỗi model yêu cầu preprocessing riêng, phải ghi rõ và bảo đảm output mask được ánh xạ về cùng không gian reference trước khi tính metric.

## 7. Segmentation Metrics

### 7.1. Dice Similarity Coefficient

\[
Dice = \frac{2|P\cap G|}{|P|+|G|}
\]

Trong đó:

- \(P\): predicted mask.
- \(G\): Ground Truth mask.

Giá trị càng gần 1 càng thể hiện mức độ overlap cao.

### 7.2. Intersection over Union

\[
IoU = \frac{|P\cap G|}{|P\cup G|}
\]

Giá trị càng cao càng tốt.

### 7.3. Precision

\[
Precision = \frac{TP}{TP+FP}
\]

Đánh giá tỷ lệ voxel được dự đoán là EAT thực sự thuộc Ground Truth.

### 7.4. Recall

\[
Recall = \frac{TP}{TP+FN}
\]

Đánh giá tỷ lệ voxel EAT trong Ground Truth được model phát hiện.

### 7.5. HD95

HD95 đo khoảng cách bề mặt ở percentile 95 giữa predicted mask và Ground Truth.

Cần thống nhất:

- Đơn vị mm.
- Cách xử lý empty masks.
- Không gian vật lý sử dụng để tính khoảng cách.
- Implementation và version của metric library.

### 7.6. Empty mask handling

Nếu Ground Truth hoặc prediction rỗng:

- Không tự động gán Dice = 1.
- Không tự động gán Dice = 0 trong mọi trường hợp.
- Phải xác định quy tắc xử lý trước benchmark.
- Ghi nhận số trường hợp empty mask riêng.
- Báo cáo các trường hợp không thể tính metric theo quy tắc đã chọn.

## 8. Volume Quantification Metrics

Segmentation metrics không đủ để đánh giá chất lượng định lượng EAT.

### 8.1. Absolute Volume Error

\[
AE_i=|V_{pred,i}-V_{GT,i}|
\]

### 8.2. Mean Absolute Error

\[
MAE=\frac{1}{N}\sum_{i=1}^{N}AE_i
\]

Đơn vị: mL.

### 8.3. Relative Volume Error

\[
RVE_i=\frac{V_{pred,i}-V_{GT,i}}{V_{GT,i}}\times100\%
\]

Không tính RVE khi \(V_{GT}=0\). Các trường hợp này cần được báo cáo riêng.

### 8.4. Bland–Altman analysis

Đánh giá mức độ phù hợp giữa predicted volume và reference volume.

Cần báo cáo:

- Mean difference (bias).
- Standard deviation of differences.
- Limits of agreement.
- Số bệnh nhân được đưa vào phân tích.

Không chỉ sử dụng correlation để tuyên bố hai phương pháp có sự đồng thuận.

## 9. Runtime and Resource Benchmark

### 9.1. Runtime metrics

Đo riêng:

- DICOM loading time.
- Preprocessing time.
- Model inference time.
- Postprocessing time.
- Volume calculation time.
- Visualization preparation time.
- Total processing time.

### 9.2. Hardware metadata

Ghi nhận:

| Field | Value |
|---|---|
| CPU | Pending |
| GPU | Pending |
| GPU VRAM | Pending |
| RAM | Pending |
| Operating system | Pending |
| Python version | Pending |
| Framework version | Pending |
| CUDA version | Pending |

Không so sánh runtime của hai model nếu điều kiện phần cứng hoặc cách đo khác nhau mà không giải thích.

### 9.3. Resource metrics

- Peak GPU memory.
- Peak RAM.
- Model size.
- Failed inference count.
- Processing throughput, nếu đo được.

## 10. Benchmark Execution Procedure

### Step 1 — Freeze benchmark dataset

- Xác định dataset version.
- Xác định Ground Truth version.
- Xác định patient-level split.
- Lưu manifest.
- Khóa test set.

### Step 2 — Freeze model configuration

- Xác định model version.
- Xác định checkpoint.
- Xác định preprocessing.
- Xác định threshold và postprocessing.
- Lưu config.

### Step 3 — Run inference

- Chạy inference trên đúng test cases.
- Lưu predicted masks.
- Lưu processing metadata.
- Ghi lại lỗi và thời gian xử lý.

### Step 4 — Calculate metrics

- Segmentation metrics.
- Volume metrics.
- Runtime metrics.
- Resource metrics.

### Step 5 — Review failures

- Xem overlay trên CT.
- Kiểm tra false positives.
- Kiểm tra false negatives.
- Kiểm tra anatomy boundary.
- Kiểm tra volume outliers.

### Step 6 — Generate report

- Tổng hợp metric.
- Báo cáo phân bố.
- Báo cáo confidence interval nếu phù hợp.
- Báo cáo case failures.
- Ghi rõ giới hạn dataset.

## 11. Benchmark Result Template

### 11.1. Overall results

| Method | Dice | IoU | Precision | Recall | HD95 (mm) |
|---|---:|---:|---:|---:|---:|
| HU + ROI | Pending | Pending | Pending | Pending | Pending |
| 2D U-Net | Pending | Pending | Pending | Pending | Pending |
| 2.5D U-Net | Pending | Pending | Pending | Pending | Pending |
| 3D U-Net | Pending | Pending | Pending | Pending | Pending |
| 3D U-Net++ | Pending | Pending | Pending | Pending | Pending |

Chỉ giữ lại các hàng tương ứng với phương pháp đã được triển khai và đánh giá.

### 11.2. Volume results

| Method | MAE (mL) | Mean bias (mL) | Limits of agreement | Relative error |
|---|---:|---:|---|---:|
| HU + ROI | Pending | Pending | Pending | Pending |
| 2D U-Net | Pending | Pending | Pending | Pending |
| 2.5D U-Net | Pending | Pending | Pending | Pending |
| 3D U-Net | Pending | Pending | Pending | Pending |
| 3D U-Net++ | Pending | Pending | Pending | Pending |

### 11.3. Runtime results

| Method | Preprocessing | Inference | Postprocessing | Total |
|---|---:|---:|---:|---:|
| HU + ROI | Pending | N/A or Pending | Pending | Pending |
| 2D U-Net | Pending | Pending | Pending | Pending |
| 2.5D U-Net | Pending | Pending | Pending | Pending |
| 3D U-Net | Pending | Pending | Pending | Pending |

### 11.4. Results interpretation

Khi phân tích, cần trả lời:

- Model nào có segmentation overlap tốt nhất?
- Model nào có volume error thấp nhất?
- Model nào có kết quả ổn định hơn giữa các bệnh nhân?
- Model nào có nhiều failure cases?
- Model nào phù hợp với phần cứng?
- Model nào dễ triển khai và tái lập?
- Có sự khác biệt giữa NCCT và CCTA không?
- Có bằng chứng về khả năng generalization không?

Không chọn model chỉ vì có một metric tốt nhất.

## 12. Statistical Reporting

Tùy quy mô dataset, báo cáo:

- Mean.
- Standard deviation.
- Median.
- Interquartile range.
- Minimum và maximum.
- Confidence interval nếu phương pháp ước lượng phù hợp.

Đơn vị thống kê chính là bệnh nhân, không phải slice độc lập.

Nếu nhiều study thuộc cùng một bệnh nhân, cần tính đến cấu trúc dữ liệu phụ thuộc khi phân tích.

Không diễn giải p-value hoặc confidence interval vượt quá khả năng của cỡ mẫu.

## 13. Failure Case Analysis

Mỗi case thất bại cần có:

| Field | Description |
|---|---|
| Case ID | Pseudonymized ID |
| Model version | Model đã sử dụng |
| Failure category | Loại lỗi |
| Predicted volume | mL |
| Reference volume | mL |
| Dice | Nếu tính được |
| Visual review | Kết quả kiểm tra |
| Possible cause | Nguyên nhân giả thuyết |
| Action | Hướng xử lý |

Failure categories đề xuất:

- `ANATOMICAL_BOUNDARY_ERROR`
- `FALSE_POSITIVE_FAT`
- `FALSE_NEGATIVE_EAT`
- `DICOM_GEOMETRY_ERROR`
- `HU_CONVERSION_ERROR`
- `RESAMPLING_ERROR`
- `EMPTY_PREDICTION`
- `INCOMPLETE_SERIES`
- `OTHER`

Không kết luận nguyên nhân nếu chưa có bằng chứng; sử dụng `PENDING_INVESTIGATION`.

## 14. Reproducibility Requirements

Mỗi benchmark run phải có:

```text
benchmark/
├── benchmark_config.json
├── dataset_manifest.csv
├── model_manifest.json
├── environment.txt
├── predictions/
├── metrics/
├── failure_cases/
└── report.md
```

Lưu lại:

- Benchmark ID.
- Timestamp.
- Dataset version.
- Ground Truth version.
- Model version.
- Code commit.
- Configuration.
- Hardware.
- Random seed nếu có.
- Metric implementation version.

Không commit dữ liệu bệnh nhân hoặc predicted masks chứa dữ liệu nhạy cảm lên repository công khai.

## 15. Acceptance Criteria

Benchmark được xem là hợp lệ về mặt kỹ thuật khi:

- [ ] Dataset được xác định và version hóa.
- [ ] Ground Truth được xác minh.
- [ ] Patient-level split được kiểm tra.
- [ ] Không có leakage giữa các tập.
- [ ] Preprocessing được ghi nhận.
- [ ] Model version và checkpoint được xác định.
- [ ] Metric implementation được thống nhất.
- [ ] Volume được tính theo physical geometry.
- [ ] Runtime được đo trong điều kiện rõ ràng.
- [ ] Failure cases được lưu.
- [ ] Report có thể tái lập.

Ngưỡng Dice, MAE hoặc runtime chấp nhận được chưa được đặt ra. Các ngưỡng này phải được xác định sau khi hiểu rõ mục tiêu, dữ liệu và ý kiến chuyên môn.

## 16. Instructions for Codex

Khi triển khai benchmark module:

1. Đọc `DATA_DICTIONARY.md`.
2. Đọc `DATASET_DOCUMENTATION.md`.
3. Đọc `GROUND_TRUTH_PROTOCOL.md`.
4. Đọc `MODEL_COMPARISON.md`.
5. Đọc `MODEL_CARD.md`.
6. Tạo metric functions độc lập.
7. Viết unit tests cho từng metric.
8. Tạo patient-level split validator.
9. Kiểm tra image-mask alignment.
10. Tính volume theo physical geometry.
11. Tách segmentation metrics và volume metrics.
12. Lưu benchmark configuration.
13. Không hardcode kết quả.
14. Không tự tạo dữ liệu benchmark.
15. Không ghi thông tin định danh bệnh nhân vào log.
16. Không sử dụng test set để điều chỉnh model.

### Suggested implementation structure

```text
app/
└── evaluation/
    ├── metrics/
    │   ├── dice.py
    │   ├── iou.py
    │   ├── precision_recall.py
    │   ├── hd95.py
    │   └── volume_metrics.py
    ├── split/
    │   └── patient_split_validator.py
    ├── benchmark/
    │   ├── benchmark_runner.py
    │   ├── inference_runner.py
    │   └── report_generator.py
    └── validation/
        └── mask_alignment.py
```

Đây là cấu trúc đề xuất, không bắt buộc tạo toàn bộ trong một lần.

## 17. Final Status

| Area | Status |
|---|---|
| Benchmark design | Drafted |
| Dataset inventory | Pending verification |
| Ground Truth | Pending verification |
| Patient-level split | Not created |
| Model candidates | Identified |
| Benchmark implementation | Not started |
| Metrics | Specified |
| Benchmark results | Not available |
| Statistical analysis | Not performed |
| Final model selection | Pending |

**Conclusion**

Benchmark của CardioFat AI phải đánh giá đồng thời segmentation, volume agreement, runtime và failure cases.

Chưa có kết quả benchmark thực tế được xác nhận tại thời điểm viết tài liệu này. Mọi bảng kết quả chỉ được cập nhật sau khi benchmark được thực hiện trên dataset và Ground Truth hợp lệ.

**End of document.**