# SYSTEM ARCHITECTURE — CARDIOFAT AI

**Document path:** `docs/architecture/SYSTEM_ARCHITECTURE.md`  
**Project:** CardioFat AI  
**Version:** 1.0  
**Status:** Proposed Architecture

---

## 1. Overview

### 1.1. System purpose

CardioFat AI là ứng dụng hỗ trợ phân đoạn và định lượng mô mỡ thượng tâm mạc (Epicardial Adipose Tissue — EAT) trên ảnh CT.

Hệ thống tiếp nhận dữ liệu DICOM, thực hiện tiền xử lý, tạo vùng phân đoạn EAT, tính toán thể tích và hiển thị kết quả để người dùng kiểm tra, chỉnh sửa và xác nhận.

Hệ thống được thiết kế như một ứng dụng độc lập, không yêu cầu tích hợp trực tiếp vào phần mềm quản lý bệnh viện trong MVP.

### 1.2. Main capabilities

- Import CT DICOM series.
- Validate DICOM series and metadata.
- Convert pixel values to Hounsfield Units (HU).
- Preserve physical image geometry.
- Generate anatomical ROI.
- Perform EAT segmentation.
- Calculate EAT volume.
- Visualize CT images and segmentation overlays.
- Allow manual review and correction.
- Export segmentation and quantitative results.
- Record model version and experiment metadata.

### 1.3. System boundary

CardioFat AI chỉ hỗ trợ phân đoạn và định lượng hình ảnh.

Hệ thống không tự động:

- Chẩn đoán bệnh tim mạch.
- Đưa ra kết luận bệnh lý.
- Dự đoán nguy cơ tim mạch.
- Đề xuất điều trị.
- Thay thế bác sĩ chẩn đoán hình ảnh.

Kết quả AI phải được trình bày như kết quả hỗ trợ nghiên cứu hoặc đánh giá chuyên môn, tùy theo mức độ kiểm chứng thực tế.

---

## 2. Architecture Principles

### 2.1. Modularity

Mỗi thành phần đảm nhiệm một chức năng độc lập:

- DICOM management.
- Image preprocessing.
- ROI generation.
- EAT segmentation.
- Volume quantification.
- Visualization.
- Result management.
- Experiment tracking.

Các module giao tiếp thông qua interface rõ ràng.

### 2.2. Medical image integrity

Đây là nguyên tắc quan trọng nhất của hệ thống.

Không được làm mất hoặc thay đổi sai lệch:

- HU values.
- Pixel spacing.
- Slice spacing.
- Image orientation.
- Image origin.
- Physical coordinate system.
- Image dimensions.
- DICOM series identity.

Mọi phép biến đổi ảnh phải có thông tin truy xuất và khả năng kiểm tra.

### 2.3. Human-in-the-loop

Người dùng có thể:

1. Xem ảnh CT.
2. Xem kết quả phân đoạn.
3. Kiểm tra vùng EAT.
4. Chỉnh sửa vùng phân đoạn nếu cần.
5. Chạy lại phép tính thể tích.
6. Xác nhận hoặc từ chối kết quả.

Không tự động đánh dấu kết quả là đã được bác sĩ xác nhận.

### 2.4. Reproducibility

Mỗi kết quả phải liên kết với:

- Input series.
- Dataset version.
- Preprocessing configuration.
- ROI configuration.
- Model version.
- Model checkpoint.
- Application version.
- Experiment ID nếu có.
- Thời gian xử lý.

### 2.5. Privacy and security

- Không đưa dữ liệu bệnh nhân lên dịch vụ bên ngoài nếu chưa có phê duyệt.
- Không lưu API key trong source code.
- Không đưa DICOM chứa thông tin nhận dạng lên GitHub.
- Phân quyền truy cập dữ liệu.
- Có cơ chế kiểm soát dữ liệu đầu vào và dữ liệu xuất ra.
- Ghi log kỹ thuật nhưng không ghi thông tin định danh bệnh nhân.

