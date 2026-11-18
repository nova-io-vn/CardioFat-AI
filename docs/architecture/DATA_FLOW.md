# DATA FLOW — CARDIOFAT AI

**Document path:** `docs/architecture/DATA_FLOW.md`  
**Project:** CardioFat AI  
**Version:** 1.0  
**Status:** Proposed Data Flow Specification

## Phase 1 implementation status (2026-11-07)

The DICOM foundation is implemented in `cardiofat.dicom` and covered by
synthetic DICOM tests. The implemented import path is:

1. `discover_series` reads headers without pixel data and groups instances by
   Study and Series Instance UID. Non-DICOM files are counted and skipped;
   duplicate SOP Instance UIDs are reported and duplicate instances excluded.
2. `extract_metadata` returns technical fields with `VALID`, `MISSING`,
   `INVALID`, or `UNSUPPORTED` status. Patient-identifying fields are not part
   of the result.
3. `validate_series` checks modality, identifiers, dimensions, in-plane
   spacing, orientation, positions, pixel representation, multi-frame support,
   and rescale metadata. Findings are structured as INFO, WARNING, or ERROR;
   no automatic correction is performed.
4. `load_series` uses pydicom-decoded stored pixel values, orders slices by
   physical position projected on the DICOM plane normal, applies each slice's
   Rescale Slope and Intercept once, then constructs a SimpleITK image in LPS
   coordinates. The SimpleITK x/y axes follow DICOM column/row spacing and
   direction conventions.
5. Irregular spacing and duplicate positions prevent uniform 3D reconstruction.
   A single slice without explicit inter-slice spacing is not assigned a
   fabricated z spacing. `voxel_volume_mm3` rejects incomplete or invalid
   spacing.

This implementation supports single-frame, monochrome CT series with regular
slice spacing. It has only been verified against synthetic fixtures; it does
not establish the validity or properties of any real project dataset.

---

## Phase 5.4A implementation status (2026-11-07)

A framework-neutral AI inference foundation is implemented in `cardiofat.inference`.
It accepts a scalar 3D SimpleITK image only when the caller confirms Phase 1 HU
status `RESCALE_APPLIED_ONCE_BY_PHASE1`; inference preprocessing never applies
DICOM rescale a second time. Optional intensity transforms, patch shape, overlap,
and edge padding are recorded. Model outputs are validated class-score arrays,
converted to the declared target label, and returned on the exact source grid.
Physical volume uses `measure_mask_volume` from Phase 3.

The API persists background inference jobs and generated masks in local derived
storage. The Web client can list available models, start a job, show job status,
display an AI mask overlay, show volume/model metadata, and export the result.
The local model registry is empty unless explicitly injected/configured. No EAT
model, checkpoint, model source/license, validated label protocol, or clinical
performance is supplied by this implementation. Mock adapters are used only in
synthetic tests. All AI outputs remain `PENDING_REVIEW` and `NOT_VALIDATED`.
CUDA execution and viewer interaction have not been verified in this environment.

---

## 1. Purpose

Tài liệu mô tả luồng dữ liệu (Data Flow) của CardioFat AI, từ đầu vào DICOM đến kết quả phân đoạn và định lượng EAT.

Mục tiêu:

- Xác định dữ liệu đi qua từng module.
- Xác định input/output của từng giai đoạn.
- Bảo đảm dữ liệu ảnh y tế không bị sai lệch.
- Bảo toàn thông tin hình học DICOM.
- Truy xuất nguồn gốc của segmentation mask.
- Bảo đảm volume calculation có thể tái tạo.
- Hỗ trợ kiểm tra và chỉnh sửa kết quả.
- Chuẩn hóa dữ liệu phục vụ benchmark và model training.

## 2. Scope

Data flow bao gồm:

1. DICOM import.
2. DICOM series identification.
3. DICOM validation.
4. HU conversion.
5. Image preprocessing.
6. Anatomical ROI generation.
7. EAT segmentation.
8. Segmentation postprocessing.
9. Volume quantification.
10. Quality control.
11. Visualization.
12. Human review.
13. Result storage.
14. Export.

Ngoài ra, tài liệu xác định luồng dữ liệu phục vụ Ground Truth, training và benchmarking.

---

## 3. High-Level Data Flow

