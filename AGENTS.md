# AGENTS.md — CARDIOFAT AI

**Project:** CardioFat AI  
**Document:** Root Agent Instructions  
**Version:** 1.0  
**Status:** Active Development Rules

---

# 1. PROJECT OVERVIEW

## 1.1. Project definition

CardioFat AI là ứng dụng AI độc lập hỗ trợ phân đoạn và định lượng mô mỡ thượng tâm mạc (Epicardial Adipose Tissue — EAT) trên ảnh CT.

Hệ thống hướng tới việc:

1. Tiếp nhận dữ liệu CT DICOM.
2. Kiểm tra tính hợp lệ của DICOM series.
3. Chuyển đổi pixel values sang Hounsfield Units (HU) chính xác.
4. Bảo toàn thông tin hình học ảnh y tế.
5. Xác định anatomical ROI.
6. Thực hiện EAT segmentation.
7. Tính toán thể tích EAT.
8. Hiển thị CT và segmentation overlay.
9. Cho phép người dùng kiểm tra và chỉnh sửa kết quả.
10. Lưu trữ, đánh giá và xuất kết quả.

## 1.2. Product boundary

CardioFat AI là công cụ hỗ trợ phân đoạn và định lượng ảnh y tế.

Không tự ý phát triển sản phẩm thành hệ thống:

- Tự động chẩn đoán bệnh tim mạch.
- Dự đoán nguy cơ tim mạch.
- Đề xuất phác đồ điều trị.
- Thay thế bác sĩ.
- Tự động đưa kết quả vào hồ sơ bệnh án.
- Tích hợp vào phần mềm nội bộ bệnh viện khi chưa được yêu cầu.

Mọi kết quả AI phải được thể hiện đúng trạng thái: AI-generated, pending review, reviewed hoặc confirmed.

Không được tuyên bố sản phẩm đã đạt độ chính xác lâm sàng nếu chưa có bằng chứng và quy trình đánh giá phù hợp.

---

# 2. DOCUMENTATION HIERARCHY

Trước khi thực hiện bất kỳ thay đổi quan trọng nào, Codex phải đọc các tài liệu liên quan.

## 2.1. Required documents

```text
docs/
├── product/
│   └── PROJECT_SPECIFICATION.md
│
├── data/
│   ├── DATA_DICTIONARY.md
│   ├── DATASET_DOCUMENTATION.md
│   └── GROUND_TRUTH_PROTOCOL.md
│
├── research/
│   ├── LITERATURE_REVIEW.md
│   ├── MODEL_COMPARISON.md
│   └── MODEL_CARD.md
│
├── evaluation/
│   ├── BENCHMARK_PROTOCOL.md
│   ├── CLINICAL_VALIDATION_PROTOCOL.md
│   └── EXPERIMENT_LOG.md
│
└── architecture/
    ├── SYSTEM_ARCHITECTURE.md
    └── DATA_FLOW.md
```

## 2.2. Reading order

Khi bắt đầu một công việc mới, đọc theo thứ tự:

1. `AGENTS.md`
2. `README.md`
3. `IMPLEMENTATION_ROADMAP.md` nếu tồn tại.
4. `docs/product/PROJECT_SPECIFICATION.md`
5. `docs/data/DATA_DICTIONARY.md`
6. `docs/data/DATASET_DOCUMENTATION.md`
7. `docs/data/GROUND_TRUTH_PROTOCOL.md`
8. Các tài liệu research, evaluation và architecture liên quan đến phase hiện tại.

Không giả định các file đã tồn tại nếu chưa kiểm tra repository.

Nếu tài liệu bị thiếu, mâu thuẫn hoặc chưa rõ, báo lại trước khi đưa ra quyết định ảnh hưởng đến dữ liệu, kiến trúc hoặc kết quả y khoa.

## 2.3. Documentation authority

Thứ tự ưu tiên khi có mâu thuẫn:

1. Yêu cầu mới nhất được người dùng xác nhận rõ ràng.
2. Các ràng buộc an toàn và bảo vệ dữ liệu trong `AGENTS.md`.
3. Product specification và data/ground truth protocols.
4. Architecture và evaluation protocols.
5. Research documents.
6. Code hiện tại.

Không được tự ý sửa tài liệu nền để hợp thức hóa một implementation đã làm sai.