---

## 3. High-Level Architecture

```mermaid
flowchart TB
    USER["User / Radiologist"]

    subgraph UI["Presentation Layer"]
        WEB["Web Interface"]
        VIEWER["CT Viewer"]
        RESULT["Segmentation & Volume Results"]
    end

    subgraph APP["Application Layer"]
        API["Application API"]
        JOB["Processing Job Manager"]
        PROJECT["Study / Case Manager"]
        REVIEW["Review Manager"]
        EXPORT["Export Manager"]
    end

    subgraph CORE["Medical Image Processing Layer"]
        DICOM["DICOM Loader & Validator"]
        HU["HU Conversion"]
        PRE["Image Preprocessing"]
        ROI["Anatomical ROI"]
        SEG["EAT Segmentation"]
        VOL["Volume Quantification"]
        QC["Quality Control"]
    end

    subgraph AI["AI Layer"]
        MODEL["Model Inference Engine"]
        REGISTRY["Model Registry"]
        CONFIG["Model Configuration"]
    end

    subgraph DATA["Data Layer"]
        DB["Application Database"]
        FILES["Local / Managed File Storage"]
        LOG["Experiment & Audit Logs"]
    end

    USER --> WEB
    WEB --> API
    WEB --> VIEWER
    API --> JOB
    API --> PROJECT
    API --> REVIEW
    API --> EXPORT

    JOB --> DICOM
    DICOM --> HU
    HU --> PRE
    PRE --> ROI
    ROI --> SEG
    SEG --> VOL
    VOL --> QC

    SEG --> MODEL
    MODEL --> REGISTRY
    MODEL --> CONFIG

    API --> DB
    DICOM --> FILES
    SEG --> FILES
    VOL --> DB
    REVIEW --> DB
    JOB --> LOG

    QC --> RESULT
    RESULT --> WEB
    EXPORT --> FILES
```

Sơ đồ trên mô tả kiến trúc logic. Không yêu cầu tất cả thành phần phải triển khai thành microservice.

---

## 4. Recommended Architecture Style

### 4.1. Modular monolith

Đề xuất sử dụng kiến trúc modular monolith cho MVP.

Lý do:

- Dễ triển khai trong thời gian ngắn.
- Dễ debug và kiểm thử.
- Không phát sinh độ phức tạp của distributed system.
- Phù hợp với nhóm phát triển nhỏ.
- Có thể tách module thành service khi cần mở rộng.

Không nên xây dựng microservices ngay từ đầu nếu chưa có yêu cầu rõ ràng về tải, phân quyền, triển khai hoặc mở rộng độc lập.

### 4.2. Logical modules

| Module | Responsibility |
|---|---|
| Case Management | Quản lý ca CT |
| DICOM Management | Import và kiểm tra DICOM |
| Image Processing | Xử lý ảnh và hình học |
| ROI Engine | Tạo hoặc quản lý anatomical ROI |
| Segmentation Engine | Phân đoạn EAT |
| AI Inference | Chạy model |
| Volume Engine | Tính thể tích |
| Visualization | Hiển thị CT và mask |
| Review | Kiểm tra và chỉnh sửa |
| Export | Xuất kết quả |
| Experiment Tracking | Ghi nhận thí nghiệm |
| Audit & Security | Quản lý hoạt động và truy cập |

---

## 5. Technology Architecture

Công nghệ cuối cùng cần được xác nhận trước khi triển khai. Phương án tham khảo cho MVP:

| Layer | Candidate technology | Purpose |
|---|---|---|
| Programming language | Python | Image processing and AI |
| Backend | FastAPI | Application API |
| Frontend | HTML/CSS/JavaScript or lightweight framework | User interface |
| DICOM | pydicom | DICOM metadata and pixel access |
| Image processing | SimpleITK | Medical image geometry and processing |
| Numerical computing | NumPy, SciPy | Array operations |
| Deep learning | PyTorch | Model training and inference |
| Segmentation utilities | MONAI | Medical imaging AI utilities |
| Visualization | OHIF / Cornerstone3D or VTK-based viewer | CT visualization |
| Database | SQLite initially; PostgreSQL later | Application metadata |
| File storage | Local protected storage | DICOM, masks, derived data |
| Experiment tracking | JSON/CSV initially | Reproducible experiment logs |