```mermaid
flowchart TD
    A["User selects CT DICOM"]
    B["Import DICOM files"]
    C["Identify Study and Series"]
    D["Validate DICOM metadata"]
    E{"Series valid?"}
    F["Show validation errors"]
    G["Read pixel data"]
    H["Convert to HU"]
    I["Preserve image geometry"]
    J["Preprocessing"]
    K["Generate anatomical ROI"]
    L["EAT segmentation"]
    M["Postprocessing"]
    N["Calculate EAT volume"]
    O["Quality control"]
    P{"Output valid?"}
    Q["Store processing failure"]
    R["Display CT + mask + volume"]
    S["Human review"]
    T{"Review decision"}
    U["Correct segmentation"]
    V["Confirm result"]
    W["Export result"]

    A --> B --> C --> D --> E
    E -- No --> F
    E -- Yes --> G --> H --> I --> J --> K --> L --> M --> N --> O --> P
    P -- No --> Q
    P -- Yes --> R --> S --> T
    T -- Correction required --> U --> N
    T -- Accepted --> V --> W
```

Đây là luồng logic. Các bước có thể được triển khai trong một process hoặc nhiều worker tùy kiến trúc thực tế.

---

## 4. Data Flow Stage 1 — DICOM Import

### 4.1. Input

Người dùng chọn thư mục chứa DICOM hoặc tải lên tập hợp file DICOM.

Các dữ liệu đầu vào có thể bao gồm:

- CT image slices.
- DICOM metadata.
- Study information.
- Series information.
- Image geometry.
- Pixel representation metadata.

### 4.2. Processing

Hệ thống:

1. Kiểm tra file có thể đọc được.
2. Đọc metadata.
3. Nhóm file theo Study và Series.
4. Xác định series có phải CT phù hợp không.
5. Kiểm tra số lượng slice.
6. Phát hiện file trùng hoặc thiếu.
7. Hiển thị danh sách series để người dùng chọn.

### 4.3. Output

```json
{
  "case_id": "CASE_PSEUDO_001",
  "study_id": "STUDY_PSEUDO_001",
  "series_id": "SERIES_PSEUDO_001",
  "modality": "CT",
  "file_count": null,
  "dimensions": null,
  "spacing": null,
  "origin": null,
  "direction": null,
  "validation_status": "PENDING"
}
```

Các ID trong ví dụ chỉ mang tính minh họa.

### 4.4. Rules

- Không trộn các series khác nhau.
- Không dựa vào thứ tự tên file để sắp xếp slice.
- Không thay đổi file DICOM gốc.
- Không hiển thị thông tin nhận dạng bệnh nhân nếu không cần thiết.
- Không tiếp tục xử lý nếu series không vượt qua các kiểm tra bắt buộc.

---

## 5. Data Flow Stage 2 — DICOM Validation

### 5.1. Validation inputs

- DICOM metadata.
- Image dimensions.
- Pixel spacing.
- Image orientation.
- Image position.
- Slice position.
- Rescale slope.
- Rescale intercept.

### 5.2. Validation checks

| Check | Purpose |
|---|---|
| Modality | Xác định CT |
| Series consistency | Tránh trộn series |
| Image dimensions | Kiểm tra kích thước |
| Pixel spacing | Xác định kích thước pixel |
| Image orientation | Kiểm tra hướng ảnh |
| Image position | Xác định vị trí slice |
| Slice spacing | Kiểm tra khoảng cách lát cắt |
| Pixel data | Kiểm tra khả năng đọc ảnh |
| Rescale metadata | Phục vụ HU conversion |

### 5.3. Validation output

```json
{
  "validation_status": "PENDING",
  "checks": {
    "modality": "PENDING",
    "series_consistency": "PENDING",
    "dimensions": "PENDING",
    "orientation": "PENDING",
    "spacing": "PENDING",
    "pixel_data": "PENDING",
    "rescale_metadata": "PENDING"
  },
  "warnings": [],
  "errors": []
}
```

Mỗi check có thể có trạng thái:

- `PASS`
- `FAIL`
- `WARNING`
- `NOT_APPLICABLE`
- `PENDING`

### 5.4. Error handling

Nếu series không hợp lệ:

- Không chạy segmentation.
- Ghi nhận lỗi.
- Hiển thị nguyên nhân.
- Cho phép người dùng chọn series khác.
- Không tự động sửa dữ liệu gốc.

---

## 6. Data Flow Stage 3 — HU Conversion

### 6.1. Input

- Raw DICOM pixel values.
- Rescale Slope.
- Rescale Intercept.
- Pixel representation metadata.

### 6.2. Processing

Công thức:

\[
HU = PixelValue \times RescaleSlope + RescaleIntercept
\]

Phải xác định thư viện đọc DICOM đã tự áp dụng rescale hay chưa.

Không được áp dụng slope và intercept lần thứ hai nếu pixel values đã được chuyển sang HU.

### 6.3. Output

Một CT volume có giá trị HU đã được xác minh.

```python
class HUVolume:
    image_hu: object
    dimensions: tuple
    spacing: tuple
    origin: tuple
    direction: tuple
    conversion_applied: bool
    conversion_method: str
```

### 6.4. Quality checks

