# MODEL CARD — CARDIOFAT AI

**Document path:** `docs/research/MODEL_CARD.md`  
**Project:** CardioFat AI  
**Document version:** 1.0  
**Status:** Template — Model Not Yet Validated  
**Last updated:** Pending

---

## 1. Model Overview

### 1.1. Model identification

| Field | Value |
|---|---|
| Model name | CardioFat AI Segmentation Model |
| Model ID | `cardiofat-segmentation-v0.1` |
| Model version | `0.1.0` |
| Model status | Research / Prototype |
| Model architecture | Pending selection |
| Model task | EAT segmentation and quantification |
| Input modality | CT |
| Input format | DICOM or validated intermediate volume |
| Output | EAT segmentation mask |
| Framework | Pending |
| Checkpoint | Not selected |
| Training status | Not started / Pending verification |
| Validation status | Not validated |
| Intended deployment | Standalone application |

**Important:** Model ID above is a proposed identifier for documentation. It does not indicate that a trained checkpoint already exists.

### 1.2. Model purpose

Mô hình được nghiên cứu nhằm hỗ trợ xác định vùng Epicardial Adipose Tissue (EAT) trên ảnh CT tim.

Đầu ra dự kiến:

- EAT segmentation mask.
- EAT volume.
- Voxel count.
- Segmentation overlay.
- Processing metadata.
- Model and configuration version.

Mục tiêu là hỗ trợ định lượng và xem xét kết quả, không thay thế đánh giá chuyên môn của bác sĩ.

---

## 2. Intended Use

### 2.1. Primary intended users

- Bác sĩ chẩn đoán hình ảnh.
- Nhóm nghiên cứu hình ảnh y tế.
- Nhóm phát triển và đánh giá AI y tế.

### 2.2. Intended use cases

- Nghiên cứu phân đoạn EAT trên CT.
- Hỗ trợ xác định vùng EAT.
- Tính thể tích EAT từ segmentation mask.
- Hiển thị mask trên ảnh CT để người dùng kiểm tra.
- So sánh kết quả mô hình với Ground Truth.
- Nghiên cứu khả năng ứng dụng trong quy trình đánh giá hình ảnh y tế.

### 2.3. Out-of-scope use cases

Model không được sử dụng độc lập để:

- Chẩn đoán bệnh tim mạch.
- Dự đoán nguy cơ biến cố tim mạch.
- Đưa ra phác đồ điều trị.
- Đưa ra quyết định can thiệp.
- Thay thế bác sĩ trong diễn giải CT.
- Tự động đưa kết quả vào hồ sơ bệnh án mà không có quy trình phê duyệt phù hợp.

### 2.4. Deployment status

Hiện tại, model được định hướng cho nghiên cứu và prototype.

Không được mô tả model là clinical-grade, clinically validated hoặc production-ready khi chưa có bằng chứng tương ứng.

---

## 3. Technical Description

### 3.1. Problem definition

Bài toán cần xác định vùng EAT theo định nghĩa giải phẫu được thống nhất trong `GROUND_TRUTH_PROTOCOL.md`.

EAT cần được phân biệt với:

- Paracardial adipose tissue.
- Mediastinal adipose tissue.
- Các vùng mỡ ngoài màng ngoài tim.
- Các cấu trúc giải phẫu không thuộc EAT.

### 3.2. Candidate model strategies

| Strategy | Description | Status |
|---|---|---|
| HU threshold + anatomical ROI | Lọc HU trong ROI giải phẫu | Baseline proposed |
| 2D U-Net | Segmentation từng lát cắt | Candidate |
| 2.5D U-Net | Segmentation với các lát cắt lân cận | Candidate |
| 3D U-Net | Segmentation volume 3D | Candidate |
| 3D U-Net++ | Segmentation volume với nested skip connections | Candidate |
| Direct EAT segmentation | Dự đoán trực tiếp EAT mask | Pending GT verification |

Kiến trúc chính thức chỉ được điền sau khi có quyết định thực nghiệm.

### 3.3. Model architecture details

| Field | Value |
|---|---|
| Architecture | Pending |
| Encoder | Pending |
| Decoder | Pending |
| Number of classes | Pending |
| Input channels | Pending |
| Input dimensions | Pending |
| Output dimensions | Pending |
| Activation function | Pending |
| Loss function | Pending |
| Optimizer | Pending |
| Learning rate | Pending |
| Batch size | Pending |
| Training epochs | Pending |