### 5.1. Technology selection notes

Không bắt buộc sử dụng tất cả công nghệ trong bảng.

Đặc biệt:

- Không cần triển khai OHIF hoặc Cornerstone3D nếu MVP chỉ cần viewer đơn giản và nhóm đã có phương án phù hợp.
- SQLite có thể đủ cho prototype chạy trên một máy.
- PostgreSQL phù hợp hơn khi có nhiều người dùng hoặc cần triển khai server.
- MONAI chỉ nên được đưa vào khi có nhu cầu thực tế về training/inference pipeline.
- Không phụ thuộc vào một thư viện viewer duy nhất nếu chưa kiểm tra khả năng hiển thị DICOM, mask và đồng bộ tọa độ.

---

## 6. DICOM Management Module

### 6.1. Responsibilities

Module này đảm nhiệm:

- Import DICOM files.
- Group files by Study and Series.
- Validate series consistency.
- Read image dimensions.
- Read pixel spacing.
- Read image orientation and position.
- Read rescale slope and intercept.
- Sort slices using physical position.
- Detect incomplete or inconsistent series.

### 6.2. Input

- DICOM directory.
- DICOM file collection.
- User-selected CT series.

### 6.3. Output

A validated image volume and associated metadata.

```python
class DicomVolume:
    image: object
    series_uid: str
    study_uid: str
    dimensions: tuple
    spacing: tuple
    origin: tuple
    direction: tuple
    hu_conversion_applied: bool
    metadata: dict
```

Đây là interface minh họa. Kiểu dữ liệu cụ thể sẽ được quyết định theo thư viện triển khai.

### 6.4. Validation requirements

- Không trộn nhiều Series Instance UID.
- Không chỉ sắp xếp slice theo tên file.
- Kiểm tra orientation và position.
- Kiểm tra pixel dimensions.
- Kiểm tra khoảng cách giữa các lát cắt.
- Kiểm tra rescale metadata.
- Cảnh báo khi series thiếu lát hoặc không nhất quán.

### 6.5. HU conversion

Công thức cơ bản:

\[
HU = PixelValue \times RescaleSlope + RescaleIntercept
\]

Phải kiểm tra cách thư viện đọc DICOM để tránh áp dụng rescale hai lần.

Không giả định mọi CT đều sử dụng cùng một slope hoặc intercept.

---

## 7. Image Processing Module

### 7.1. Responsibilities

- HU conversion verification.
- Image orientation handling.
- Optional resampling.
- Image normalization for model input.
- ROI preparation.
- Geometry preservation.
- Intermediate image generation.

### 7.2. Coordinate integrity

Mọi thao tác như crop, resize, resample hoặc orientation transform phải có khả năng ánh xạ kết quả về không gian vật lý của ảnh gốc.

Không được chỉ lưu một NumPy array mà bỏ toàn bộ metadata hình học nếu kết quả cần được đối chiếu với DICOM.

### 7.3. Processing metadata

```json
{
  "source_series_id": "PSEUDONYMIZED_SERIES_ID",
  "source_dimensions": null,
  "source_spacing": null,
  "source_origin": null,
  "source_direction": null,
  "resampling_applied": false,
  "normalization_applied": false,
  "hu_conversion_applied": true,
  "processing_version": "PENDING"
}
```

Các giá trị thực tế phải được lấy từ dữ liệu.

---

## 8. Anatomical ROI Module

### 8.1. Purpose

EAT không thể được xác định chính xác chỉ bằng HU threshold vì mô mỡ ngoài màng ngoài tim cũng có thể có HU tương tự.

