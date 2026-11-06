# CARDIOFAT AI — IMPLEMENTATION ROADMAP

**Tên dự án:** CardioFat AI  
**Mục tiêu:** Xây dựng hệ thống AI hỗ trợ phân đoạn và định lượng mô mỡ ngoài tim (Epicardial Adipose Tissue — EAT) từ ảnh CT.  
**Định hướng:** AI-assisted EAT Segmentation and Quantification.  
**Phiên bản mục tiêu đầu tiên:** MVP v0.1  
**Đối tượng sử dụng:** Bác sĩ, chuyên gia chẩn đoán hình ảnh và nhóm nghiên cứu.  
**Nguyên tắc:** Xây dựng MVP có thể chạy thực tế, có dữ liệu đầu vào, kết quả phân đoạn, định lượng, trực quan hóa và đánh giá bằng Ground Truth.

---

# 1. TỔNG QUAN DỰ ÁN

## 1.1. Bài toán

Mô mỡ ngoài tim (Epicardial Adipose Tissue — EAT) là mô mỡ nằm giữa bề mặt cơ tim và lá tạng của màng ngoài tim.

Việc xác định và định lượng EAT trên ảnh CT có thể cung cấp thông tin định lượng hỗ trợ nghiên cứu và đánh giá đặc điểm mô mỡ quanh tim.

Hiện tại, việc xác định vùng EAT và tính toán thể tích cần có sự tham gia của chuyên gia, đồng thời có thể mất thời gian khi xử lý nhiều lát cắt CT.

CardioFat AI hướng đến xây dựng công cụ hỗ trợ:

- Đọc dữ liệu CT DICOM.
- Xác định vùng giải phẫu tim và ranh giới màng ngoài tim.
- Phân đoạn vùng mỡ ngoài tim.
- Tính toán thể tích EAT.
- Hiển thị kết quả phân đoạn trên ảnh CT.
- Cho phép chuyên gia kiểm tra và chỉnh sửa kết quả.
- Đánh giá kết quả AI bằng dữ liệu Ground Truth.

## 1.2. Mục tiêu sản phẩm

Sản phẩm cần giải quyết được quy trình:

```text
CT DICOM
    |
    v
DICOM Processing
    |
    v
Image Preprocessing
    |
    v
Cardiac ROI / Pericardium Segmentation
    |
    v
EAT Segmentation
    |
    v
Post-processing
    |
    v
EAT Volume Calculation
    |
    v
Visualization
    |
    v
Expert Review
    |
    v
Export Results
```

## 1.3. Phạm vi MVP

MVP đầu tiên chỉ tập trung vào CT.

Các chức năng bắt buộc:

1. Upload hoặc chọn thư mục CT DICOM.
2. Kiểm tra thông tin kỹ thuật của bộ CT.
3. Chuyển DICOM thành volume 3D.
4. Hiển thị ảnh CT theo từng lát cắt.
5. Tạo vùng phân đoạn EAT bằng phương pháp baseline.
6. Hiển thị Ground Truth nếu dữ liệu có nhãn tương ứng.
7. Tính thể tích vùng EAT.
8. Hiển thị kết quả phân đoạn và các chỉ số.
9. Cho phép xuất kết quả.
10. Lưu thông tin thực nghiệm.

MVP chưa được phép tự động đưa ra chẩn đoán bệnh tim mạch hoặc kết luận nguy cơ nhồi máu cơ tim.

---

# 2. CẤU TRÚC VÀ VAI TRÒ CÁC DATASET

Các dataset hiện có trong dự án cần được phân loại trước khi sử dụng.

## 2.1. GroundTruth-CombinedRange

Đường dẫn dự kiến:

```text
dataset/GroundTruth-CombinedRange/
```

Vai trò:

- Chứa ảnh CT có hiển thị Ground Truth.
- Phục vụ nghiên cứu cách xác định vùng EAT và ranh giới giải phẫu.
- Sử dụng để đối chiếu kết quả phân đoạn của thuật toán.

## 2.2. GroundTruth-HigherRange

Đường dẫn dự kiến:

```text
dataset/GroundTruth-HigherRange/
```

Vai trò:

- Chứa một phiên bản Ground Truth với cấu hình ngưỡng hoặc phạm vi khác.
- Dùng để so sánh sự khác biệt giữa các phiên bản nhãn.
- Không được mặc định rằng đây là phiên bản tốt hơn hoặc chính xác hơn CombinedRange.

## 2.3. GroundTruth-FatRange

Đường dẫn dự kiến:

```text
dataset/GroundTruth-FatRange/
```

Vai trò:

- Chứa dữ liệu Ground Truth liên quan đến vùng mỡ.
- Dùng để tìm hiểu cách xác định vùng có đặc tính HU phù hợp với mô mỡ.
- Phục vụ việc xây dựng và kiểm tra baseline segmentation.

## 2.4. Dicom-Originals

Đường dẫn dự kiến:

```text
dataset/Dicom-Originals/
```

Vai trò:

- Chứa ảnh DICOM gốc.
- Là nguồn dữ liệu đầu vào để xử lý và tái tạo CT volume.
- Phải giữ nguyên dữ liệu gốc.
- Không được dùng ảnh BMP đã chuyển đổi để thay thế DICOM khi tính HU hoặc thể tích thực tế.

Đây là nguồn dữ liệu quan trọng nhất cho quá trình xử lý ảnh CT.

## 2.5. FatImages

Đường dẫn dự kiến:

```text
dataset/FatImages/
```

Vai trò:

- Chứa ảnh CT được xuất ra dưới dạng hình ảnh.
- Phục vụ quan sát và nghiên cứu đặc điểm vùng mỡ.
- Có thể sử dụng cho thử nghiệm hiển thị hoặc xây dựng dữ liệu nghiên cứu.

Không được mặc định ảnh trong thư mục này còn giữ đầy đủ giá trị HU gốc.

## 2.6. Nguyên tắc sử dụng dataset

Trước khi triển khai mô hình, Codex phải thực hiện:

1. Quét toàn bộ thư mục dataset.
2. Thống kê số lượng bệnh nhân.
3. Thống kê số lượng series.
4. Thống kê số lượng file DICOM.
5. Thống kê số lượng file BMP.
6. Phân loại ảnh gốc, ảnh hiển thị và nhãn.
7. Xác định mối quan hệ giữa ảnh và Ground Truth.
8. Kiểm tra khả năng ghép cặp từng bệnh nhân và từng lát cắt.
9. Kiểm tra định dạng file thực tế của Ground Truth.

**Lưu ý quan trọng:**

Các ảnh BMP có màu đỏ, xanh lá và đường viền màu không được mặc định là segmentation mask nhị phân.

Codex phải xác minh:

- Ý nghĩa từng màu.
- Màu nào biểu diễn EAT.
- Màu nào biểu diễn ranh giới màng ngoài tim.
- Màu nào biểu diễn vùng khác.
- Có tồn tại file mask riêng hay không.
- Các màu có phải chỉ là lớp phủ trực quan được tạo từ phần mềm gốc hay không.

Nếu không thể xác minh ý nghĩa nhãn, phải ghi nhận là chưa xác định và không tự suy đoán.

---

# 3. CÔNG NGHỆ SỬ DỤNG

## 3.1. Backend và xử lý AI

- Python 3.11 hoặc 3.12.
- PyTorch.
- MONAI.
- SimpleITK.
- pydicom.
- NumPy.
- SciPy.
- scikit-image.
- scikit-learn.
- nibabel.

## 3.2. Xử lý và hiển thị ảnh

- 3D Slicer: kiểm tra ảnh, tạo và chỉnh sửa nhãn chuyên gia.
- VTK hoặc PyVista: trực quan hóa 3D.
- Matplotlib: hiển thị và phân tích dữ liệu.

## 3.3. Giao diện MVP

Ưu tiên Streamlit để xây dựng bản demo nhanh.

Giao diện cần có:

- Trang tổng quan.
- Trang dữ liệu CT.
- Trang phân đoạn EAT.
- Trang so sánh Ground Truth.
- Trang thống kê kết quả.
- Trang thực nghiệm.

Không cần xây dựng giao diện quá phức tạp ở giai đoạn đầu.

## 3.4. Công cụ huấn luyện mô hình

Định hướng:

- 2D U-Net.
- 3D U-Net.
- nnU-Net v2.
- MONAI.

Không bắt đầu huấn luyện mô hình lớn khi chưa xác minh được dữ liệu nhãn.

---

# 4. ROADMAP TRIỂN KHAI

# GIAI ĐOẠN 0 — KHẢO SÁT VÀ CHUẨN HÓA DỮ LIỆU

**Mục tiêu:** Hiểu chính xác dữ liệu hiện có trước khi xây dựng thuật toán AI.

## Công việc

### 0.1. Quét dữ liệu

Xây dựng module:

```text
modules/data_inspector.py
```

Chức năng:

- Quét toàn bộ dataset.
- Đọc cấu trúc thư mục.
- Phân loại file.
- Đếm số lượng file.
- Nhận diện DICOM.
- Nhận diện BMP.
- Tạo báo cáo dataset.

### 0.2. Kiểm tra DICOM

Đọc các thông tin:

- Patient ID: chỉ dùng ID giả danh trong báo cáo.
- Study Instance UID.
- Series Instance UID.
- Modality.
- Rows.
- Columns.
- Pixel Spacing.
- Slice Thickness.
- Image Position Patient.
- Image Orientation Patient.
- Rescale Slope.
- Rescale Intercept.
- Photometric Interpretation.
- Manufacturer.
- Slice spacing thực tế.

Không xuất tên bệnh nhân, ngày sinh, số hồ sơ hoặc thông tin định danh vào báo cáo.

### 0.3. Kiểm tra Ground Truth

Xây dựng:

```text
modules/ground_truth_inspector.py
```

Chức năng:

- Đọc ảnh Ground Truth.
- Kiểm tra kích thước.
- Kiểm tra màu pixel.
- Thống kê màu xuất hiện.
- Tạo bảng màu.
- Kiểm tra sự tương ứng giữa Ground Truth và ảnh CT.
- Xác định loại nhãn có thể sử dụng.

### 0.4. Xây dựng báo cáo dataset

Tạo:

```text
outputs/dataset_report.json
outputs/dataset_report.csv
docs/dataset_analysis.md
```

Báo cáo phải có:

- Tổng số bệnh nhân.
- Tổng số series.
- Tổng số ảnh DICOM.
- Tổng số ảnh Ground Truth.
- Tổng số ảnh BMP.
- Số lượng bệnh nhân có nhãn.
- Số lượng bệnh nhân chưa có nhãn.
- Các trường hợp không ghép cặp được.
- Các trường hợp lỗi hoặc thiếu metadata.

## Tiêu chí hoàn thành

- Có báo cáo dữ liệu đầy đủ.
- Biết chính xác dữ liệu nào có thể dùng để huấn luyện.
- Biết dữ liệu nào chỉ dùng để tham khảo.
- Không tự suy đoán cấu trúc nhãn.

**Không chuyển sang giai đoạn 1 nếu chưa hiểu được cấu trúc dữ liệu.**

---

# GIAI ĐOẠN 1 — XÂY DỰNG MODULE ĐỌC VÀ XỬ LÝ DICOM

**Mục tiêu:** Chuyển dữ liệu DICOM thành CT volume 3D có đầy đủ thông tin hình học.

## Công việc

### 1.1. Xây dựng DICOM Reader

File:

```text
modules/dicom_reader.py
```

Chức năng:

- Đọc thư mục DICOM.
- Phát hiện các series khác nhau.
- Cho phép chọn series cần xử lý.
- Loại bỏ hoặc cảnh báo đối với ảnh Localizer/Scout.
- Đọc từng lát cắt.
- Sắp xếp lát cắt theo vị trí vật lý.
- Không chỉ dựa vào tên file hoặc Instance Number.

### 1.2. Chuyển đổi HU

File:

```text
modules/hu_converter.py
```

Công thức:

```text
HU = PixelValue * RescaleSlope + RescaleIntercept
```

Phải kiểm tra cách thư viện đọc DICOM có áp dụng Rescale Slope và Intercept hay chưa.

Không được áp dụng chuyển đổi HU hai lần.

### 1.3. Tạo CT Volume

File:

```text
modules/volume_builder.py
```

Yêu cầu:

- Xây dựng volume 3D.
- Giữ nguyên spacing.
- Giữ nguyên origin.
- Giữ nguyên direction.
- Kiểm tra slice spacing.
- Phát hiện lát cắt bị thiếu.
- Phát hiện khoảng cách giữa các lát cắt không đồng đều.

Sử dụng SimpleITK làm công cụ chính.

### 1.4. Xuất dữ liệu trung gian

Định dạng ưu tiên:

```text
.nii.gz
```

Lưu thêm metadata:

```text
outputs/processed/
    patient_001/
        ct_volume.nii.gz
        metadata.json
```

Không ghi thông tin nhận diện bệnh nhân vào tên file hoặc metadata xuất ra.

## Tiêu chí hoàn thành

- Đọc được DICOM.
- Chuyển đổi được HU.
- Tạo được CT volume.
- Hiển thị đúng ảnh CT.
- Kiểm tra được spacing và orientation.
- Có thể mở file NIfTI trong 3D Slicer và đối chiếu với DICOM gốc.

**Đầu ra:** Module xử lý DICOM hoạt động ổn định.

---

# GIAI ĐOẠN 2 — PHÂN TÍCH VÀ CHUẨN HÓA GROUND TRUTH

**Mục tiêu:** Chuyển Ground Truth hiện có thành dữ liệu nhãn có thể sử dụng để đánh giá và huấn luyện AI.

## Công việc

### 2.1. Phân tích nhãn

Kiểm tra các bộ:

```text
GroundTruth-CombinedRange/
GroundTruth-HigherRange/
GroundTruth-FatRange/
```

Xác định:

- Mỗi ảnh chứa những lớp nào.
- Giá trị màu tương ứng.
- Cách biểu diễn vùng EAT.
- Cách biểu diễn ranh giới màng ngoài tim.
- Các lớp có chồng lấn hay không.
- Có thể tái tạo mask từ ảnh BMP hay không.

### 2.2. Ghép cặp ảnh và nhãn

Xây dựng:

```text
modules/ground_truth_mapper.py
```

Nhiệm vụ:

- Ghép ảnh CT và Ground Truth.
- Ghép theo bệnh nhân.
- Ghép theo số thứ tự lát cắt.
- Kiểm tra kích thước ảnh.
- Kiểm tra vị trí lát cắt.
- Ghi nhận các trường hợp không khớp.

Không được ghép nhãn chỉ dựa vào tên file nếu chưa xác minh quy luật đặt tên.

### 2.3. Tạo mask

Sau khi xác minh được ý nghĩa màu:

```text
modules/mask_converter.py
```