- Kiểm tra dtype.
- Kiểm tra giá trị HU.
- Kiểm tra metadata rescale.
- Kiểm tra ảnh trước và sau chuyển đổi.
- Kiểm tra không có double conversion.
- Ghi lại phương pháp chuyển đổi.

Không loại bỏ dữ liệu chỉ vì một số HU nằm ngoài khoảng kỳ vọng nếu chưa xác minh nguyên nhân.

---

## 7. Data Flow Stage 4 — Image Preprocessing

### 7.1. Input

- Validated HU volume.
- Physical geometry.
- Preprocessing configuration.

### 7.2. Processing

Các thao tác có thể gồm:

- Orientation normalization.
- Resampling.
- Cropping.
- Intensity normalization.
- Denoising nếu có chỉ định.
- Preparing model input.

Không bắt buộc áp dụng tất cả thao tác trên.

### 7.3. Geometry tracking

Mọi transform phải được ghi nhận.

Ví dụ:

```json
{
  "source_dimensions": null,
  "processed_dimensions": null,
  "source_spacing": null,
  "processed_spacing": null,
  "source_origin": null,
  "processed_origin": null,
  "source_direction": null,
  "processed_direction": null,
  "transforms": [],
  "configuration_version": "PENDING"
}
```

### 7.4. Output

- Processed image volume.
- Updated geometry metadata.
- Preprocessing configuration.
- Processing status.

### 7.5. Important rules

- Giữ bản gốc không thay đổi.
- Không resize mask độc lập với ảnh.
- Nếu resample, phải lưu thông số.
- Có khả năng đưa kết quả về không gian ảnh gốc.
- Không sử dụng ảnh đã window hoặc colorize thay cho HU volume mà không có phương pháp khôi phục hợp lệ.

---

## 8. Data Flow Stage 5 — Anatomical ROI Generation

### 8.1. Purpose

ROI xác định vùng giải phẫu trong đó hệ thống tìm kiếm EAT.

EAT nằm bên trong lá tạng màng ngoài tim. Mỡ ngoài màng ngoài tim và mỡ trung thất có thể có HU tương tự nhưng không thuộc vùng EAT mục tiêu.

### 8.2. Input

- Original or processed CT volume.
- Anatomical ROI configuration.
- Optional manual ROI.
- Optional pretrained ROI model.

### 8.3. Candidate processing methods

1. Manual ROI.
2. Semi-automatic ROI.
3. Pericardium segmentation model.
4. Anatomical landmark-based ROI.
5. Hybrid method.

Phương pháp được lựa chọn phải được ghi lại.

### 8.4. Output

```json
{
  "roi_id": "ROI_PSEUDO_001",
  "source_series_id": "SERIES_PSEUDO_001",
  "roi_method": "PENDING",
  "roi_mask_path": "PENDING",
  "roi_geometry": "PENDING",
  "verification_status": "UNVERIFIED",
  "review_status": "NOT_REVIEWED"
}
```

### 8.5. Validation

- ROI dimensions phải phù hợp với image volume.
- ROI phải cùng physical space hoặc có transform xác định.
- ROI phải được kiểm tra về mặt giải phẫu.
- Phải lưu nguồn tạo ROI.
- Không coi ROI tự động là Ground Truth nếu chưa được xác minh.

---

## 9. Data Flow Stage 6 — EAT Segmentation

### 9.1. Input

- HU volume.
- Anatomical ROI mask.
- Segmentation configuration.
- Model version nếu sử dụng deep learning.

### 9.2. Candidate methods

**Baseline:**

HU threshold kết hợp anatomical ROI.

**Deep learning:**

- 2D U-Net.
- 2.5D U-Net.
- 3D U-Net.
- 3D U-Net++.

**Hybrid:**

Anatomical ROI model + HU threshold hoặc segmentation model.

Việc lựa chọn phụ thuộc vào Ground Truth, dataset, mục tiêu và benchmark.

### 9.3. Processing

Luồng baseline minh họa:

1. Nhận HU volume.
2. Nhận anatomical ROI.
3. Áp dụng HU threshold đã được xác định.
4. Kết hợp điều kiện HU với ROI.
5. Tạo binary candidate mask.
6. Chạy postprocessing nếu được cấu hình.
7. Lưu prediction.

Đây là quy trình minh họa. HU threshold và ROI protocol phải được xác nhận trước khi sử dụng để đánh giá.

### 9.4. Output

```json
{
  "segmentation_id": "SEG_PSEUDO_001",
  "method": "PENDING",
  "model_version": null,
  "config_version": "PENDING",
  "mask_path": "PENDING",
  "source_series_id": "SERIES_PSEUDO_001",
  "geometry_status": "PENDING",
  "processing_status": "PENDING"
}
```

### 9.5. Required properties