Không điền các thông số giả định vào model card như thể chúng đã được sử dụng trong training.

---

## 4. Input Data Specification

### 4.1. Input modality

CT images.

Loại CT cần được xác nhận:

- Non-contrast CT.
- Contrast-enhanced CT.
- Coronary CT angiography (CCTA).

Không mặc định các loại CT này có thể sử dụng chung một preprocessing hoặc HU threshold.

### 4.2. Input requirements

Input phải có:

- DICOM series hợp lệ hoặc volume đã được chuyển đổi có kiểm soát.
- Image dimensions.
- Pixel spacing.
- Slice geometry.
- Image orientation.
- Image position.
- Rescale slope và intercept nếu cần.
- Thông tin series để xác định các lát cắt thuộc cùng một volume.

### 4.3. Intensity preprocessing

HU phải được chuyển đổi đúng theo metadata của DICOM.

Công thức thông dụng:

\[
HU = PixelValue \times RescaleSlope + RescaleIntercept
\]

Cần lưu ý:

- Không chuyển đổi HU hai lần.
- Không mặc định Rescale Slope luôn bằng 1.
- Không sử dụng ảnh đã windowing như dữ liệu HU gốc nếu không có phép biến đổi ngược được xác minh.
- Không sử dụng ảnh màu hoặc ảnh BMP/PNG làm input HU chỉ vì chúng có cùng tên với DICOM gốc.

### 4.4. Spatial preprocessing

Nếu có resampling:

- Ghi lại spacing ban đầu.
- Ghi lại spacing đích.
- Ghi lại interpolation method.
- Ghi lại origin và direction.
- Bảo đảm mask được ánh xạ về đúng không gian ảnh gốc trước khi tính volume.

Không được âm thầm thay đổi hình học ảnh.

---

## 5. Training Data

### 5.1. Dataset inventory

Các nguồn dữ liệu dự kiến được khảo sát:

| Dataset | Description | Current status |
|---|---|---|
| Internal CT collection | Khoảng 20 patient datasets theo thông tin dự án | Pending inventory and permission verification |
| Visual Lab Cardiac Fat Database | Dataset được báo cáo đã tải xuống | Pending label and file verification |
| Unlabelled CT collection | CT chưa có Ground Truth | Unlabelled; not for supervised evaluation |

Nguồn Visual Lab:

https://visual.ic.uff.br/en/cardio/ctfat/

Các thư mục đã được ghi nhận:

```text
Dicom-Originals/
FatImages/
GroundTruth-CombinedRange/
GroundTruth-HigherRange/
GroundTruth-FatRange/
```

Tên thư mục không đủ để kết luận semantic meaning của mask.

### 5.2. Dataset statistics

Chỉ điền số liệu sau khi có inventory thực tế.

| Statistic | Value |
|---|---|
| Total patients | Pending |
| Total CT studies | Pending |
| Total CT series | Pending |
| Total slices | Pending |
| Total labelled patients | Pending |
| Total unlabelled patients | Pending |
| NCCT cases | Pending |
| CCTA cases | Pending |
| Other CT protocols | Pending |
| Excluded cases | Pending |

### 5.3. Ground Truth

Ground Truth phải có:

- Label definition.
- Label mapping.
- Annotation source.
- Annotation method.
- Reviewer information theo mã định danh nội bộ phù hợp.
- Annotation version.
- Quality control status.

Không sử dụng model prediction làm Ground Truth chính thức nếu chưa có chuyên gia xem xét và phê duyệt.

### 5.4. Dataset split

Phải chia dữ liệu theo bệnh nhân:

- Training set.
- Validation set.
- Test set.

Tất cả các study và series của cùng một bệnh nhân phải được quản lý để tránh rò rỉ dữ liệu giữa các tập.

Nếu số lượng bệnh nhân chưa đủ cho một split đáng tin cậy, cần ghi rõ giới hạn và sử dụng phương pháp đánh giá phù hợp thay vì tạo ra kết quả có vẻ chính xác nhưng không có ý nghĩa.

---

## 6. Training Procedure

Thông tin dưới đây phải được ghi nhận cho mỗi lần training.

| Parameter | Value |
|---|---|
| Experiment ID | Pending |
| Dataset version | Pending |
| Ground Truth version | Pending |
| Model architecture | Pending |
| Initialization | Pending |
| Pretrained checkpoint | Pending |
| Loss function | Pending |
| Optimizer | Pending |
| Learning rate | Pending |
| Batch size | Pending |
| Epochs | Pending |
| Augmentation | Pending |
| Random seed | Pending |
| Hardware | Pending |
| Training duration | Pending |
| Code commit | Pending |