Chuyển nhãn sang mask:

```text
labels/
    patient_001/
        eat_mask.nii.gz
        pericardium_mask.nii.gz
```

Nếu dữ liệu chỉ có ảnh BMP đã phủ màu mà không có thông tin hình học đầy đủ, phải đánh dấu là nhãn 2D tham khảo, không tự tạo thành mask 3D chính xác.

### 2.4. Kiểm tra Ground Truth

Hiển thị:

- CT gốc.
- Ground Truth.
- CT + Ground Truth Overlay.
- Các lớp nhãn riêng biệt.

Có thể sử dụng 3D Slicer để kiểm tra thủ công.

## Tiêu chí hoàn thành

- Có tài liệu giải thích ý nghĩa nhãn.
- Có quy tắc ghép ảnh và nhãn.
- Có dữ liệu mask hợp lệ.
- Xác định rõ bệnh nhân nào có thể dùng cho training và validation.
- Xác định các dữ liệu không đủ điều kiện.

**Điều kiện bắt buộc:** Không sử dụng nhãn chưa được xác minh để huấn luyện mô hình.

---

# GIAI ĐOẠN 3 — XÂY DỰNG BASELINE SEGMENTATION

**Mục tiêu:** Có phương pháp phân đoạn EAT đầu tiên để tạo ra kết quả thực nghiệm.

Không bắt đầu bằng việc train một mô hình Deep Learning mới.

## 3.1. Xây dựng HU Thresholding

File:

```text
modules/eat_segmentation.py
```

Bước đầu tiên:

- Đọc CT volume.
- Xác định vùng có đặc tính HU của mô mỡ.
- Áp dụng ngưỡng HU thử nghiệm.
- Tạo binary mask.

Khoảng HU tham khảo thường được sử dụng trong nghiên cứu CT mô mỡ là:

```text
-190 HU đến -30 HU
```

Đây chỉ là khoảng khởi đầu để thử nghiệm. Không được xem là ngưỡng phổ quát cho mọi protocol CT.

## 3.2. Xác định vùng giải phẫu

Cần phân biệt:

- Epicardial Adipose Tissue (EAT).
- Paracardial/Extrapericardial Adipose Tissue.
- Mediastinal Fat.
- Pericardium.

Không được lấy toàn bộ voxel có HU thuộc khoảng mỡ làm EAT.

Cần giới hạn vùng mỡ theo ranh giới giải phẫu màng ngoài tim.

## 3.3. Tạo ROI

Xây dựng:

```text
modules/cardiac_roi.py
```

Chức năng:

- Xác định vùng quan tâm quanh tim.
- Hỗ trợ giới hạn vùng xử lý.
- Cho phép chuyên gia chỉnh sửa ROI.
- Không phân đoạn toàn bộ ngực nếu không cần thiết.

Trong MVP, nếu chưa có model xác định ROI tự động, cho phép tạo ROI thủ công.

## 3.4. Post-processing

Thử nghiệm:

- Connected Component Analysis.
- Loại bỏ nhiễu nhỏ.
- Morphological operations.
- Kiểm tra tính liên tục giữa các lát cắt.

Không được áp dụng phép xử lý làm thay đổi đáng kể cấu trúc giải phẫu mà không kiểm tra.

## 3.5. Lưu kết quả

```text
outputs/masks/
    patient_001/
        eat_baseline_mask.nii.gz
```

## Tiêu chí hoàn thành

- Chạy được baseline trên ít nhất một bệnh nhân.
- Có mask kết quả.
- Có thể hiển thị mask trên CT.
- Có thể chỉnh sửa và kiểm tra thủ công.
- Ghi lại được các trường hợp phân đoạn sai.

---

# GIAI ĐOẠN 4 — ĐỊNH LƯỢNG EAT VÀ XÂY DỰNG MVP

**Mục tiêu:** Chuyển kết quả phân đoạn thành một sản phẩm có thể sử dụng và trình diễn.

## 4.1. Tính thể tích EAT

File:

```text
modules/volume_calculator.py
```

Công thức:

```text
VoxelVolume = SpacingX * SpacingY * SpacingZ

EATVolume_mm3 = NumberOfEATVoxels * VoxelVolume

EATVolume_ml = EATVolume_mm3 / 1000
```

Phải sử dụng spacing vật lý thực tế của volume.

Không được dùng SliceThickness thay cho khoảng cách giữa các lát cắt khi spacing thực tế khác nhau.

## 4.2. Các chỉ số định lượng

MVP cần hiển thị:

- EAT Volume (mL).
- Số lượng voxel EAT.
- Mean HU.
- Median HU.
- Min HU.
- Max HU.

Chỉ hiển thị những chỉ số có dữ liệu hợp lệ.

## 4.3. Xây dựng giao diện

Tạo giao diện bằng Streamlit.

Các trang:

### Dashboard

- Tổng số bệnh nhân.
- Tổng số ca đã xử lý.
- Số ca thành công.
- Số ca cần kiểm tra.

### DICOM Viewer

