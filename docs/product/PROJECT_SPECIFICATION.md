# CARDIOFAT AI — PROJECT SPECIFICATION

- **Phiên bản:** 0.1
- **Trạng thái:** Draft — Chờ xác nhận yêu cầu và chuyên gia y tế
- **Tên dự án:** CardioFat AI
- **Lĩnh vực:** Medical AI / Medical Imaging
- **Phạm vi ban đầu:** Phân đoạn và định lượng mô mỡ ngoài tim (Epicardial Adipose Tissue — EAT) trên ảnh CT.

---

## 1. Tổng quan dự án

CardioFat AI là một ứng dụng AI độc lập hỗ trợ phân tích ảnh CT tim nhằm nhận diện, phân đoạn và định lượng mô mỡ ngoài tim (EAT).

Hệ thống tiếp nhận dữ liệu CT dưới định dạng DICOM, xử lý ảnh, tạo vùng phân đoạn EAT, tính toán thể tích và hiển thị kết quả trực quan để người có chuyên môn kiểm tra.

Sản phẩm hướng tới việc hỗ trợ quá trình phân tích định lượng hình ảnh y khoa thông qua tự động hóa các thao tác xử lý ảnh, đồng thời duy trì quyền kiểm soát và xác nhận cuối cùng của bác sĩ.

**Định hướng sản phẩm:**

- Tự động hóa quá trình phân đoạn EAT.
- Định lượng thể tích EAT dựa trên dữ liệu ảnh CT và thông tin không gian thực.
- Cung cấp kết quả trực quan thông qua CT viewer và segmentation overlay.
- Cho phép bác sĩ kiểm tra, chỉnh sửa và xác nhận kết quả.
- Đánh giá hiệu năng AI bằng benchmark có Ground Truth đáng tin cậy.
- So sánh hiệu quả AI-assisted với quy trình đo thủ công của bác sĩ.

## 2. Vấn đề cần giải quyết

### 2.1. Bối cảnh

EAT là mô mỡ nằm bên trong túi màng ngoài tim, có ý nghĩa trong nghiên cứu về sức khỏe tim mạch.

Việc định lượng EAT trên CT đòi hỏi xác định vùng giải phẫu phù hợp, phân biệt EAT với các vùng mỡ lân cận và tính toán thể tích dựa trên dữ liệu ảnh.

Độ chính xác của kết quả phụ thuộc vào:
- Chất lượng ảnh CT.
- Khả năng xác định ranh giới màng ngoài tim.
- Định nghĩa vùng EAT được sử dụng.
- Phương pháp phân đoạn.
- Thông tin voxel spacing và geometry.
- Sự nhất quán trong quy trình đánh giá.

### 2.2. Vấn đề sản phẩm hướng tới

CardioFat AI tập trung giải quyết ba nhóm vấn đề:

**Vấn đề 1 — Phân đoạn EAT**

Cần xác định chính xác vùng EAT trên ảnh CT, tránh nhầm lẫn với các vùng mỡ ngoài màng ngoài tim hoặc mỡ trung thất.

**Vấn đề 2 — Định lượng thể tích**

Cần chuyển kết quả phân đoạn thành thể tích vật lý (mL), sử dụng đúng kích thước voxel và thông tin hình học của DICOM.

**Vấn đề 3 — Tính nhất quán và hiệu quả**

Cần đánh giá liệu AI có thể tạo ra kết quả ổn định, giảm thời gian thao tác và giảm mức độ chỉnh sửa cần thiết so với phương pháp thủ công hay không.

Lưu ý: Mức độ tồn tại và quy mô của các vấn đề trên tại cơ sở sử dụng cần được xác minh bằng phỏng vấn chuyên gia và dữ liệu thực tế. Không mặc định AI tốt hơn bác sĩ.

## 3. Mục tiêu sản phẩm

### 3.1. Mục tiêu kỹ thuật