### 6.1. Training controls

- Chỉ sử dụng Ground Truth đã xác minh.
- Không sử dụng test set để lựa chọn hyperparameters.
- Không chia dữ liệu theo slice.
- Không sử dụng dữ liệu test trong augmentation hoặc training.
- Ghi lại preprocessing configuration.
- Lưu checkpoint cùng model configuration.
- Ghi lại random seed khi framework hỗ trợ.
- Theo dõi overfitting.
- Lưu experiment log.

### 6.2. Reproducibility

Mỗi checkpoint cần liên kết với:

- Experiment ID.
- Dataset version.
- Ground Truth version.
- Model configuration.
- Training script version.
- Dependency versions.
- Random seed.
- Hardware information.

---

## 7. Evaluation

### 7.1. Evaluation dataset

| Field | Value |
|---|---|
| Evaluation dataset version | Pending |
| Number of patients | Pending |
| Number of studies | Pending |
| Ground Truth version | Pending |
| Patient-level split verified | Pending |
| External validation | Not performed / Pending |

### 7.2. Segmentation metrics

Các metric dự kiến:

- Dice Similarity Coefficient.
- Intersection over Union.
- Precision.
- Recall.
- HD95.

Không chỉ báo cáo trung bình. Khi dữ liệu cho phép, cần xem xét phân bố kết quả theo bệnh nhân và các trường hợp thất bại.

### 7.3. Quantification metrics

Các metric dự kiến:

- Mean Absolute Error (MAE).
- Mean Absolute Volume Error.
- Relative Volume Error.
- Bland–Altman analysis.
- Correlation, khi phù hợp.

### 7.4. Runtime and resource metrics

- Inference time.
- Peak memory.
- GPU utilization nếu đo được.
- CPU utilization nếu đo được.
- Model loading time.
- Failed inference rate.

### 7.5. Results table

Chưa có kết quả đánh giá được xác nhận.

| Metric | Result | Status |
|---|---:|---|
| Dice | N/A | Not evaluated |
| IoU | N/A | Not evaluated |
| Precision | N/A | Not evaluated |
| Recall | N/A | Not evaluated |
| HD95 | N/A | Not evaluated |
| Volume MAE | N/A | Not evaluated |
| Relative Volume Error | N/A | Not evaluated |
| Inference time | N/A | Not measured |
| Peak memory | N/A | Not measured |

**N/A không có nghĩa là bằng 0.** Nó biểu thị chưa có kết quả được đo và xác nhận.

---

## 8. Limitations

Các giới hạn cần theo dõi:

### 8.1. Dataset limitations

- Số lượng bệnh nhân có thể còn hạn chế.
- Chưa xác minh đầy đủ Ground Truth.
- Chưa xác định sự khác biệt giữa các protocol CT.
- Chưa có bằng chứng về khả năng generalization trên nhiều scanner.
- Dữ liệu không nhãn không thể dùng trực tiếp làm Ground Truth cho supervised evaluation.

### 8.2. Anatomical limitations

- Ranh giới EAT có thể khó xác định ở một số vùng.
- Mô mỡ ngoài màng ngoài tim có thể gây nhầm lẫn.
- Chất lượng ảnh và artifact có thể ảnh hưởng segmentation.
- Định nghĩa giải phẫu và annotation protocol có thể tạo ra khác biệt giữa người đánh giá.

### 8.3. Model limitations

- Model có thể tạo false positives và false negatives.
- Model có thể hoạt động khác nhau trên CT protocol chưa xuất hiện trong training.
- Kết quả có thể phụ thuộc vào preprocessing và resampling.
- Volume sai lệch có thể xảy ra dù Dice tương đối cao.
- Model chưa được xác nhận cho sử dụng lâm sàng.

### 8.4. Clinical limitations

CardioFat AI là công cụ hỗ trợ nghiên cứu và định lượng EAT.

Model không đưa ra chẩn đoán hoặc quyết định điều trị. Mọi kết quả cần được xem xét trong bối cảnh lâm sàng phù hợp.

---

## 9. Ethical, Privacy and Security Considerations