- Binary mask hoặc multi-class mask theo thiết kế.
- Kích thước phù hợp.
- Physical geometry được bảo toàn.
- Có source series.
- Có method/model version.
- Có processing configuration.
- Có trạng thái kiểm tra.

---

## 10. Data Flow Stage 7 — Postprocessing

### 10.1. Purpose

Postprocessing xử lý các thành phần mask theo quy tắc đã xác định.

Các thao tác có thể gồm:

- Connected component filtering.
- Morphological operations.
- Hole filling.
- Small component removal.
- ROI boundary enforcement.

Không được áp dụng tùy tiện vì có thể loại bỏ vùng EAT thật hoặc làm thay đổi thể tích.

### 10.2. Input

- Raw segmentation mask.
- Postprocessing configuration.

### 10.3. Output

- Final candidate mask.
- Postprocessing metadata.
- Difference report giữa raw và final mask.

### 10.4. Rules

- Lưu raw mask riêng.
- Không ghi đè raw prediction.
- Ghi rõ thao tác.
- Có thể tắt postprocessing để đối chiếu.
- Đánh giá tác động lên volume.

---

## 11. Data Flow Stage 8 — Volume Quantification

### 11.1. Input

- Final EAT mask.
- Physical voxel spacing.
- Image geometry.

### 11.2. Calculation

\[
V_{voxel}=S_x\times S_y\times S_z
\]

\[
V_{EAT}=N_{EAT}\times V_{voxel}
\]

\[
V_{EAT}(mL)=\frac{N_{EAT}\times S_x\times S_y\times S_z}{1000}
\]

Nếu khoảng cách slice không đồng nhất hoặc hình học ảnh phức tạp, cần tính thể tích dựa trên physical geometry phù hợp thay vì giả định một slice spacing cố định.

### 11.3. Output

```json
{
  "segmentation_id": "SEG_PSEUDO_001",
  "voxel_count": null,
  "spacing_x_mm": null,
  "spacing_y_mm": null,
  "spacing_z_mm": null,
  "voxel_volume_mm3": null,
  "eat_volume_mm3": null,
  "eat_volume_ml": null,
  "calculation_version": "PENDING"
}
```

### 11.4. Validation

- Mask và image geometry tương thích.
- Spacing có giá trị hợp lệ.
- Voxel count được tính chính xác.
- Đơn vị mm³ và mL không bị nhầm.
- Kết quả có thể tính lại từ mask.

---

## 12. Data Flow Stage 9 — Quality Control

### 12.1. Purpose

Kiểm tra tính hợp lệ của kết quả trước khi hiển thị hoặc xuất.

### 12.2. Technical QC

- Mask shape validation.
- Geometry validation.
- Empty mask detection.
- Non-finite volume detection.
- Invalid spacing detection.
- Processing error detection.
- Output file integrity.

### 12.3. Anatomical QC

- ROI boundary.
- EAT location.
- Possible inclusion of paracardial fat.
- Missing anatomical regions.
- Segmentation discontinuity.
- Obvious false-positive regions.

Các kiểm tra giải phẫu phải dựa trên tiêu chí được xác nhận bởi chuyên gia.

### 12.4. QC output

```json
{
  "qc_status": "PENDING",
  "technical_checks": [],
  "anatomical_review_required": true,
  "warnings": [],
  "errors": []
}
```

QC kỹ thuật pass không có nghĩa kết quả segmentation chính xác về mặt lâm sàng.

---

## 13. Data Flow Stage 10 — Visualization

### 13.1. Input

- Original CT or display-ready CT volume.
- Segmentation mask.
- ROI mask.
- Volume result.
- QC status.

### 13.2. Display

Giao diện hiển thị:

- Axial CT.
- Segmentation overlay.
- ROI overlay.
- Slice navigation.
- Window/Level.
- EAT voxel count.
- EAT volume.
- Model/method version.
- Processing status.
- Review status.

### 13.3. Overlay integrity

Overlay phải được ánh xạ đúng vào CT.

Nếu ảnh đã được resample hoặc crop, phải áp dụng đúng transform khi hiển thị mask.

Không được chỉ căn chỉnh bằng kích thước pixel mà bỏ qua orientation, origin và spacing.

---

## 14. Data Flow Stage 11 — Human Review

### 14.1. Review workflow

Người dùng kiểm tra:

1. Ảnh CT gốc.
2. ROI.
3. EAT mask.
4. Những vùng nghi ngờ.
5. Kết quả volume.
6. QC warnings.

### 14.2. Review decisions

| Status | Meaning |
|---|---|
| `NOT_REVIEWED` | Chưa kiểm tra |
| `ACCEPTED` | Chấp nhận kết quả |
| `NEEDS_CORRECTION` | Cần chỉnh sửa |
| `REJECTED` | Không chấp nhận kết quả |
| `INCONCLUSIVE` | Chưa đủ căn cứ kết luận |