- Hiển thị CT.
- Điều hướng từng lát cắt.
- Hiển thị metadata cần thiết.

### EAT Segmentation

- Hiển thị mask.
- Overlay mask lên CT.
- Điều chỉnh ngưỡng HU.
- Điều chỉnh ROI.
- Chạy lại segmentation.

### Quantification

- EAT Volume.
- Mean HU.
- Các chỉ số định lượng.

### Ground Truth Comparison

- CT gốc.
- Ground Truth.
- AI Prediction.
- So sánh trực quan.

### Export

- Xuất kết quả JSON.
- Xuất báo cáo PDF.
- Xuất mask NIfTI.

## 4.4. Cấu trúc báo cáo

Mỗi bệnh nhân cần có báo cáo:

```json
{
  "patient_id": "P001",
  "modality": "CT",
  "method": "HU_threshold_baseline",
  "eat_volume_ml": null,
  "mean_hu": null,
  "median_hu": null,
  "segmentation_status": "requires_review",
  "ground_truth_available": false
}
```

Các giá trị null chỉ là ví dụ về schema; phần mềm phải điền kết quả tính toán thực tế.

## Tiêu chí hoàn thành

- Có giao diện hoạt động.
- Có thể tải hoặc chọn CT.
- Có thể chạy phân đoạn.
- Có thể tính thể tích.
- Có thể xem kết quả.
- Có thể xuất báo cáo.

**Đây là mốc hoàn thành MVP v0.1.**

---

# GIAI ĐOẠN 5 — THỰC NGHIỆM VÀ ĐÁNH GIÁ MVP

**Mục tiêu:** Đánh giá baseline và xác định những vấn đề cần cải thiện trước khi fine-tune model.

## 5.1. Chuẩn bị dữ liệu thực nghiệm

Phân loại:

- Dữ liệu có Ground Truth.
- Dữ liệu chưa có Ground Truth.
- Dữ liệu không đủ điều kiện xử lý.

Chia dữ liệu theo bệnh nhân, không chia ngẫu nhiên theo từng lát cắt.

Không để các lát cắt của cùng một bệnh nhân xuất hiện ở cả tập training và test.

## 5.2. Đánh giá segmentation

Nếu có Ground Truth hợp lệ, tính:

### Dice Similarity Coefficient

```text
Dice = 2 * |Prediction ∩ GroundTruth|
       / (|Prediction| + |GroundTruth|)
```

### Intersection over Union

```text
IoU = |Prediction ∩ GroundTruth|
      / |Prediction ∪ GroundTruth|
```

### Volume MAE

```text
MAE = Mean(|PredictedVolume - GroundTruthVolume|)
```

Có thể bổ sung:

- Precision.
- Recall.
- Sensitivity.
- Specificity.
- Bland–Altman Analysis.
- ICC.

Chỉ sử dụng các chỉ số phù hợp với dữ liệu và thiết kế thực nghiệm.

## 5.3. Đánh giá định lượng

So sánh:

- EAT Volume từ AI.
- EAT Volume từ Ground Truth.
- Sai số tuyệt đối.
- Sai số tương đối.
- Thời gian xử lý.

## 5.4. Phân tích lỗi

Ghi nhận:

- Phân đoạn nhầm mỡ ngoài tim.
- Phân đoạn nhầm mỡ trung thất.
- Không xác định được ranh giới màng ngoài tim.
- Bỏ sót vùng EAT.
- Lỗi do nhiễu.
- Lỗi do contrast.
- Lỗi do chuyển động.
- Lỗi do spacing hoặc chất lượng CT.

## 5.5. Báo cáo thực nghiệm

Tạo:

```text
experiments/
    experiment_config.yaml
    results.csv
    evaluate.py

docs/
    baseline_experiment_report.md
```

Báo cáo cần có:

- Dataset được sử dụng.
- Số lượng bệnh nhân.
- Phương pháp.
- Cấu hình thực nghiệm.
- Kết quả.
- Các lỗi quan sát được.
- Hạn chế.
- Hướng cải thiện.

Nếu không có Ground Truth phù hợp, chỉ báo cáo kết quả kỹ thuật và phân tích định tính. Không được tự công bố Dice, accuracy hoặc độ chính xác lâm sàng.

---

# GIAI ĐOẠN 6 — XÂY DỰNG DATASET HUẤN LUYỆN

**Mục tiêu:** Chuẩn bị dữ liệu có cấu trúc để huấn luyện mô hình Deep Learning.

## 6.1. Xây dựng bộ dữ liệu chuẩn

Định dạng:

```text
training_dataset/
    imagesTr/
    labelsTr/
    imagesTs/
    labelsTs/
    dataset.json
```

Có thể sử dụng định dạng phù hợp với nnU-Net v2 sau khi hoàn thiện dữ liệu.

## 6.2. Xây dựng Annotation Protocol

Tạo:

```text
docs/annotation_protocol.md
```

Tài liệu phải quy định:

- Định nghĩa EAT.
- Ranh giới giải phẫu.
- Phương pháp xác định vùng mỡ.
- Cách xử lý vùng không rõ ràng.
- Cách đánh nhãn.
- Quy tắc kiểm tra nhãn.
- Quy trình xử lý bất đồng giữa người gán nhãn.

Cần có chuyên gia xác nhận quy tắc annotation.

## 6.3. Annotation

Sử dụng 3D Slicer hoặc công cụ phù hợp để:

- Tạo pericardium mask.
- Tạo EAT mask.
- Kiểm tra mask theo từng lát cắt.
- Kiểm tra tính liên tục trong không gian 3D.
- Xuất mask.

## 6.4. Chia tập dữ liệu

Chia theo bệnh nhân:

- Training.
- Validation.
- Testing.

Ưu tiên giữ test set độc lập.

Không để dữ liệu của cùng một bệnh nhân xuất hiện ở nhiều tập.

## 6.5. Data Quality Check

Xây dựng script:

```text
modules/dataset_validator.py
```

Kiểm tra:

- Ảnh và nhãn cùng kích thước.
- Spacing phù hợp.
- Geometry phù hợp.
- Nhãn chỉ chứa các giá trị hợp lệ.
- Không có ảnh bị lỗi.
- Không có bệnh nhân trùng lặp giữa các tập.

## Tiêu chí hoàn thành

Có dataset huấn luyện được kiểm tra và có quy tắc annotation được xác nhận.

---

# GIAI ĐOẠN 7 — HUẤN LUYỆN VÀ FINE-TUNE AI MODEL

**Mục tiêu:** Phát triển mô hình Deep Learning hỗ trợ phân đoạn EAT tự động.

Không bắt đầu giai đoạn này khi chưa có Ground Truth đủ tin cậy.

## 7.1. Baseline Deep Learning

Ưu tiên thử nghiệm:

1. 2D U-Net.
2. 3D U-Net.
3. nnU-Net v2.

Lựa chọn kiến trúc dựa trên:

- Số lượng bệnh nhân.
- Kích thước volume.
- GPU hiện có.
- Chất lượng nhãn.
- Hiệu quả thực nghiệm.

## 7.2. Mô hình phân đoạn

Có thể nghiên cứu hai cách tiếp cận:

### Hướng A: Direct EAT Segmentation

Input:

```text
CT Volume
```

Output:

```text
EAT Mask
```

### Hướng B: Cascaded Segmentation

Model 1:

```text
CT Volume -> Pericardium Mask
```

Model 2:

```text
CT Volume + Pericardium Mask -> EAT Mask
```

Hướng B có thể giúp mô hình tập trung vào vùng giải phẫu phù hợp nhưng cần dữ liệu nhãn pericardium riêng.

Không mặc định hướng B tốt hơn khi chưa thực nghiệm.

## 7.3. Training Pipeline

Tạo:

```text
training/
    train.py
    validate.py
    predict.py
    config.yaml
    dataset.py
```

Yêu cầu:

- Data augmentation.
- Checkpoint.
- Early stopping.
- Learning rate scheduler.
- Loss function.
- Validation.
- Log training.
- Lưu model tốt nhất.

## 7.4. Fine-tuning

Sau khi có baseline:

- Đánh giá lỗi.
- Bổ sung dữ liệu.
- Cải thiện annotation.
- Fine-tune model.
- So sánh trước và sau fine-tuning.

Không sử dụng test set để điều chỉnh model.

## 7.5. Đánh giá model

So sánh:

| Chỉ số | Baseline | Fine-tuned |
|---|---:|---:|
| Dice | TBD | TBD |
| IoU | TBD | TBD |
| Volume MAE | TBD | TBD |
| Processing Time | TBD | TBD |

Không điền số liệu giả định.

## Tiêu chí hoàn thành

- Có model checkpoint.
- Có pipeline inference.
- Có báo cáo thực nghiệm.
- Có so sánh với baseline.
- Có phân tích lỗi.

---

# GIAI ĐOẠN 8 — TÍCH HỢP MODEL VÀ HOÀN THIỆN SẢN PHẨM

**Mục tiêu:** Tích hợp model tốt nhất vào hệ thống CardioFat AI.

## 8.1. Tích hợp AI

Luồng xử lý:

```text
Upload DICOM
    |
    v
DICOM Reader
    |
    v
Preprocessing
    |
    v
AI Model
    |
    v
EAT Mask
    |
    v
Post-processing
    |
    v
Quantification
    |
    v
Visualization
    |
    v
Expert Review
    |
    v
Export
```

## 8.2. Kiểm tra và chỉnh sửa

Cho phép người sử dụng:

- Xem kết quả AI.
- Bật/tắt mask.
- Điều hướng lát cắt.
- So sánh CT và mask.
- Chỉnh sửa kết quả khi cần.
- Xác nhận kết quả cuối cùng.

## 8.3. Hoàn thiện báo cáo

Báo cáo bao gồm:

- Mã bệnh nhân đã giả danh.
- Thông tin kỹ thuật CT.
- Phương pháp phân đoạn.
- EAT Volume.
- Mean HU.
- Hình ảnh minh họa.
- Trạng thái kiểm tra của chuyên gia.
- Thông tin phiên bản model.