ROI module có nhiệm vụ xác định vùng giải phẫu giới hạn bởi lá tạng màng ngoài tim để phân biệt EAT với mỡ ngoài màng ngoài tim.

### 8.2. Candidate approaches

- Manual ROI.
- Semi-automatic ROI.
- Anatomical segmentation model.
- Pericardium segmentation model.
- Hybrid approach.

### 8.3. Output

```python
class ROIResult:
    roi_mask: object
    source: str
    method_version: str
    confidence: float | None
    review_status: str
```

Confidence chỉ được sử dụng nếu phương pháp tạo ra giá trị confidence có ý nghĩa và được định nghĩa rõ. Không tự đặt confidence cho kết quả threshold hoặc manual ROI.

### 8.4. Important constraints

- ROI phải được kiểm tra về mặt giải phẫu.
- Phải phân biệt EAT và paracardial fat.
- Không giả định mọi dataset có cùng quy trình tạo ROI.
- ROI chưa được xác minh phải được đánh dấu `UNVERIFIED`.

---

## 9. EAT Segmentation Module

### 9.1. Purpose

Tạo binary mask biểu diễn vùng EAT trong không gian ảnh CT.

### 9.2. Candidate methods

| Method | Role |
|---|---|
| HU threshold + ROI | Baseline |
| 2D U-Net | Candidate deep learning model |
| 2.5D U-Net | Candidate deep learning model |
| 3D U-Net | Candidate volumetric model |
| 3D U-Net++ | Candidate volumetric model |
| Hybrid ROI + deep learning | Future candidate |

Không coi danh sách này là kết luận model cuối cùng.

### 9.3. Segmentation output

```python
class SegmentationResult:
    mask: object
    model_id: str
    model_version: str
    method: str
    source_series_id: str
    processing_time_seconds: float | None
    status: str
```

### 9.4. Output requirements

- Mask phải cùng không gian hình học với ảnh CT tương ứng hoặc có transform rõ ràng.
- Có thể hiển thị overlay.
- Có thể lưu mask riêng.
- Có thông tin model/method version.
- Có trạng thái kiểm tra.
- Có khả năng tái tạo kết quả từ config.

---

## 10. Volume Quantification Module

### 10.1. Purpose

Tính thể tích EAT dựa trên mask và voxel spacing.

### 10.2. Calculation

\[
V_{voxel} = S_x \times S_y \times S_z
\]

\[
V_{EAT} = N_{EAT} \times V_{voxel}
\]

Đổi từ mm³ sang mL:

\[
V_{EAT}(mL) = \frac{N_{EAT}\times S_x\times S_y\times S_z}{1000}
\]

Trong đó:

- \(N_{EAT}\): số voxel được gán nhãn EAT.
- \(S_x, S_y, S_z\): kích thước voxel theo mm.

Cần xác định đúng spacing thực tế, đặc biệt với dữ liệu có khoảng cách slice không đồng nhất.

### 10.3. Output

```json
{
  "voxel_count": null,
  "voxel_volume_mm3": null,
  "total_volume_mm3": null,
  "total_volume_ml": null,
  "calculation_method": "MASK_VOXEL_COUNT",
  "geometry_source": "SOURCE_DICOM",
  "status": "PENDING"
}
```

### 10.4. Validation

- Kiểm tra mask dimensions.
- Kiểm tra spacing.
- Kiểm tra voxel count.
- Kiểm tra mask geometry.
- Kiểm tra phép đổi đơn vị.
- Không tính thể tích từ ảnh PNG/BMP nếu thiếu thông tin hình học đáng tin cậy.

---

## 11. Visualization Module

### 11.1. Purpose

Hiển thị CT image, segmentation mask và kết quả định lượng.

### 11.2. Main components

- Axial CT viewer.
- Slice navigation.
- Window/Level controls.
- Segmentation overlay.
- Mask visibility toggle.
- ROI visibility toggle.
- EAT volume display.
- Review and correction controls.