### 14.3. Manual correction flow

Nếu cần chỉnh sửa:

1. Giữ nguyên AI prediction.
2. Tạo corrected mask version mới.
3. Lưu thông tin người chỉnh sửa.
4. Lưu thời điểm.
5. Tính lại voxel count.
6. Tính lại volume.
7. Hiển thị cả kết quả AI ban đầu và kết quả đã chỉnh sửa.

### 14.4. Review record

```json
{
  "review_id": "REVIEW_PSEUDO_001",
  "segmentation_id": "SEG_PSEUDO_001",
  "reviewer_id": "PSEUDONYMIZED_USER",
  "decision": "NOT_REVIEWED",
  "correction_applied": false,
  "corrected_mask_version": null,
  "review_timestamp": null,
  "comments": null
}
```

Không ghi thông tin nhận dạng bệnh nhân vào review comments.

---

## 15. Data Flow Stage 12 — Result Export

### 15.1. Export content

Kết quả có thể bao gồm:

- Case pseudonymized ID.
- Source series reference.
- EAT segmentation mask.
- EAT volume.
- Voxel count.
- Physical spacing.
- Model/method version.
- Processing configuration.
- QC status.
- Review status.
- Processing timestamp.

### 15.2. Export formats

Tùy nhu cầu và khả năng hỗ trợ:

- JSON for metadata.
- CSV for quantitative summaries.
- NIfTI for research image volumes and masks.
- DICOM SEG for interoperable segmentation, when correctly implemented.
- PDF for human-readable summary.

Không xuất mask thành DICOM SEG nếu chưa xác minh đúng DICOM reference, geometry và segmentation metadata.

### 15.3. Export rules

- Không xuất PHI nếu không cần thiết.
- Không ghi nhãn `clinically validated` nếu chưa có bằng chứng.
- Ghi model version.
- Ghi processing version.
- Ghi review status.
- Giữ liên kết với source data theo cơ chế bảo mật.

---

## 16. Data Flow for Ground Truth

Ground Truth là dữ liệu quan trọng nhất đối với supervised learning và benchmark.

### 16.1. Ground Truth creation flow

```mermaid
flowchart TD
    A["Original CT"]
    B["Expert annotation"]
    C["Annotation storage"]
    D["Label mapping"]
    E["Geometry validation"]
    F["Expert review"]
    G{"Approved?"}
    H["Revise annotation"]
    I["Verified Ground Truth"]
    J["Dataset versioning"]
    K["Training / Benchmark"]

    A --> B --> C --> D --> E --> F --> G
    G -- No --> H --> B
    G -- Yes --> I --> J --> K
```

### 16.2. Ground Truth requirements

- Source CT phải xác định được.
- Mask phải ánh xạ đúng CT.
- Label semantics phải rõ ràng.
- Anatomical definition phải được xác nhận.
- HU range phải được ghi lại nếu có.
- Annotation source phải được lưu.
- Review status phải rõ ràng.
- Version phải được quản lý.

### 16.3. Ground Truth status

| Status | Meaning |
|---|---|
| `UNKNOWN` | Chưa xác định |
| `UNVERIFIED` | Chưa xác minh |
| `UNDER_REVIEW` | Đang kiểm tra |
| `VERIFIED` | Đã xác minh |
| `REJECTED` | Không chấp nhận |

Không đưa mask chưa xác minh vào benchmark như Ground Truth chính thức.

---

## 17. Data Flow for Training

### 17.1. Input

- CT volume.
- Verified Ground Truth.
- Dataset manifest.
- Patient-level split manifest.
- Training configuration.

### 17.2. Processing

```mermaid
flowchart TD
    A["Dataset Inventory"]
    B["Ground Truth Verification"]
    C["Patient-level Split"]
    D["Preprocessing"]
    E["Training Data Loader"]
    F["Model Training"]
    G["Validation"]
    H["Checkpoint Selection"]
    I["Model Evaluation"]
    J["Model Card"]

    A --> B --> C --> D --> E --> F --> G --> H --> I --> J
```

### 17.3. Training rules

- Split theo patient, không theo slice.
- Không để cùng bệnh nhân xuất hiện trong nhiều split.
- Không sử dụng test set để chọn model.
- Lưu random seed.
- Lưu preprocessing config.
- Lưu checkpoint.
- Lưu training log.
- Lưu dataset version.
- Ghi rõ dữ liệu bị loại.

Nếu dữ liệu chưa đủ Ground Truth đáng tin cậy, chỉ thực hiện preprocessing, pipeline validation hoặc demo baseline phù hợp; chưa thực hiện supervised training chính thức.

---

## 18. Data Flow for Benchmarking

### 18.1. Input