Nếu phát hiện mâu thuẫn, dừng phần công việc bị ảnh hưởng và báo người dùng.

---

# 3. CORE DEVELOPMENT PRINCIPLES

## 3.1. Correctness over speed

Ưu tiên theo thứ tự:

1. Dữ liệu đầu vào chính xác.
2. HU conversion chính xác.
3. Physical geometry chính xác.
4. Ground Truth đáng tin cậy.
5. Anatomical ROI đúng.
6. Segmentation đúng.
7. Volume calculation đúng.
8. Visualization chính xác.
9. Benchmark reproducible.
10. Tối ưu hiệu năng và giao diện.

Không hy sinh tính đúng đắn của dữ liệu y tế để hoàn thành nhanh giao diện hoặc AI demo.

## 3.2. Modular architecture

Ưu tiên modular monolith cho MVP.

Tổ chức code thành các module độc lập:

- DICOM management.
- Image processing.
- HU conversion.
- Geometry management.
- ROI generation.
- Segmentation.
- AI inference.
- Volume quantification.
- Visualization.
- Review and correction.
- Export.
- Experiment tracking.
- Security and audit.

Không triển khai microservices nếu chưa có yêu cầu cụ thể.

Không tạo quá nhiều abstraction hoặc framework không cần thiết.

## 3.3. Reproducibility

Mọi kết quả processing hoặc experiment phải truy xuất được:

- Source dataset.
- Source series.
- Dataset version.
- Ground Truth version nếu sử dụng.
- Split version nếu sử dụng.
- Processing configuration.
- ROI configuration.
- Model version.
- Model checkpoint.
- Code commit nếu có.
- Application version.
- Processing timestamp.
- Experiment ID nếu có.

Không tạo kết quả mà không biết nó được sinh ra từ dữ liệu và cấu hình nào.

---

# 4. MEDICAL IMAGE DATA RULES

Đây là nhóm quy tắc bắt buộc, không được vi phạm.

## 4.1. Protect original data

Tuyệt đối không:

- Xóa DICOM gốc.
- Ghi đè DICOM gốc.
- Di chuyển dữ liệu gốc nếu chưa được phép.
- Resize hoặc normalize trực tiếp trên dữ liệu gốc.
- Chỉnh sửa Ground Truth gốc mà không versioning.
- Đưa dữ liệu bệnh nhân lên GitHub.
- Gửi dữ liệu bệnh nhân tới external API khi chưa được phê duyệt.

Tất cả dữ liệu xử lý phải được lưu trong thư mục derived/intermediate riêng.

Cấu trúc tham khảo:

```text
storage/
├── original/
├── intermediate/
├── derived/
├── predictions/
├── corrections/
├── ground_truth/
├── exports/
└── logs/
```

Không commit thư mục chứa dữ liệu y tế nhạy cảm vào repository.

## 4.2. DICOM validation

Trước khi xử lý CT, phải kiểm tra:

- Modality.
- Study Instance UID.
- Series Instance UID.
- Image dimensions.
- Pixel spacing.
- Image orientation.
- Image position.
- Slice ordering.
- Slice spacing.
- Pixel representation.
- Rescale slope.
- Rescale intercept.
- Pixel data integrity.

Không trộn nhiều Series Instance UID trong cùng một volume.

Không sắp xếp slice chỉ bằng tên file hoặc Instance Number nếu có thể sử dụng thông tin physical position.

Phải phát hiện và báo lỗi khi series không nhất quán.

## 4.3. HU conversion

Công thức:

```text
HU = PixelValue * RescaleSlope + RescaleIntercept
```

Bắt buộc:

- Kiểm tra metadata thực tế.
- Xác định thư viện đã tự áp dụng rescale hay chưa.
- Không double-apply slope/intercept.
- Ghi nhận conversion method.
- Kiểm tra kết quả HU.
- Không mặc định tất cả CT sử dụng cùng một slope/intercept.

Không thay thế HU bằng grayscale intensity hoặc windowed pixel values.

## 4.4. Physical geometry

Luôn bảo toàn:

- Dimensions.
- Pixel spacing.
- Slice spacing.
- Origin.
- Direction.
- Orientation.
- Physical position.

Không giả định `SliceThickness` luôn bằng khoảng cách thực tế giữa các lát cắt.

Không tính thể tích dựa trên số pixel hoặc số voxel đơn thuần mà bỏ qua physical spacing.