1. Đọc và xử lý được dữ liệu CT DICOM thuộc phạm vi hỗ trợ.
2. Tái tạo volume 3D với đúng physical geometry.
3. Chuyển đổi giá trị pixel sang HU chính xác.
4. Phân đoạn vùng EAT bằng thuật toán baseline và/hoặc mô hình AI.
5. Tính thể tích EAT tự động.
6. Hiển thị segmentation mask trực quan trên ảnh CT.
7. Lưu lại kết quả, cấu hình và phiên bản thuật toán.
8. Hỗ trợ đánh giá định lượng thông qua benchmark.

### 3.2. Mục tiêu sản phẩm

- Giảm thao tác phân đoạn và đo thể tích thủ công.
- Tăng khả năng tái lập kết quả.
- Cung cấp công cụ kiểm tra và chỉnh sửa kết quả.
- Tạo nền tảng để phát triển mô hình AI chuyên biệt cho EAT.
- Có khả năng mở rộng sang nhiều dataset và protocol CT sau khi được xác minh.

### 3.3. Mục tiêu đánh giá

Hệ thống cần trả lời được các câu hỏi:

- AI phân đoạn chính xác đến mức nào?
- Kết quả có tương đồng với Ground Truth không?
- Sai số thể tích so với reference là bao nhiêu?
- Hệ thống cần bao nhiêu giây hoặc phút để xử lý một ca?
- Bác sĩ cần bao nhiêu thời gian để kiểm tra và chỉnh sửa?
- AI-assisted có tiết kiệm thời gian hơn manual-only không?
- Những trường hợp nào AI thường thất bại?

Các câu hỏi này sẽ được đánh giá trong `BENCHMARK_PROTOCOL.md` và `CLINICAL_VALIDATION_PROTOCOL.md`.

## 4. Đối tượng sử dụng

| Đối tượng | Vai trò |
|---|---|
| Bác sĩ chẩn đoán hình ảnh | Kiểm tra, đánh giá, chỉnh sửa và xác nhận kết quả |
| Chuyên gia nghiên cứu hình ảnh y khoa | Đánh giá segmentation và phương pháp định lượng |
| Nhóm nghiên cứu AI | Phát triển, huấn luyện và đánh giá mô hình |
| Quản trị viên hệ thống | Quản lý người dùng, quyền truy cập và cấu hình |

## 5. Phạm vi sản phẩm

### 5.1. MVP — Phiên bản đầu tiên

MVP tập trung vào CT và định lượng EAT.

Các chức năng bắt buộc:

1. Import DICOM.
2. Kiểm tra thông tin Study và Series.
3. Đọc metadata và kiểm tra geometry.
4. Tái tạo ảnh CT 3D.
5. Chuyển đổi HU.
6. Hiển thị CT viewer.
7. Chạy thuật toán phân đoạn EAT baseline.
8. Hiển thị segmentation mask và overlay.
9. Tính thể tích EAT.
10. Hiển thị kết quả định lượng.
11. Cho phép bác sĩ review kết quả.
12. Lưu lại kết quả AI và kết quả sau chỉnh sửa riêng biệt.
13. Ghi nhận thời gian xử lý và các thông số đánh giá.

### 5.2. Những chức năng chưa thuộc MVP

- Tự động chẩn đoán bệnh tim mạch.
- Dự đoán nguy cơ nhồi máu cơ tim hoặc bệnh động mạch vành.
- Đề xuất phương pháp điều trị.
- Tự động thay thế bác sĩ.
- Tích hợp trực tiếp với hệ thống nội bộ bệnh viện.
- Hỗ trợ mọi loại CT và mọi protocol mà chưa được kiểm chứng.
- Khẳng định hiệu quả lâm sàng khi chưa có nghiên cứu xác nhận.

## 6. Định nghĩa đầu vào

### 6.1. Dữ liệu chính

Đầu vào chính của hệ thống là dữ liệu CT dưới định dạng DICOM.