### 11.3. Visualization requirements

- Overlay phải khớp vị trí với CT.
- Không được tự resize mask mà không áp dụng transform tương ứng.
- Cho phép bật/tắt mask.
- Cho phép xem từng slice.
- Thể hiện trạng thái chưa review và đã review.
- Có khả năng đối chiếu ảnh gốc với ảnh xử lý.

### 11.4. Manual correction

Nếu hỗ trợ chỉnh sửa mask:

- Lưu mask gốc từ AI.
- Lưu mask sau chỉnh sửa.
- Ghi nhận người chỉnh sửa.
- Ghi nhận thời gian.
- Ghi nhận version.
- Không ghi đè prediction ban đầu.

---

## 12. Application Data Model

Các thực thể logic:

```text
User
  |
  +--- Case
         |
         +--- Study
                |
                +--- Series
                       |
                       +--- Image Volume
                       |
                       +--- Processing Run
                              |
                              +--- ROI Result
                              |
                              +--- Segmentation Result
                              |
                              +--- Volume Result
                              |
                              +--- Review
                              |
                              +--- Export
```

### 12.1. Core entities

| Entity | Purpose |
|---|---|
| User | Người sử dụng |
| Case | Ca xử lý |
| Study | DICOM study |
| Series | DICOM series |
| ProcessingRun | Một lần chạy pipeline |
| ROIResult | Kết quả ROI |
| SegmentationResult | Kết quả segmentation |
| VolumeResult | Kết quả định lượng |
| Review | Thông tin kiểm tra |
| ModelVersion | Thông tin model |
| Experiment | Thông tin thí nghiệm |
| AuditLog | Nhật ký hoạt động |

### 12.2. Data separation

Phân biệt:

- Original DICOM.
- Derived images.
- AI prediction mask.
- Manually corrected mask.
- Ground Truth.
- Exported report.

Không lưu tất cả trong cùng một thư mục không có phân loại.

---

## 13. Storage Architecture

### 13.1. Original data

```text
storage/
└── original/
    └── {case_id}/
        └── {study_id}/
            └── {series_id}/
                └── dicom/
```

Original data phải được bảo toàn, không sửa đổi trực tiếp.

### 13.2. Derived data

```text
storage/
└── derived/
    └── {case_id}/
        └── {processing_run_id}/
            ├── preprocessed/
            ├── roi/
            ├── predictions/
            ├── corrected_masks/
            ├── visualizations/
            └── reports/
```

### 13.3. Model storage

```text
models/
├── registry/
├── checkpoints/
├── configs/
└── model_cards/
```

Không commit checkpoint lớn hoặc dữ liệu y tế nhạy cảm lên repository công khai.

### 13.4. Backup and retention

Chính sách backup, thời gian lưu trữ và xóa dữ liệu phải được xác định theo quyền quản lý dữ liệu thực tế.

Không tự động xóa dữ liệu gốc khi hoàn tất processing run.

---

## 14. API Architecture

Các API dưới đây là thiết kế đề xuất.

### 14.1. Case APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/cases` | Create case |
| GET | `/api/cases` | List cases |
| GET | `/api/cases/{case_id}` | Case details |
| DELETE | `/api/cases/{case_id}` | Delete case, subject to authorization and retention policy |

### 14.2. DICOM APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/cases/{case_id}/dicom/import` | Import DICOM |
| GET | `/api/cases/{case_id}/series` | List series |
| GET | `/api/series/{series_id}/metadata` | Series metadata |
| POST | `/api/series/{series_id}/validate` | Validate series |

### 14.3. Processing APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/series/{series_id}/preprocess` | Preprocess CT |
| POST | `/api/series/{series_id}/roi` | Generate ROI |
| POST | `/api/series/{series_id}/segment` | Run segmentation |
| GET | `/api/processing/{run_id}` | Processing status |
| GET | `/api/processing/{run_id}/result` | Processing result |