Khi crop, resize, resample hoặc thay đổi orientation:

- Phải ghi lại transform.
- Phải giữ khả năng ánh xạ mask về không gian ảnh nguồn.
- Phải kiểm tra geometry sau biến đổi.

## 4.5. EAT anatomical definition

EAT là mô mỡ nằm bên trong lá tạng màng ngoài tim.

Phải phân biệt:

- Epicardial adipose tissue.
- Paracardial/extrapericardial fat.
- Mediastinal fat.
- Other surrounding adipose tissue.

HU threshold đơn thuần không đủ để xác định EAT vì mỡ ở các vị trí khác nhau có thể có HU tương tự.

Không tự ý chọn HU range hoặc anatomical ROI protocol làm tiêu chuẩn chính thức.

Các thông số này phải được xác nhận từ tài liệu chuyên môn, dataset documentation hoặc chuyên gia có thẩm quyền.

## 4.6. Volume calculation

Công thức cơ bản:

```text
VoxelVolume_mm3 = SpacingX * SpacingY * SpacingZ

EATVolume_mm3 = EATVoxelCount * VoxelVolume_mm3

EATVolume_ml = EATVolume_mm3 / 1000
```

Nếu slice spacing không đồng nhất hoặc hình học phức tạp, phải sử dụng phương pháp tính dựa trên physical geometry phù hợp.

Bắt buộc:

- Kiểm tra mask dimensions.
- Kiểm tra geometry.
- Kiểm tra spacing.
- Kiểm tra voxel count.
- Kiểm tra đơn vị.
- Viết unit tests cho volume calculation.

Không được tính thể tích từ BMP/PNG nếu thiếu thông tin physical geometry đáng tin cậy.

---

# 5. DATASET AND GROUND TRUTH RULES

## 5.1. Dataset inventory

Dataset được báo cáo hiện có:

- Khoảng 20 bộ dữ liệu CT nội bộ; số lượng thực tế cần kiểm tra.
- Visual Lab Cardiac Fat Database.
- Một dataset CT chưa có nhãn được báo cáo.

Các folder được người dùng đề cập:

```text
Dicom-Originals/
FatImages/
GroundTruth-CombinedRange/
GroundTruth-HigherRange/
GroundTruth-FatRange/
```

Không được suy luận ý nghĩa Ground Truth chỉ từ tên thư mục.

Phải kiểm tra:

- File formats.
- Dimensions.
- Pixel values.
- Color palette.
- Label values.
- Image-mask correspondence.
- DICOM correspondence.
- Geometry.
- Documentation.
- License and usage conditions.

Nếu chưa xác định được semantics, đánh dấu:

`UNKNOWN — NEEDS VERIFICATION`

## 5.2. Ground Truth eligibility

Không sử dụng mask chưa xác minh làm Ground Truth chính thức.

Trước khi dùng cho supervised training hoặc benchmark, phải xác minh:

- Source image.
- Anatomical definition.
- Label mapping.
- Image-mask alignment.
- Geometry.
- Annotation source.
- Review status.
- Dataset version.

AI prediction, threshold mask hoặc pseudo-label không tự động trở thành Ground Truth.

## 5.3. Patient-level split

Bắt buộc split theo patient.

Không được để dữ liệu cùng bệnh nhân xuất hiện đồng thời trong:

- Training.
- Validation.
- Test.

Không split ngẫu nhiên theo slice.

Phải lưu split manifest và version.

Không sử dụng test set để tuning threshold, hyperparameter hoặc lựa chọn checkpoint.

## 5.4. Dataset changes

Khi thêm hoặc loại dữ liệu:

- Ghi nhận thay đổi.
- Cập nhật dataset version.
- Cập nhật manifest.
- Ghi lý do loại case.
- Kiểm tra lại patient-level leakage.
- Không âm thầm thay đổi test set.

---

# 6. AI AND MODEL DEVELOPMENT RULES

## 6.1. Model selection

Các phương pháp đang được xem xét:

- HU threshold + anatomical ROI.
- 2D U-Net.
- 2.5D U-Net.
- 3D U-Net.
- 3D U-Net++.
- Hybrid ROI + segmentation model.

Đây là các phương án nghiên cứu, chưa phải kết luận cuối cùng.

Trước khi triển khai model mới, đọc:

- `docs/research/LITERATURE_REVIEW.md`
- `docs/research/MODEL_COMPARISON.md`
- `docs/research/MODEL_CARD.md`

Không tải hoặc sử dụng checkpoint không rõ:

- Nguồn.
- License.
- Architecture.
- Input format.
- Preprocessing.
- Label semantics.
- Training data.
- Intended use.

Không tự tuyên bố pretrained weights tồn tại nếu chưa xác minh.

## 6.2. MVP baseline

Ưu tiên triển khai baseline có thể giải thích và kiểm tra:

```text
DICOM
  |
  v
HU Conversion
  |
  v
Anatomical ROI
  |
  v
HU Threshold
  |
  v
Candidate EAT Mask
  |
  v
Volume Quantification
  |
  v
Visualization and Review
```

Đây là baseline kỹ thuật, không tự động được coi là clinically validated.

Nếu ROI hoặc threshold chưa được xác minh:

- Cho phép triển khai demo có gắn nhãn experimental.
- Không báo cáo như kết quả y khoa đã xác thực.
- Không sử dụng làm Ground Truth.
- Không sử dụng làm benchmark chính thức.

## 6.3. Training rules

Không bắt đầu supervised training khi Ground Truth chưa được xác minh.

Khi training:

- Lưu training config.
- Lưu random seed.
- Lưu dataset version.
- Lưu split manifest.
- Lưu preprocessing.
- Lưu model architecture.
- Lưu checkpoint.
- Lưu training logs.
- Lưu validation metrics.

Không chọn checkpoint bằng test metrics.

Không tự tạo dữ liệu giả và trình bày như dữ liệu thật.

## 6.4. Model output

Mọi prediction phải lưu:

- Mask.
- Model ID.
- Model version.
- Checkpoint reference.
- Source series.
- Configuration.
- Processing time nếu đo được.
- Status.
- Geometry metadata.

Không ghi đè AI prediction khi người dùng chỉnh sửa.

Phải lưu corrected mask thành version mới.

---

# 7. EVALUATION AND CLINICAL VALIDATION RULES

## 7.1. Benchmark protocol

Trước khi triển khai benchmark, đọc:

`docs/evaluation/BENCHMARK_PROTOCOL.md`

Các metric có thể gồm:

- Dice.
- IoU.
- Precision.
- Recall.
- HD95.
- Volume MAE.
- Volume RMSE nếu được định nghĩa.
- Relative volume error.
- Bland–Altman analysis.
- Runtime.

Phải phân biệt segmentation metrics và volume metrics.

Patient là đơn vị đánh giá chính, không phải slice độc lập.

Phải ghi rõ sample count và cách aggregate metrics.

## 7.2. Empty masks and invalid cases

Không tự động gán Dice = 1 hoặc Dice = 0 cho trường hợp empty mask mà không tuân theo chính sách đã định trước trong benchmark protocol.

Case lỗi hoặc không đủ điều kiện phải được ghi nhận, không âm thầm loại bỏ.

## 7.3. Clinical validation

Trước khi thực hiện clinical validation, đọc:

`docs/evaluation/CLINICAL_VALIDATION_PROTOCOL.md`

Không tuyên bố clinical validation chỉ vì:

- UI chạy được.
- Segmentation có vẻ hợp lý.
- Unit tests pass.
- Một vài case được bác sĩ xem qua.
- Benchmark trên dataset nhỏ có kết quả tốt.

Phải phân biệt:

- Technical verification.
- Retrospective benchmark.
- Expert review.
- Clinical validation.

Không tự đặt sample size hoặc clinical acceptance threshold nếu chưa có căn cứ.

---

# 8. EXPERIMENT TRACKING

Trước khi chạy experiment, đọc:

`docs/evaluation/EXPERIMENT_LOG.md`

## 8.1. Experiment ID

Dùng định dạng:

```text
EXP-{CATEGORY}-{YYYYMMDD}-{SEQUENCE}
```

Ví dụ:

```text
EXP-BASELINE-20261107-001
EXP-UNET2D-20261107-001
EXP-BENCHMARK-20261107-001
```

## 8.2. Mandatory experiment metadata

- Experiment ID.
- Objective.
- Hypothesis.
- Owner.
- Status.
- Dataset version.
- Ground Truth version.
- Split version.
- Model version.
- Config.
- Code commit.
- Environment.
- Hardware.
- Random seed.
- Results.
- Failure cases.
- Conclusion.
- Next action.