- Frozen test manifest.
- Verified Ground Truth.
- Model checkpoint.
- Model configuration.
- Metric configuration.

### 18.2. Processing

1. Load test cases.
2. Run inference.
3. Save predictions.
4. Compare with Ground Truth.
5. Calculate segmentation metrics.
6. Calculate volume metrics.
7. Calculate runtime.
8. Aggregate results.
9. Generate benchmark report.

### 18.3. Output

- Per-patient metrics.
- Aggregate metrics.
- Failure cases.
- Runtime summary.
- Volume agreement.
- Benchmark report.

Các metric phải tuân theo `BENCHMARK_PROTOCOL.md`.

---

## 19. Data Provenance

Mỗi output phải có thể truy xuất về dữ liệu và cấu hình nguồn.

### 19.1. Provenance relationship

```text
Original DICOM
    |
    v
Validated Series
    |
    v
HU Volume
    |
    v
Preprocessed Volume
    |
    v
ROI Version
    |
    v
Segmentation Run
    |
    v
Postprocessed Mask
    |
    v
Volume Result
    |
    v
Review / Correction
    |
    v
Exported Result
```

### 19.2. Required provenance fields

| Field | Description |
|---|---|
| source_series_id | Source series |
| source_hash | Hash of source files or manifest |
| processing_run_id | Processing run |
| preprocessing_version | Preprocessing version |
| roi_version | ROI version |
| segmentation_method | Segmentation method |
| model_version | Model version if applicable |
| config_hash | Configuration hash |
| mask_version | Mask version |
| volume_calculation_version | Calculation version |
| review_version | Review version |
| export_version | Export version |

Không sử dụng PatientName hoặc PatientID thật làm provenance key trong log không được bảo vệ.

---

## 20. Error Handling and Recovery

### 20.1. Error handling principles

- Fail safely.
- Không trả kết quả segmentation giả khi pipeline thất bại.
- Ghi rõ giai đoạn phát sinh lỗi.
- Không làm mất dữ liệu gốc.
- Cho phép chạy lại từ bước phù hợp nếu dữ liệu trung gian còn hợp lệ.
- Không dùng output của processing run thất bại như kết quả hoàn chỉnh.

### 20.2. Error categories

| Error code | Description |
|---|---|
| `DICOM_IMPORT_FAILED` | Không import được DICOM |
| `SERIES_INVALID` | Series không hợp lệ |
| `HU_CONVERSION_FAILED` | Lỗi HU conversion |
| `GEOMETRY_INVALID` | Geometry không hợp lệ |
| `PREPROCESSING_FAILED` | Lỗi preprocessing |
| `ROI_GENERATION_FAILED` | Lỗi ROI |
| `SEGMENTATION_FAILED` | Lỗi segmentation |
| `MASK_ALIGNMENT_FAILED` | Mask không khớp ảnh |
| `VOLUME_CALCULATION_FAILED` | Lỗi tính thể tích |
| `EXPORT_FAILED` | Lỗi export |

### 20.3. Recovery

Ví dụ:

- DICOM import lỗi: cho phép import lại.
- HU conversion lỗi: kiểm tra rescale metadata.
- Geometry lỗi: kiểm tra orientation và image position.
- Segmentation lỗi: chạy lại với config hợp lệ.
- Volume lỗi: kiểm tra mask và spacing.
- Export lỗi: giữ nguyên kết quả processing để export lại.

---

## 21. Data Storage Flow

```text
storage/
├── original/
│   └── {case_id}/
│       └── {study_id}/
│           └── {series_id}/
│               └── dicom/
│
├── intermediate/
│   └── {processing_run_id}/
│       ├── hu_volume/
│       ├── preprocessed/
│       └── roi/
│
├── predictions/
│   └── {processing_run_id}/
│       ├── raw_mask/
│       └── final_mask/
│
├── corrections/
│   └── {processing_run_id}/
│       └── {mask_version}/
│
├── ground_truth/
│   └── {dataset_version}/
│
├── exports/
│   └── {processing_run_id}/
│
└── logs/
    └── {processing_run_id}/
```

Cấu trúc trên là đề xuất logic. Cần xác định cơ chế lưu trữ thực tế và quyền truy cập trước khi triển khai.

---

## 22. Privacy and Data Governance

### 22.1. Data classification

| Data | Sensitivity |
|---|---|
| Original DICOM | High |
| Patient metadata | High |
| Pseudonymized image | Still potentially sensitive |
| Segmentation mask | Potentially sensitive |
| Ground Truth | Potentially sensitive |
| Experiment metrics | Lower sensitivity, depends on linkage |
| Model configuration | Usually non-PHI |
| Application logs | Must be checked for PHI |

Pseudonymization không đồng nghĩa dữ liệu đã hoàn toàn ẩn danh.