### 14.4. Review APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/processing/{run_id}/review` | Get review state |
| POST | `/api/processing/{run_id}/review` | Submit review |
| POST | `/api/processing/{run_id}/correction` | Save corrected mask |

### 14.5. Export APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/processing/{run_id}/volume` | Get volume |
| POST | `/api/processing/{run_id}/export` | Export result |

Các API phải kiểm tra quyền truy cập, input validation và trạng thái processing.

---

## 15. Processing Job Architecture

Xử lý CT có thể mất nhiều thời gian và tiêu tốn tài nguyên.

Không nên giữ HTTP request mở cho toàn bộ quá trình inference nếu processing có thời gian chạy dài.

Đề xuất:

1. User gửi processing request.
2. Backend validate request.
3. Backend tạo `processing_run_id`.
4. Job được đưa vào processing manager.
5. Worker thực hiện pipeline.
6. Worker cập nhật trạng thái.
7. Backend trả kết quả khi hoàn thành.
8. UI lấy trạng thái thông qua polling hoặc cơ chế cập nhật phù hợp.

### 15.1. Processing states

```text
QUEUED
  |
  v
VALIDATING
  |
  v
PREPROCESSING
  |
  v
ROI_GENERATION
  |
  v
SEGMENTING
  |
  v
QUANTIFYING
  |
  v
QUALITY_CHECK
  |
  v
COMPLETED
```

Nếu xảy ra lỗi:

```text
Any Stage
   |
   v
FAILED
```

Không đánh dấu `COMPLETED` nếu thiếu output bắt buộc hoặc validation thất bại.

---

## 16. Security Architecture

### 16.1. Data protection

- Hạn chế quyền truy cập vào thư mục DICOM.
- Không hiển thị PatientName hoặc PatientID trong UI nếu không cần thiết.
- Pseudonymize dữ liệu trong experiment logs.
- Kiểm soát file upload.
- Kiểm tra định dạng và kích thước file.
- Chống truy cập trái phép vào file storage.
- Không expose thư mục chứa dữ liệu bệnh nhân qua static web server.

### 16.2. Authentication and authorization

Nếu triển khai nhiều người dùng:

- Authentication.
- Role-based access control.
- Case-level authorization.
- Audit logging.
- Session management.

MVP chạy local một người dùng có thể bắt đầu với cơ chế đơn giản hơn, nhưng không được bỏ qua bảo vệ dữ liệu.

### 16.3. Secrets management

- Sử dụng environment variables.
- Không commit `.env`.
- Không hardcode credentials.
- Không gửi DICOM tới external AI API nếu chưa có phê duyệt.

---

## 17. Testing Architecture

### 17.1. Unit tests

- HU conversion.
- DICOM metadata parsing.
- Slice ordering.
- Geometry calculations.
- Mask voxel count.
- Volume calculation.
- API input validation.

### 17.2. Integration tests

- DICOM import → preprocessing.
- Preprocessing → segmentation.
- Segmentation → volume calculation.
- Processing → result storage.
- Review → corrected mask.
- Export → output validation.

### 17.3. Medical image integrity tests

Phải có test xác minh:

- Image dimensions.
- Spacing.
- Origin.
- Direction.
- Orientation.
- Mask alignment.
- HU conversion.
- Volume calculation.

### 17.4. AI evaluation tests

Đánh giá segmentation và volume theo `BENCHMARK_PROTOCOL.md`.

Unit tests pass không đồng nghĩa model đạt độ chính xác lâm sàng.

---

## 18. Deployment Architecture

### 18.1. MVP deployment

Đề xuất chạy local trên một máy:

```text
User Browser
     |
     v
Local Web Application
     |
     v
Backend API
     |
     +--- Image Processing
     |
     +--- AI Inference
     |
     +--- Database
     |
     +--- Local File Storage
```

Ưu điểm:

- Giảm việc truyền dữ liệu y tế qua mạng.
- Dễ kiểm soát môi trường.
- Phù hợp prototype.
- Dễ debug.

### 18.2. Future deployment

Khi cần nhiều người dùng:

```text
Users
  |
  v
Web Server
  |
  v
Backend API
  |
  +--- Database
  |
  +--- Protected Object Storage
  |
  +--- Processing Queue
           |
           v
      GPU Worker
           |
           v
      Model Registry
```

Triển khai server phải có đánh giá về bảo mật, quyền truy cập, lưu trữ, backup và hiệu năng.

Không mặc định sử dụng dịch vụ cloud công cộng cho DICOM chưa được phép chia sẻ.

---

## 19. MVP Implementation Scope

### Phase 1 — DICOM foundation

- Import DICOM.
- Detect series.
- Read metadata.
- Validate geometry.
- Verify HU conversion.
- Display basic CT slices.

### Phase 2 — Baseline segmentation

- Define ROI approach.
- Implement HU threshold baseline.
- Generate mask.
- Overlay mask on CT.
- Calculate EAT volume.

### Phase 3 — Review and export

- Review segmentation.
- Correct mask.
- Recalculate volume.
- Export results.
- Save processing metadata.

### Phase 4 — AI experimentation

- Prepare verified training data.
- Implement candidate models.
- Run reproducible experiments.
- Compare against baseline.
- Update model card.

Không được bỏ qua xác minh Ground Truth để chuyển sang training chỉ nhằm hoàn thành nhanh MVP.

---

## 20. Architecture Acceptance Criteria

Kiến trúc MVP được xem là triển khai đạt yêu cầu kỹ thuật ban đầu khi:

- [ ] DICOM import hoạt động.
- [ ] Series validation hoạt động.
- [ ] HU conversion được kiểm tra.
- [ ] Geometry được bảo toàn.
- [ ] CT viewer hiển thị đúng ảnh.
- [ ] Segmentation mask có thể overlay.
- [ ] Volume calculation sử dụng physical spacing.
- [ ] AI result có model/method version.
- [ ] Người dùng có thể review kết quả.
- [ ] Original DICOM không bị thay đổi.
- [ ] Processing metadata được lưu.
- [ ] Có unit tests cho các phép tính quan trọng.
- [ ] Không có thông tin định danh bệnh nhân trong log không được bảo vệ.

Các tiêu chí trên đánh giá khả năng triển khai phần mềm, không thay thế đánh giá hiệu năng AI hoặc xác nhận lâm sàng.

---

## 21. Open Architecture Decisions

Các vấn đề cần được xác nhận trước khi chốt kiến trúc:

| Question | Current status |
|---|---|
| CT protocol: non-contrast or CCTA? | Pending |
| Final EAT anatomical definition | Requires expert confirmation |
| HU threshold protocol | Pending |
| ROI generation approach | Pending |
| Ground Truth format | Pending inspection |
| Final segmentation architecture | Pending experiments |
| Viewer technology | Pending |
| Local or server deployment | Local MVP proposed |
| Database | SQLite initially proposed |
| GPU availability | Pending |
| Multi-user support | Not required for initial MVP |

Không tự động quyết định các vấn đề này nếu chúng ảnh hưởng đến tính đúng đắn của xử lý ảnh hoặc kết quả y khoa.

---

## 22. Final Architecture Principle

CardioFat AI cần được phát triển theo thứ tự ưu tiên:

1. DICOM correctness.
2. Physical geometry integrity.
3. Ground Truth verification.
4. Anatomical ROI correctness.
5. Segmentation implementation.
6. Volume calculation.
7. Visualization and review.
8. Benchmarking.
9. Model improvement.
10. Clinical validation.

**Không tối ưu độ phức tạp của AI trước khi bảo đảm dữ liệu đầu vào, ROI, Ground Truth và phép tính thể tích là đáng tin cậy.**

**End of document.**