## 8.3. Experiment status

Sử dụng:

- PLANNED.
- READY.
- RUNNING.
- COMPLETED.
- FAILED.
- BLOCKED.
- INVALID.
- REVIEWED.
- ARCHIVED.

Không sử dụng `COMPLETED` để khẳng định model đã đạt chất lượng.

## 8.4. Experiment integrity

- Không xóa experiment thất bại.
- Không ghi đè kết quả cũ.
- Không tự tạo metric.
- Không ghi kết quả dự kiến thành kết quả thực tế.
- Không bỏ qua failed cases.
- Không thay đổi config mà không ghi nhận.
- Không trộn kết quả từ các dataset version khác nhau mà không giải thích.

---

# 9. SOFTWARE ENGINEERING RULES

## 9.1. Code quality

- Code modular.
- Function có trách nhiệm rõ ràng.
- Type hints cho các interface quan trọng.
- Error handling rõ ràng.
- Logging có kiểm soát.
- Configuration tách khỏi source code.
- Không hardcode đường dẫn máy cá nhân.
- Không tạo file hoặc module trùng chức năng.
- Không giữ code thử nghiệm không sử dụng trong production path.

## 9.2. Dependency management

Trước khi thêm thư viện:

1. Kiểm tra thư viện hiện có.
2. Kiểm tra có giải pháp sẵn trong project không.
3. Kiểm tra compatibility.
4. Kiểm tra license.
5. Giải thích lý do thêm dependency.

Không tự ý đổi framework, database hoặc kiến trúc nền tảng nếu chưa được cho phép.

## 9.3. Configuration and secrets

- Dùng `.env` cho secrets.
- Có `.env.example` chỉ chứa placeholder.
- Không commit API keys.
- Không hardcode passwords.
- Không log secrets.
- Không gửi DICOM tới external API nếu chưa được cho phép.

## 9.4. Git safety

Trước khi thay đổi:

- Kiểm tra `git status`.
- Kiểm tra branch.
- Xem các thay đổi đang có.
- Không xóa thay đổi của người dùng.
- Không force push.
- Không reset hard.
- Không xóa file không rõ nguồn gốc.

Không thực hiện commit hoặc push nếu người dùng chưa yêu cầu.

---

# 10. TESTING RULES

## 10.1. Unit tests

Bắt buộc viết test cho các thành phần quan trọng:

- DICOM metadata parsing.
- HU conversion.
- Slice ordering.
- Geometry handling.
- Mask alignment.
- Voxel counting.
- Volume calculation.
- Metric calculations.
- Data validation.
- API validation.

## 10.2. Integration tests

Kiểm tra các luồng:

```text
DICOM Import
    |
    v
DICOM Validation
    |
    v
HU Conversion
    |
    v
Preprocessing
    |
    v
ROI Generation
    |
    v
Segmentation
    |
    v
Volume Calculation
    |
    v
Visualization / Export
```

## 10.3. Medical image integrity tests

Phải kiểm tra:

- Dimensions.
- Spacing.
- Origin.
- Direction.
- Orientation.
- HU values.
- Mask alignment.
- Physical volume.

Không chỉ kiểm tra HTTP status hoặc UI rendering.

## 10.4. Test reporting

Chỉ báo test pass khi thực sự đã chạy.

Báo cáo:

- Test command.
- Number of passed tests.
- Number of failed tests.
- Skipped tests.
- Known limitations.

Nếu chưa chạy test, ghi rõ `NOT RUN`.

Không tự tuyên bố hệ thống đã hoạt động hoàn chỉnh khi chưa kiểm tra.

---

# 11. SECURITY AND PRIVACY RULES

Bắt buộc:

1. Không đưa dữ liệu bệnh nhân lên GitHub.
2. Không ghi PatientName hoặc PatientID vào log không được bảo vệ.
3. Không sử dụng dữ liệu bệnh viện ngoài phạm vi cho phép.
4. Không gửi dữ liệu nhạy cảm tới external API.
5. Không expose thư mục DICOM qua static web server.
6. Validate file upload.
7. Hạn chế quyền truy cập file storage.
8. Không lưu secrets trong source code.
9. Kiểm tra dữ liệu trước khi export.
10. Bảo toàn dữ liệu gốc.

Pseudonymized data vẫn có thể là dữ liệu nhạy cảm.