### 22.2. Privacy requirements

- Không đưa DICOM lên GitHub.
- Không gửi ảnh lên external AI API khi chưa có quyền.
- Không ghi PHI vào logs.
- Hạn chế quyền truy cập storage.
- Có cơ chế backup.
- Xác định chính sách retention.
- Kiểm tra nội dung export trước khi chia sẻ.

### 22.3. Data governance

Việc sử dụng dữ liệu bệnh viện hoặc dữ liệu bệnh nhân phải tuân thủ quyền truy cập, sự cho phép và quy định áp dụng.

Không sử dụng dữ liệu nghiên cứu hoặc dữ liệu lâm sàng ngoài phạm vi được phép.

---

## 23. MVP Data Flow Acceptance Criteria

### DICOM

- [ ] Import DICOM.
- [ ] Identify Study and Series.
- [ ] Validate series.
- [ ] Read physical geometry.
- [ ] Verify HU conversion.

### Processing

- [ ] Generate HU volume.
- [ ] Preserve image geometry.
- [ ] Generate or load ROI.
- [ ] Generate segmentation mask.
- [ ] Save processing configuration.

### Quantification

- [ ] Calculate voxel count.
- [ ] Calculate voxel volume.
- [ ] Calculate EAT volume in mm³.
- [ ] Convert volume to mL.
- [ ] Validate mask and geometry.

### Visualization and review

- [ ] Display CT.
- [ ] Display mask overlay.
- [ ] Display EAT volume.
- [ ] Allow review.
- [ ] Preserve original AI mask after correction.
- [ ] Recalculate volume after correction.

### Export and provenance

- [ ] Export quantitative result.
- [ ] Record method/model version.
- [ ] Record processing run.
- [ ] Preserve source reference.
- [ ] Protect sensitive data.

Các tiêu chí này chỉ xác nhận luồng phần mềm hoạt động đúng theo thiết kế, không chứng minh độ chính xác lâm sàng.

---

## 24. Final Data Flow Principle

CardioFat AI phải bảo đảm:

1. Original DICOM luôn được bảo toàn.
2. HU conversion được thực hiện đúng.
3. Image geometry luôn được theo dõi.
4. Anatomical ROI phải có nguồn và trạng thái xác minh.
5. Segmentation mask phải liên kết với source image.
6. Volume phải được tính từ mask và physical geometry.
7. Mọi chỉnh sửa phải tạo version mới.
8. Kết quả phải có thể truy xuất và tái tạo.
9. Ground Truth phải được xác minh trước khi sử dụng cho benchmark chính thức.
10. Mọi tuyên bố về hiệu quả AI phải dựa trên kết quả thực nghiệm thực tế.

**End of document.**

## Training preparation and hardening update

New offline path: externally confirmed RGB encoding and slice correspondence -> binary EAT mask on source HU grid -> permission/review/completeness/HU checks -> explicit patient-level partition validation -> immutable nnU-Net NIfTI export with geometry and voxel read-back/checksums. No rescale, resampling, training or network transfer occurs in preparation. See docs/training/TRAINING_READINESS_AND_COLAB.md.

Inference metadata now distinguishes EAT, PERICARDIUM, HEART, GENERAL_FAT, SYNTHETIC and UNSPECIFIED. AVAILABLE registrations require an explicit segmentation type. Generic mask volume is labeled by target rather than presumed EAT. The Web client displays that type.

A bounded spooled request-body middleware rejects oversized declared/chunked bodies before multipart parsing. Service-level file count/byte validation remains active. This adds local temporary I/O and does not provide per-user quotas, concurrency limits or clinical security certification.

## Verified Visual Lab pilot update

A later authorized read-only reconstruction established four complete-mapping cases/166 slices after exact intensity-verified integer translations and independent pure-red annotation checks. Five of nine valid-UID series were excluded; 498 malformed-UID instances remain excluded. The earlier case-001 preview is superseded by stricter QA; use case-004. Research policy vl-mixed-ignore-v1 labels pure red as EAT and mixed red-bearing pixels as ignore=2. No ambiguous voxel was forced into EAT/background. Partial-label nnU-Net export and a fixed 2 train / 1 validation / 1 held-out internal test split were written outside Git. This enables feasibility training only, not a dense-reference full-volume benchmark. See reports/training_preparation/VISUAL_LAB_PILOT_REPORT.md for evidence, sources and limitations. Prior statements that no real export exists describe the earlier preparation stage. No training or cloud upload has run.

## Current full-data recovery status (2026-11-07)

This update supersedes the four-case training pilot above. All 878 original DICOM instances now have separate technical copies with internal UIDs and 20 validated HU volumes; originals retain their original metadata, including malformed UIDs. Ten cases / 419 CT slices have partial masks with 391 technically verified annotation planes; 28 entire slices, mixed red-bearing boundaries and uncovered translated bitmap margins are ignore=2. Ten other cases / 459 slices await reliable correspondence. GroundTruth-FatRange and HigherRange were inventoried, not accepted as independent reference labels by this recovery.