Không đưa ra kết luận chẩn đoán hoặc khuyến nghị điều trị tự động.

## 8.4. Kiểm thử hệ thống

Kiểm tra:

- DICOM lỗi.
- DICOM thiếu lát cắt.
- Series không đồng nhất.
- CT không phù hợp.
- Model không tải được.
- GPU không đủ bộ nhớ.
- Mask không đúng kích thước.
- Xuất báo cáo lỗi.

## Tiêu chí hoàn thành

- Hệ thống chạy được end-to-end.
- Có thể xử lý dữ liệu CT.
- Có kết quả phân đoạn.
- Có kết quả định lượng.
- Có cơ chế chuyên gia kiểm tra.
- Có báo cáo.
- Có tài liệu hướng dẫn.

---

# 5. CẤU TRÚC THƯ MỤC DỰ ÁN

Codex cần duy trì cấu trúc rõ ràng, không tạo quá nhiều file trùng chức năng.

```text
CardioFat-AI/
│
├── app.py
├── requirements.txt
├── README.md
├── IMPLEMENTATION_ROADMAP.md
├── .env.example
├── .gitignore
│
├── config/
│   └── settings.yaml
│
├── dataset/
│   ├── Dicom-Originals/
│   ├── GroundTruth-CombinedRange/
│   ├── GroundTruth-HigherRange/
│   ├── GroundTruth-FatRange/
│   └── FatImages/
│
├── modules/
│   ├── data_inspector.py
│   ├── ground_truth_inspector.py
│   ├── dicom_reader.py
│   ├── hu_converter.py
│   ├── volume_builder.py
│   ├── ground_truth_mapper.py
│   ├── mask_converter.py
│   ├── cardiac_roi.py
│   ├── eat_segmentation.py
│   ├── volume_calculator.py
│   ├── visualization.py
│   └── dataset_validator.py
│
├── training/
│   ├── dataset.py
│   ├── train.py
│   ├── validate.py
│   ├── predict.py
│   └── config.yaml
│
├── experiments/
│   ├── evaluate.py
│   ├── results.csv
│   └── experiment_config.yaml
│
├── outputs/
│   ├── processed/
│   ├── masks/
│   ├── reports/
│   └── visualizations/
│
├── models/
│   └── checkpoints/
│
├── tests/
│   ├── test_dicom_reader.py
│   ├── test_hu_converter.py
│   ├── test_volume_calculator.py
│   └── test_mask_converter.py
│
└── docs/
    ├── dataset_analysis.md
    ├── annotation_protocol.md
    ├── baseline_experiment_report.md
    └── user_guide.md
```

Lưu ý:

- Không tạo các thư mục dataset nếu chưa cần thiết.
- Không di chuyển hoặc sửa đổi dữ liệu DICOM gốc.
- Không commit dữ liệu bệnh nhân lên GitHub.
- Không commit model checkpoint dung lượng lớn nếu chưa có chủ đích.
- Không hardcode đường dẫn máy tính cá nhân.
- Đường dẫn dataset phải cấu hình được.

---

# 6. NGUYÊN TẮC LÀM VIỆC DÀNH CHO CODEX

Codex phải tuân thủ những nguyên tắc sau trong toàn bộ dự án.

## 6.1. Làm theo từng giai đoạn

Không triển khai toàn bộ dự án trong một lần.

Quy trình:

```text
Read Roadmap
    |
    v
Analyze Current Project
    |
    v
Implement Current Phase
    |
    v
Run Tests
    |
    v
Check Acceptance Criteria
    |
    v
Update Documentation
    |
    v
Wait for Next Phase
```

## 6.2. Không tự ý bỏ qua bước kiểm tra dữ liệu

Đặc biệt:

- Không tự suy đoán nhãn.
- Không tự gán màu thành EAT mask khi chưa xác minh.
- Không sử dụng BMP thay cho DICOM khi tính HU.
- Không giả định các series DICOM thuộc cùng một volume.
- Không ghép ảnh và nhãn khi chưa xác nhận tương ứng.
- Không sử dụng dữ liệu chưa xác minh để huấn luyện.

## 6.3. Đảm bảo tính chính xác vật lý

Khi xử lý CT:

- Giữ đúng spacing.
- Giữ đúng origin.
- Giữ đúng direction.
- Kiểm tra HU.
- Kiểm tra thứ tự lát cắt.
- Kiểm tra khoảng cách lát cắt.
- Không thay đổi geometry khi không có lý do.

## 6.4. Không bịa kết quả

Codex không được:

- Tự tạo Dice score.
- Tự tạo accuracy.
- Tự tạo số lượng bệnh nhân.
- Tự tạo kết quả thực nghiệm.
- Tự khẳng định model chính xác khi chưa kiểm chứng.
- Tự khẳng định sản phẩm đạt chuẩn lâm sàng.

Nếu chưa có dữ liệu, ghi rõ:

```text
TBD — Chưa có dữ liệu thực nghiệm.
```