Các thông tin cần khai thác:

- Pixel Data.
- Pixel Spacing.
- Image Position Patient.
- Image Orientation Patient.
- Slice Thickness.
- Rescale Slope.
- Rescale Intercept.
- Study Instance UID.
- Series Instance UID.
- Các metadata cần thiết khác.

### 6.2. Ground Truth

Ground Truth có thể được lấy từ:
- Dataset công khai.
- Mask do chuyên gia phân đoạn.
- Dữ liệu nghiên cứu đã được xác minh.

Không sử dụng bất kỳ mask nào làm Ground Truth chính thức nếu chưa xác định được ý nghĩa nhãn, mapping với DICOM và physical geometry.

### 6.3. Điều kiện đầu vào

Hệ thống phải kiểm tra:
- DICOM có hợp lệ không.
- Các lát cắt có thuộc cùng một series không.
- Có thiếu hoặc trùng lát cắt không.
- Có xác định được spacing và orientation không.
- Có thể chuyển đổi HU chính xác không.
- Dữ liệu có thuộc phạm vi CT được hỗ trợ không.

Nếu dữ liệu không đạt điều kiện, hệ thống phải thông báo và dừng bước xử lý liên quan.

## 7. Định nghĩa đầu ra

Mỗi lần xử lý cần tạo ra:

| Đầu ra | Mô tả |
|---|---|
| Segmentation Mask | Vùng được AI xác định là EAT |
| CT Overlay | Hình ảnh CT có hiển thị mask |
| EAT Volume | Thể tích EAT tính bằng mL |
| Voxel Count | Số lượng voxel thuộc vùng EAT |
| Processing Time | Thời gian xử lý |
| Model Version | Phiên bản model/algorithm |
| Processing Config | Cấu hình HU, ROI và hậu xử lý |
| Review Status | Trạng thái kiểm tra của người dùng |
| Report | Báo cáo kết quả |

Trạng thái kết quả:

- `AI_GENERATED`: AI đã tạo kết quả.
- `REVIEW_REQUIRED`: Chờ người có chuyên môn kiểm tra.
- `APPROVED`: Đã được người có quyền xác nhận.
- `REJECTED`: Kết quả bị từ chối.
- `FAILED`: Xử lý thất bại.

## 8. Yêu cầu chức năng

| ID | Yêu cầu | Mức ưu tiên |
|---|---|---|
| FR-01 | Import dữ liệu DICOM | Must |
| FR-02 | Kiểm tra Study/Series | Must |
| FR-03 | Kiểm tra geometry | Must |
| FR-04 | Chuyển đổi HU | Must |
| FR-05 | Hiển thị CT viewer | Must |
| FR-06 | Phân đoạn EAT | Must |
| FR-07 | Hiển thị segmentation overlay | Must |
| FR-08 | Tính thể tích EAT | Must |
| FR-09 | Hiển thị kết quả định lượng | Must |
| FR-10 | Review và chỉnh sửa mask | Should |
| FR-11 | Lưu kết quả và phiên bản | Must |
| FR-12 | Ghi nhận thời gian xử lý | Must |
| FR-13 | Xuất báo cáo | Should |
| FR-14 | Chạy benchmark | Should |

## 9. Yêu cầu phi chức năng

### 9.1. Accuracy

Đánh giá độ chính xác bằng:
- Dice Similarity Coefficient.
- IoU.
- Precision.
- Recall.
- HD95.
- Volume MAE.
- Volume Bias.

Chưa đặt ngưỡng accuracy chính thức. Ngưỡng cần được xác định dựa trên baseline, chất lượng Ground Truth và ý kiến chuyên gia.

### 9.2. Performance

Cần đo:
- Thời gian đọc DICOM.
- Thời gian preprocessing.
- Thời gian inference.
- Thời gian hậu xử lý.
- Thời gian tính thể tích.
- Tổng thời gian từ import đến kết quả.
- Thời gian bác sĩ review và chỉnh sửa.