- Không đưa thông tin định danh bệnh nhân vào log.
- Không commit DICOM hoặc dữ liệu bệnh nhân lên repository công khai.
- Không gửi dữ liệu bệnh nhân đến API bên ngoài nếu chưa được cho phép.
- Pseudonymize dữ liệu khi tạo manifest.
- Quản lý quyền truy cập dữ liệu.
- Không sử dụng dữ liệu ngoài phạm vi quyền được cấp.
- Ghi lại nguồn dữ liệu và điều kiện sử dụng.
- Bảo vệ checkpoint và dữ liệu nghiên cứu theo chính sách của dự án.

Các quy định pháp lý và yêu cầu quản trị dữ liệu cụ thể cần được xác nhận với đơn vị quản lý dữ liệu.

---

## 10. Human Review

Mọi kết quả segmentation cần có trạng thái rõ ràng.

| Status | Meaning |
|---|---|
| `PENDING_REVIEW` | Chưa được xem xét |
| `UNDER_REVIEW` | Đang được xem xét |
| `APPROVED` | Đã được người có thẩm quyền phê duyệt |
| `CORRECTED` | Đã được hiệu chỉnh |
| `REJECTED` | Kết quả không được chấp nhận |
| `FAILED` | Pipeline không tạo được kết quả hợp lệ |

Không được chuyển trạng thái sang `APPROVED` chỉ vì inference hoàn tất.

Nếu người dùng hiệu chỉnh mask, cần lưu:

- Original prediction.
- Corrected mask.
- Reviewer action.
- Timestamp.
- Model version.
- Configuration version.

---

## 11. Model Versioning

Đề xuất cách đặt version:

```text
cardiofat-segmentation-v0.1.0
cardiofat-segmentation-v0.2.0
cardiofat-segmentation-v1.0.0
```

Ý nghĩa:

- Major: thay đổi lớn về kiến trúc hoặc contract đầu vào/đầu ra.
- Minor: bổ sung tính năng hoặc cải tiến model.
- Patch: sửa lỗi hoặc điều chỉnh không làm thay đổi contract.

Mỗi model version cần có:

```text
model/
├── model_config.json
├── checkpoint/
├── preprocessing_config.json
├── label_mapping.json
├── model_card.md
└── metadata.json
```

Không ghi đè checkpoint cũ khi có model mới.

---

## 12. Model Release Checklist

Trước khi đánh dấu model là sẵn sàng cho một bản phát hành nghiên cứu:

- [ ] Kiến trúc được xác định.
- [ ] Input specification được tài liệu hóa.
- [ ] Output semantics được xác nhận.
- [ ] Dataset version được ghi nhận.
- [ ] Ground Truth được xác minh.
- [ ] Patient-level split được kiểm tra.
- [ ] Preprocessing được version hóa.
- [ ] Checkpoint có nguồn gốc rõ ràng.
- [ ] License được kiểm tra.
- [ ] Evaluation được thực hiện.
- [ ] Segmentation metrics được ghi nhận.
- [ ] Volume metrics được ghi nhận.
- [ ] Failure cases được phân tích.
- [ ] Runtime được đo.
- [ ] Privacy requirements được kiểm tra.
- [ ] Human review workflow hoạt động.
- [ ] Model card được cập nhật.

Chỉ đánh dấu những mục đã thực sự hoàn thành.

---

## 13. Current Model Status

| Area | Status |
|---|---|
| Problem definition | Proposed |
| Model architecture | Not selected |
| Training dataset | Under verification |
| Ground Truth | Under verification |
| Preprocessing | Specification drafted |
| Training | Not started |
| Evaluation | Not performed |
| External validation | Not performed |
| Clinical validation | Not performed |
| Deployment | Research prototype planned |

### Current statement

CardioFat AI đang trong giai đoạn xây dựng pipeline và xác minh dữ liệu. Chưa có đủ bằng chứng để tuyên bố một mô hình cụ thể đạt độ chính xác hoặc sẵn sàng sử dụng lâm sàng.

Mọi kết quả trong các phiên bản tiếp theo của Model Card phải dựa trên experiment log và dữ liệu đánh giá thực tế.

**End of document.**
## Preparation status update

No trained EAT checkpoint has been added. Planned comparisons: nnU-Net 2D/3D baseline, auxiliary pericardial localization using a qualified TotalSegmentator task, and a separate MedicalNet-compatible pretrained-encoder model. MedicalNet weights are not interchangeable with nnU-Net topology. Current torch is CPU-only; GPU training is deferred to a reviewed Colab handoff after mapping/encoding/patient split/data transfer permission gates. Registry segmentation_type now separates anatomical targets; AVAILABLE requires explicit type. All clinical statuses remain NOT_VALIDATED.