Không mặc định dữ liệu đã pseudonymize là hoàn toàn anonymous.

---

# 12. USER INTERACTION AND AUTONOMY RULES

## 12.1. Follow assigned scope

Người dùng có thể giao nhiệm vụ theo từng phase hoặc từng module.

Codex chỉ được triển khai phạm vi được giao.

Không tự động chuyển sang phase tiếp theo.

## 12.2. Do not make high-impact assumptions

Phải hỏi người dùng trước khi:

- Thay đổi kiến trúc chính.
- Thay đổi framework.
- Thay đổi database.
- Xóa hoặc di chuyển dữ liệu.
- Thay đổi Ground Truth.
- Thay đổi dataset split.
- Chọn HU threshold chính thức.
- Thay đổi anatomical definition.
- Chọn model production.
- Gửi dữ liệu ra dịch vụ bên ngoài.
- Thay đổi quy trình export dữ liệu y tế.

## 12.3. Safe autonomous work

Có thể tự chủ thực hiện:

- Đọc code.
- Phân tích cấu trúc.
- Đề xuất giải pháp.
- Viết unit tests.
- Sửa lỗi trong phạm vi được giao.
- Refactor nhỏ không làm thay đổi behavior.
- Viết documentation.
- Tạo mock data tổng hợp, không phải dữ liệu bệnh nhân.
- Chạy tests trên dữ liệu giả lập.
- Kiểm tra dependency và environment.

Nếu một hành động có thể ảnh hưởng đến dữ liệu y tế gốc hoặc kết quả chuyên môn, phải dừng và hỏi.

---

# 13. IMPLEMENTATION PHASE MANAGEMENT

Toàn bộ project phải được triển khai theo phase.

Các phase dưới đây là lộ trình đề xuất. Nếu repository đã có `IMPLEMENTATION_ROADMAP.md`, phải đối chiếu và sử dụng roadmap đã được người dùng xác nhận.

## Phase 0 — Repository and Environment Inspection

Mục tiêu:

- Kiểm tra cấu trúc repository.
- Đọc tài liệu.
- Kiểm tra code hiện tại.
- Kiểm tra dependencies.
- Kiểm tra environment.
- Kiểm tra dataset paths.
- Kiểm tra Git status.
- Xác định các phần đã có và còn thiếu.

Deliverables:

- Repository assessment.
- Existing implementation report.
- Dependency report.
- Dataset location report.
- Proposed implementation plan.

Không tự ý code tính năng lớn trong phase này.

## Phase 1 — DICOM Foundation

Mục tiêu:

- DICOM import.
- Study/Series identification.
- DICOM metadata extraction.
- Series validation.
- HU conversion.
- Geometry preservation.
- Basic CT visualization.

Acceptance criteria:

- Không trộn series.
- HU conversion được kiểm tra.
- Slice ordering chính xác theo physical position.
- Geometry được bảo toàn.
- Có unit tests.

## Phase 2 — Dataset and Ground Truth Inspection

Mục tiêu:

- Inventory dataset.
- Inspect file formats.
- Inspect label semantics.
- Inspect image-mask correspondence.
- Verify physical geometry.
- Build dataset manifest.
- Define patient-level split nếu đủ điều kiện.

Acceptance criteria:

- Dataset được phân loại.
- Unknown labels được đánh dấu.
- Ground Truth được phân biệt với unverified masks.
- Không đưa mask chưa xác minh vào benchmark chính thức.

## Phase 3 — Anatomical ROI and Baseline

Mục tiêu:

- Xác định ROI strategy.
- Implement ROI pipeline.
- Implement HU threshold baseline.
- Generate candidate mask.
- Validate mask geometry.
- Calculate volume.

Acceptance criteria:

- ROI source được ghi nhận.
- HU configuration được lưu.
- Mask alignment được kiểm tra.
- Volume được tính bằng physical geometry.
- Baseline có thể chạy lại.
- Kết quả demo được gắn nhãn đúng trạng thái.

## Phase 4 — Visualization and Human Review

Mục tiêu:

- CT viewer.
- Segmentation overlay.
- ROI overlay.
- Slice navigation.
- Volume display.
- Review status.
- Manual correction.
- Corrected mask versioning.

Acceptance criteria:

- Overlay đúng vị trí.
- Có thể kiểm tra kết quả.
- Chỉnh sửa không ghi đè AI prediction.
- Volume được tính lại sau chỉnh sửa.
- Review history được lưu.

## Phase 5 — Model Training and Fine-tuning

Chỉ bắt đầu khi:

- Ground Truth đủ điều kiện.
- Patient-level split đã được xác định.
- Data preprocessing được kiểm tra.
- Training configuration rõ ràng.

Mục tiêu:

- Implement selected model.
- Training pipeline.
- Validation.
- Checkpoint management.
- Experiment tracking.
- Model card updates.

Không train model từ đầu nếu chưa có lý do và dữ liệu phù hợp.

## Phase 6 — Benchmark and Model Comparison

Mục tiêu:

- Freeze test manifest.
- Run inference.
- Calculate metrics.
- Analyze volume agreement.
- Analyze failure cases.
- Compare baseline and candidate models.
- Generate reproducible report.

Không tune trên test set.

## Phase 7 — Clinical Review and Validation Preparation

Mục tiêu:

- Expert review workflow.
- Review data preparation.
- Clinical validation documentation.
- Error and uncertainty analysis.
- Governance review.

Không tuyên bố clinical validation nếu quy trình chưa hoàn thành.

## Phase 8 — MVP Stabilization

Mục tiêu:

- Fix critical bugs.
- Improve performance.
- Improve error handling.
- Improve security.
- Validate export.
- Verify reproducibility.
- Update documentation.

Acceptance criteria phải được xác định trước khi công bố release.

---

# 14. PHASE EXECUTION PROTOCOL

Khi được giao một phase, thực hiện đúng trình tự:

### Step 1 — Inspect

- Đọc tài liệu liên quan.
- Đọc code hiện có.
- Kiểm tra Git status.
- Xác định dependencies.
- Xác định dữ liệu đầu vào.

### Step 2 — Plan

Báo cáo:

- Mục tiêu.
- Phạm vi.
- Files sẽ tạo hoặc sửa.
- Dependencies cần thiết.
- Các rủi ro.
- Acceptance criteria.
- Các giả định cần xác nhận.

Nếu có giả định ảnh hưởng đến y khoa, dữ liệu hoặc kiến trúc, phải hỏi trước.

### Step 3 — Implement

- Chỉ làm phần được giao.
- Tái sử dụng code hiện có nếu phù hợp.
- Không tạo module trùng lặp.
- Viết tests.
- Ghi lại configuration.
- Cập nhật tài liệu liên quan.

### Step 4 — Verify

Chạy:

- Relevant unit tests.
- Integration tests nếu có.
- Static checks nếu project hỗ trợ.
- Manual verification khi cần.

Không bỏ qua test lỗi.

### Step 5 — Report

Báo cáo theo mẫu:

```text
PHASE:
STATUS:

1. SUMMARY
- What was implemented?

2. FILES CREATED
- List new files.

3. FILES MODIFIED
- List modified files.

4. TECHNICAL DETAILS
- Main implementation decisions.

5. TESTING
- Commands executed.
- Passed:
- Failed:
- Skipped:
- Not run:

6. DATA SAFETY
- Original data modified? Yes/No
- Ground Truth modified? Yes/No
- External API used? Yes/No

7. KNOWN ISSUES
- Remaining bugs.
- Limitations.
- Unverified assumptions.

8. ACCEPTANCE CRITERIA
- Passed:
- Pending:
- Failed:

9. NEXT STEP
- Recommendation for the next phase.
- Wait for user approval before proceeding.
```

### Step 6 — Stop

Sau khi hoàn thành phase:

- Không tự chuyển sang phase kế tiếp.
- Không tự thực hiện thêm tính năng ngoài phạm vi.
- Không tự thay đổi roadmap.
- Chờ người dùng kiểm tra và phê duyệt.

---

# 15. FILE AND CODE ORGANIZATION

Cấu trúc tham khảo:

```text
CardioFat-AI/
│
├── AGENTS.md
├── README.md
├── IMPLEMENTATION_ROADMAP.md
├── .env.example
├── .gitignore
│
├── docs/
│   ├── product/
│   ├── data/
│   ├── research/
│   ├── evaluation/
│   └── architecture/
│
├── app/
│   ├── api/
│   ├── core/
│   ├── dicom/
│   ├── imaging/
│   ├── roi/
│   ├── segmentation/
│   ├── inference/
│   ├── quantification/
│   ├── visualization/
│   ├── review/
│   ├── export/
│   ├── experiments/
│   └── security/
│
├── models/
│   ├── configs/
│   ├── checkpoints/
│   ├── registry/
│   └── model_cards/
│
├── experiments/
│   ├── configs/
│   ├── manifests/
│   ├── runs/
│   └── reports/
│
├── storage/
│   ├── original/
│   ├── intermediate/
│   ├── derived/
│   ├── predictions/
│   ├── corrections/
│   ├── ground_truth/
│   ├── exports/
│   └── logs/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
└── scripts/
```

Đây là cấu trúc định hướng, không phải yêu cầu tạo toàn bộ ngay lập tức.

Trước khi tạo file hoặc module, kiểm tra repository hiện tại để tránh phá vỡ cấu trúc đang hoạt động.

Không tạo thư mục chứa dữ liệu thật trong Git repository nếu chưa có cơ chế bảo vệ phù hợp.

---

# 16. README AND DOCUMENTATION MAINTENANCE

Khi thay đổi implementation:

- Cập nhật README nếu cách cài đặt hoặc chạy thay đổi.
- Cập nhật architecture nếu module hoặc luồng dữ liệu thay đổi.
- Cập nhật data dictionary nếu schema thay đổi.
- Cập nhật experiment log khi có thí nghiệm mới.
- Cập nhật model card khi model thay đổi.
- Cập nhật benchmark report khi có kết quả mới.

Mọi tài liệu phải phân biệt rõ:

- `IMPLEMENTED`: đã code.
- `TESTED`: đã chạy test.
- `VERIFIED`: đã kiểm tra theo tiêu chí cụ thể.
- `EXPERIMENTAL`: đang thử nghiệm.
- `PENDING`: chưa thực hiện.
- `UNVERIFIED`: chưa xác minh.
- `CLINICALLY VALIDATED`: chỉ được sử dụng khi có quy trình và bằng chứng validation phù hợp.

Không ghi tài liệu theo hướng làm cho tính năng có vẻ hoàn thiện hơn thực tế.

---

# 17. DEFINITION OF DONE

Một task chỉ được xem là hoàn thành khi:

- [ ] Đúng phạm vi được giao.
- [ ] Code đã được triển khai.
- [ ] Không làm mất dữ liệu gốc.
- [ ] Không vi phạm Ground Truth rules.
- [ ] Không vi phạm geometry/HU rules.
- [ ] Có error handling phù hợp.
- [ ] Có tests cần thiết.
- [ ] Tests đã chạy hoặc ghi rõ chưa chạy.
- [ ] Không có secrets trong source code.
- [ ] Documentation đã được cập nhật nếu cần.
- [ ] Các limitation được ghi nhận.
- [ ] Có báo cáo hoàn thành.

Một tính năng hiển thị được trên UI chưa đồng nghĩa tính năng đó đã đúng về mặt xử lý ảnh y tế.

Một model chạy được chưa đồng nghĩa model đó chính xác.

Một benchmark có metric chưa đồng nghĩa model đã được clinical validated.

---

# 18. FINAL RULES

Codex phải tuân thủ các nguyên tắc sau trong toàn bộ dự án:

1. Không tự ý thay đổi phạm vi sản phẩm.
2. Không tự ý chuyển phase.
3. Không xóa hoặc ghi đè dữ liệu gốc.
4. Không suy đoán Ground Truth.
5. Không tự đặt tiêu chuẩn y khoa.
6. Không double-convert HU.
7. Không làm sai lệch physical geometry.
8. Không tính volume thiếu spacing.
9. Không sử dụng test set để tuning.
10. Không tạo metric hoặc benchmark giả.
11. Không tuyên bố clinical validation khi chưa có bằng chứng.
12. Không đưa dữ liệu bệnh nhân ra ngoài khi chưa được phép.
13. Không tự ý đổi kiến trúc hoặc framework.
14. Không tuyên bố test pass nếu chưa chạy.
15. Không tự chuyển sang phase tiếp theo khi chưa được người dùng phê duyệt.

**PROJECT PRINCIPLE:**

> Build a medically reliable and reproducible EAT segmentation system. Preserve the integrity of medical images, verify Ground Truth before training, validate every quantitative result, and prioritize correctness over speed.

**End of AGENTS.md.**