## 6.5. Kiểm thử sau mỗi giai đoạn

Mỗi module phải có:

- Kiểm tra đầu vào.
- Kiểm tra đầu ra.
- Xử lý lỗi.
- Log.
- Unit test phù hợp.

Sau khi hoàn thành mỗi giai đoạn, Codex phải cập nhật tài liệu và báo cáo những phần chưa hoàn thành.

---

# 7. THỨ TỰ ƯU TIÊN TRIỂN KHAI

Không được đảo lộn thứ tự ưu tiên.

| Ưu tiên | Hạng mục | Mức độ |
|---|---|---|
| 1 | Phân tích dataset | Bắt buộc |
| 2 | Đọc DICOM và tạo volume | Bắt buộc |
| 3 | Xác minh Ground Truth | Bắt buộc |
| 4 | Baseline segmentation | Bắt buộc |
| 5 | Tính EAT Volume | Bắt buộc |
| 6 | Giao diện MVP | Bắt buộc |
| 7 | Thực nghiệm | Bắt buộc |
| 8 | Annotation bổ sung | Giai đoạn tiếp theo |
| 9 | Fine-tune model | Giai đoạn tiếp theo |
| 10 | Hoàn thiện sản phẩm | Giai đoạn cuối |

---

# 8. TIÊU CHÍ ĐÁNH GIÁ SẢN PHẨM

## MVP v0.1

- [ ] Đọc được DICOM.
- [ ] Tạo được CT volume.
- [ ] Kiểm tra được HU.
- [ ] Hiển thị được ảnh CT.
- [ ] Xác minh được cấu trúc Ground Truth.
- [ ] Tạo được baseline EAT mask.
- [ ] Tính được EAT Volume.
- [ ] Hiển thị được mask overlay.
- [ ] Xuất được kết quả.
- [ ] Có báo cáo thực nghiệm ban đầu.

## AI Model v0.2

- [ ] Có bộ dữ liệu annotation hợp lệ.
- [ ] Có train/validation/test split theo bệnh nhân.
- [ ] Có pipeline training.
- [ ] Có checkpoint.
- [ ] Có pipeline inference.
- [ ] Có đánh giá Dice và IoU.
- [ ] Có đánh giá sai số thể tích.
- [ ] Có so sánh với baseline.

## Product v1.0

- [ ] Hoàn thiện giao diện.
- [ ] Tích hợp model.
- [ ] Có DICOM viewer.
- [ ] Có segmentation viewer.
- [ ] Có chức năng chỉnh sửa mask.
- [ ] Có báo cáo.
- [ ] Có log và quản lý phiên bản model.
- [ ] Có hướng dẫn sử dụng.
- [ ] Có kiểm thử trên dữ liệu độc lập.

---

# 9. LỆNH VÀ QUY TRÌNH BẮT ĐẦU CHO CODEX

Khi bắt đầu dự án, Codex phải đọc file này trước.

Prompt khởi động:

```text
Bạn là AI Engineer chịu trách nhiệm triển khai dự án CardioFat AI.

Hãy đọc toàn bộ file IMPLEMENTATION_ROADMAP.md và README.md trước khi thực hiện.

Mục tiêu hiện tại là triển khai GIAI ĐOẠN 0 — KHẢO SÁT VÀ CHUẨN HÓA DỮ LIỆU.

Yêu cầu:

1. Kiểm tra cấu trúc project hiện tại.
2. Kiểm tra các thư mục dataset hiện có.
3. Không di chuyển, xóa hoặc sửa đổi dữ liệu gốc.
4. Xây dựng data_inspector.py.
5. Xây dựng ground_truth_inspector.py.
6. Quét và thống kê dữ liệu thực tế.
7. Kiểm tra cấu trúc DICOM và Ground Truth.
8. Phân tích cách ghép cặp ảnh CT và nhãn.
9. Tạo dataset_report.json, dataset_report.csv.
10. Tạo docs/dataset_analysis.md.

Đặc biệt:

- Không suy đoán ý nghĩa các màu trong Ground Truth.
- Phải thống kê màu pixel và cấu trúc file thực tế.
- Không tự tạo mask khi chưa xác minh nhãn.
- Không tự tạo số liệu hoặc kết quả.
- Không upload dữ liệu bệnh nhân lên dịch vụ bên ngoài.
- Không in thông tin định danh bệnh nhân ra log.

Sau khi hoàn thành:

1. Chạy kiểm thử.
2. Báo cáo các file đã tạo.
3. Báo cáo số lượng dữ liệu thực tế.
4. Nêu các vấn đề phát hiện được.
5. Nêu những thông tin cần xác minh thêm.
6. Đánh giá Giai đoạn 0 đã đạt tiêu chí hoàn thành hay chưa.

Chỉ triển khai Giai đoạn 0. Không tự động chuyển sang Giai đoạn 1 khi chưa có báo cáo và xác nhận.
```

Sau khi hoàn thành Giai đoạn 0, yêu cầu Codex tiếp tục Giai đoạn 1 theo đúng roadmap.

---

# 