Không đặt thời gian cam kết trước khi có kết quả benchmark trên phần cứng cụ thể.

### 9.3. Reliability

- Không tạo kết quả giả khi xử lý thất bại.
- Không tính thể tích khi geometry không hợp lệ.
- Có khả năng phát hiện dữ liệu đầu vào không phù hợp.
- Lưu lại lịch sử xử lý.

### 9.4. Security

- Không đưa dữ liệu bệnh nhân định danh lên GitHub.
- Giả danh hóa dữ liệu nghiên cứu.
- Phân quyền truy cập.
- Không sử dụng dịch vụ AI bên ngoài với dữ liệu thật khi chưa được phép.
- Không ghi thông tin định danh vào log.

## 10. Định hướng kiến trúc

Hệ thống được chia thành các module:

1. DICOM Ingestion.
2. DICOM Validation.
3. Image Preprocessing.
4. Segmentation Engine.
5. Quantification Engine.
6. Visualization.
7. Human Review.
8. Benchmark Engine.
9. Report Generator.
10. Data Management.

Chi tiết sẽ được trình bày trong:

- `SYSTEM_ARCHITECTURE.md`
- `DATA_FLOW.md`

## 11. Tiêu chí nghiệm thu MVP

MVP đạt nghiệm thu kỹ thuật khi:

- Đọc được dữ liệu CT thuộc phạm vi hỗ trợ.
- Bảo toàn được HU và physical geometry.
- Tạo được segmentation mask.
- Hiển thị được mask đúng vị trí trên CT.
- Tính được thể tích EAT với công thức và đơn vị chính xác.
- Có thể phân biệt kết quả AI và kết quả đã được review.
- Có log thời gian và phiên bản thuật toán.
- Có khả năng phát hiện và thông báo lỗi.
- Có báo cáo benchmark trên các ca có Ground Truth đã xác minh.

Việc đạt nghiệm thu kỹ thuật không đồng nghĩa với việc sản phẩm đã được chứng minh hiệu quả lâm sàng.

## 12. Các vấn đề cần xác nhận

| Nội dung | Trạng thái |
|---|---|
| Loại CT sử dụng: non-contrast CT hay CCTA | Pending |
| Định nghĩa giải phẫu EAT | Chờ chuyên gia xác nhận |
| HU range | Chờ xác minh protocol |
| Phạm vi ROI | Chờ xác nhận |
| Mapping Ground Truth | Chờ kiểm tra dataset |
| Model chính thức | Chưa lựa chọn |
| Phần cứng triển khai | Pending |
| Thời gian xử lý mục tiêu | Chờ benchmark |
| Ngưỡng Dice/MAE chấp nhận | Chờ baseline và chuyên gia |
| Quy trình bác sĩ review | Pending |

## 13. Nguyên tắc phát triển

1. Ưu tiên độ chính xác dữ liệu trước độ phức tạp của AI.
2. Không huấn luyện model trên Ground Truth chưa xác minh.
3. Không sử dụng test set để điều chỉnh model.
4. Chia dataset theo bệnh nhân để tránh data leakage.
5. Không tự tạo số liệu benchmark.
6. Không khẳng định AI tốt hơn bác sĩ nếu chưa có nghiên cứu so sánh phù hợp.
7. Mọi kết quả phải truy xuất được model version, dataset version và cấu hình xử lý.
8. Bác sĩ hoặc người có chuyên môn được giữ quyền review và xác nhận cuối cùng.

---

**Kết luận:** CardioFat AI được định hướng là ứng dụng AI hỗ trợ phân đoạn và định lượng EAT trên CT, tập trung vào độ chính xác, khả năng kiểm chứng, hiệu quả xử lý và khả năng hỗ trợ chuyên gia. Mọi tuyên bố về hiệu năng và giá trị lâm sàng phải dựa trên thực nghiệm có protocol rõ ràng.