The old Dataset501 four-case export is superseded for training because translated footprint margins were not explicitly ignored. No training used that export. Source PatientID grouping is recorded privately, not independently adjudicated patient identity. The owner reports physician acceptance; transformed-overlay and complete anatomical coverage review remain pending. No clinical validation or dense full-volume benchmark eligibility is claimed.

The owner chose to recover more data before choosing a split: no new split, training or upload was performed. See [full normalization report](../../reports/training_preparation/FULL_DATA_NORMALIZATION_REPORT.md) and its redacted QA JSON. Private HU/mask derivatives and source maps remain outside Git.

## Approved 6/2/2 handoff (2026-11-07)

After additional recovery diagnostics, the owner explicitly approved 6 training / 2 validation / 2 independent test cases. This supersedes the earlier split deferral. A fresh private Dataset502_CardioFatPartialV2 export contains 10 cases / 419 CT slices / 391 matched annotation planes with explicit ignore=2. Ten unresolved cases remain excluded; no unknown voxel became a negative label. All NIfTI voxel/grid read-backs passed. The independent test has only partial references; it is not a dense full-volume EAT benchmark.

An allowlisted Colab development bundle contains only the 8 training/validation cases, dataset.json, fixed fold-0 splits and a checksum manifest. No original DICOM/BMP, holdout images/labels or private source mapping is included. Local creation of this bundle does not authorize cloud transfer. The notebook checks the frozen manifest, files, geometry, GPU and installed ignore-label behavior before planning. Installation, preprocessing and training have separate explicit start controls. No package was installed locally and no training/upload occurred.

Experiment: EXP-NNUNET2D-20261107-001, PLANNED. The local PyTorch build is CPU-only. Colab GPU connection, exact cloud-destination authorization, runtime dependency checks and training budget remain pending. See [Colab preparation report](../../reports/training_preparation/COLAB_PREPARATION_REPORT.md). Clinical validation remains NOT_VALIDATED.


## Completed pilot / local inference update (2026-11-07)

### Local descriptive reporting (2026-11-18)

Selected immutable mask → geometry-validated draft copy → backend physical
measurement and selected-voxel HU statistics → deterministic versioned report
draft → operator checklist/notes → recomputed preview → explicit acknowledgement
→ new immutable mask/report revision → read-only saved report history.

All mask and note changes invalidate preview approval. No external language
model, patient-data transfer, clinical risk score or diagnosis is involved.
HU/geometry/core volume formulas and model/checkpoint results are unchanged.

Supersedes earlier NOT_RUN/RUNNING preparation states: EXP-NNUNET2DPILOT-20261107-001 completed 20 epochs. Validation on two partially labeled development cases: Dice 0.8244795, IoU 0.7042611. Holdout evaluation NOT_RUN. No complete-reference volume accuracy or clinical validation is established.

The local nnU-Net adapter consumes HU ZYX once, passes backend-derived ZYX spacing to the official predictor, and uses its crop/resample/normalize/inverse transforms. Outer normalization and patching are rejected for this adapter. Output probabilities must match the original array dimensions; the validated mask receives the original LPS physical grid before volume measurement. Full manifest and checkpoint hashes are verified before trusted checkpoint deserialization. No weight download occurs.

Windows uses the pinned official nnU-Net revision in requirements-nnunet.txt. PyTorch 2.15.0+cpu was preserved; timm changed from 1.0.31 to 1.0.22 to satisfy dynamic-network-architectures. pip check passed. Checkpoint and registration remain outside Git. The backend reads CARDIOFAT_MODEL_CONFIG or its local storage model_config.json. Web allows explicitly runnable EXPERIMENTAL entries while retaining review warnings. Original data and prior predictions are preserved.

Evidence: reports/training_preparation/PILOT20_TRAINING_AND_INTEGRATION_REPORT.md. Clinical status remains NOT_VALIDATED.


## Local CUDA inference update (2026-11-08)

The local pilot registry detects CUDA through PyTorch. On the GTX 1650 Ti (4 GB), network patches execute on GPU while the official predictor accumulates volume results in RAM. Learned preprocessing, source-grid restoration and hashes remain unchanged. CPU remains an explicit option; GPU failure is never presented as successful CPU inference.

Worker metadata records model_load_seconds, inference_and_quantification_seconds, job_processing_seconds and timing_scope. Processing excludes DICOM import, queue wait, persistence and rendering. Registry caching avoids model reloading on later same-device jobs. Restart the backend after installing the CUDA runtime. No weights, data or split changes occurred.
