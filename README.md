# CardioFat AI

CardioFat AI là ứng dụng nghiên cứu chạy cục bộ để phân đoạn và định lượng mô mỡ thượng tâm mạc (EAT) trên CT tim. Người dùng có thể kiểm tra mask trên ảnh CT, chỉnh sửa bản sao và xuất báo cáo thể tích. Hiệu năng lâm sàng và độ chính xác thể tích trên bộ tham chiếu đầy đủ vẫn cần được kiểm chứng.

## Chạy trên Windows

```powershell
.\start_cardiofat.bat
```

Launcher sử dụng Python 3.12 trong `.venv` và mở giao diện tại `http://127.0.0.1:8879`. Nếu dùng PyCharm, chọn `.venv\Scripts\python.exe` và chạy `run_cardiofat.py` từ thư mục gốc. Xem [cài đặt và xử lý lỗi](docs/training/LOCAL_APPLICATION_TEST_GUIDE.md) và [cấu hình GPU](docs/training/GPU_USAGE_GUIDE.md).

## Luồng xử lý

1. Nhập thư mục DICOM, chọn series và kiểm tra geometry. Ứng dụng sắp xếp lát theo vị trí vật lý và chuyển giá trị pixel sang HU một lần.
2. Chạy model 2D nnU-Net đã được đăng ký cục bộ. Mask được ánh xạ trở lại cùng lưới voxel CT.
3. So sánh ảnh gốc với overlay, kiểm tra HU và chỉnh sửa bản sao mask bằng công cụ ROI. Bản dự đoán gốc được giữ để đối chiếu.
4. Tính thể tích trên lưới hợp lệ bằng `số voxel trong mask × spacing X × spacing Y × spacing Z / 1000` (mL). Kiểm tra báo cáo trước khi lưu hoặc xuất.

Xem [cách sử dụng các nút](docs/training/WEB_BUTTONS_QUICK_GUIDE.md), [quy trình rà soát](docs/evaluation/HUMAN_REVIEW_WORKFLOW.md) và [model card](docs/research/MODEL_CARD.md).

## Cấu trúc repository

| Thư mục | Nội dung |
|---|---|
| `cardiofat/` | DICOM, geometry, ROI, inference, segmentation và dữ liệu huấn luyện |
| `backend/` | API FastAPI, quản lý ca, báo cáo và xuất kết quả |
| `clients/` | Giao diện Web và Desktop |
| `tests/` | Kiểm thử phần mềm với dữ liệu tổng hợp |
| `scripts/`, `experiments/`, `notebooks/` | Công cụ chuẩn bị dữ liệu và cấu hình nghiên cứu |
| `docs/` | [Tài liệu dự án](docs/README.md) |
| `reports/` | Hồ sơ kiểm chứng kỹ thuật và nguồn gốc thực nghiệm |

## Dữ liệu và model cục bộ

Model và dữ liệu được cấp riêng cho mỗi máy. Dùng `CARDIOFAT_MODEL_CONFIG` để chọn cấu hình inference và `CARDIOFAT_STORAGE_DIR` nếu cần đổi nơi lưu ca của ứng dụng. Xem [phân chia Git và Drive, cấu trúc gói và cách khôi phục](docs/data/STORAGE_AND_BACKUP.md).

Giữ DICOM, mask, dữ liệu đã xử lý, checkpoint, khóa API và hồ sơ có ảnh CT trong vùng lưu trữ được cấp quyền. Kiểm tra điều kiện sử dụng dữ liệu trước khi chia sẻ hoặc đồng bộ cloud.

## Kiểm thử

```powershell
.venv\Scripts\python.exe -m pytest -q
```