## Full-data preparation update (2026-11-07)

All 878 CT instances have private technical derivatives and 20 HU volumes. Ten cases contain 391 verified annotation planes with explicit ignore regions. Ten further cases await correspondence. No model, weights or model performance changed. The earlier four-case export/split is superseded for training. The owner deferred a new split pending more recovery; no training or cloud upload occurred. See [full normalization report](../../reports/training_preparation/FULL_DATA_NORMALIZATION_REPORT.md).

## Approved 6/2/2 handoff (2026-11-07)

After additional recovery diagnostics, the owner explicitly approved 6 training / 2 validation / 2 independent test cases. This supersedes the earlier split deferral. A fresh private Dataset502_CardioFatPartialV2 export contains 10 cases / 419 CT slices / 391 matched annotation planes with explicit ignore=2. Ten unresolved cases remain excluded; no unknown voxel became a negative label. All NIfTI voxel/grid read-backs passed. The independent test has only partial references; it is not a dense full-volume EAT benchmark.

An allowlisted Colab development bundle contains only the 8 training/validation cases, dataset.json, fixed fold-0 splits and a checksum manifest. No original DICOM/BMP, holdout images/labels or private source mapping is included. Local creation of this bundle does not authorize cloud transfer. The notebook checks the frozen manifest, files, geometry, GPU and installed ignore-label behavior before planning. Installation, preprocessing and training have separate explicit start controls. No package was installed locally and no training/upload occurred.

Experiment: EXP-NNUNET2D-20261107-001, PLANNED. The local PyTorch build is CPU-only. Colab GPU connection, exact cloud-destination authorization, runtime dependency checks and training budget remain pending. See [Colab preparation report](../../reports/training_preparation/COLAB_PREPARATION_REPORT.md). Clinical validation remains NOT_VALIDATED.


## Authorized Colab execution update (2026-11-07)

Later local-runtime note (2026-11-17): the missing `.venv` has been restored
with Python 3.12.5 and torch 2.14.1+cu130 / torchvision 0.29.1+cu130, using
the same pinned nnU-Net revision. CUDA autocast returned nonfinite probabilities
on the synthetic reference fixture. The adapter now executes network patches
in float32 and records the precision setting in its configuration. The patched
CUDA adapter passed finite-output, source-HU and physical-grid checks on that
fixture. No training, weights, labels, split or validation metrics changed.
This is runtime verification, not clinical validation. See
reports/training_preparation/STARTUP_REPAIR_20261117.md.

Owner-authorized transfer of the 8-case development bundle completed; ZIP/manifest/file hashes and all 8 physical image/mask grids passed on Colab T4. PyPI nnunetv2 2.8.1 failed the ignore/HU fingerprint regression. The owner approved official source commit `4d545737e61fffe3399bcca83501e853b8cdec1a`; the fresh-interpreter regression passed after installation. Planning/preprocessing completed with the fixed fold-0 split.

EXP-NNUNET2DPILOT-20261107-001 COMPLETED 20 epochs using official nnUNetTrainer_20epochs, no pretrained weights, Tesla T4. Total recorded training/validation QA time: 3749.14 s. Two partial-reference development validation cases yielded foreground-mean Dice 0.82448 and IoU 0.70426. These are not independent-test or complete-reference volume accuracy results. Both checkpoints and all artifact member hashes were verified. The frozen final checkpoint is integrated locally as EXPERIMENTAL on CPU. Ten unmapped cases remain excluded; both independent-test cases remain unevaluated. Clinical status: NOT_VALIDATED. See reports/training_preparation/PILOT20_TRAINING_AND_INTEGRATION_REPORT.md.

### Dataset503 experimental candidate

The separately selectable `cardiofat-eat-dataset503` model (`kaggle-v2-20epochs`) fine-tunes the pilot for 20 epochs. The local FP32 CUDA adapter measured Dice 0.84750 and IoU 0.73652 on two partially labeled development cases with ignore voxels excluded. The two held-out cases remain unevaluated. Complete-reference volume agreement, clinical accuracy and systematic anatomical false positives remain unmeasured. The pilot is still the default local configuration. See `EXP-FINETUNE-20261120-001` in the experiment log.
