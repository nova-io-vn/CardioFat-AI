# Hướng dẫn cài đặt và sử dụng CardioFat AI trên Windows

## 1. Tải mã nguồn và mở ứng dụng

Cài **Python 3.12 bản 64-bit** và **Git** trên Windows. Khi cài, bật tùy chọn đưa Git vào PATH. Dùng PowerShell để tải mã nguồn từ nhánh `main`:

```powershell
git clone --branch main https://github.com/nova-io-vn/CardioFat-AI.git
```

Mở thư mục vừa clone trong File Explorer, rồi **nhấp đúp `start_cardiofat.bat`**. Lần đầu, tệp này tạo môi trường `.venv` và cài thư viện từ `requirements.txt`. Giữ kết nối Internet trong lúc cài. Những lần mở tiếp theo sử dụng lại môi trường đã có.

Khi backend sẵn sàng, trình duyệt sẽ mở **http://127.0.0.1:8879/**. Giữ cửa sổ lệnh mở trong lúc dùng. Nhấn **Ctrl+C** ở cửa sổ này để dừng. Bạn có thể mở ứng dụng trước khi tải ảnh hoặc model.

## 2. Tải Dicom-Originals và đặt vào dự án

1. Xin liên kết Google Drive và quyền truy cập từ chủ dự án. Đăng nhập bằng tài khoản được cấp quyền rồi mở liên kết đã nhận.
2. Tải **`Dicom-Originals`**. Nếu nằm trong `Data` hoặc `Data/Original`, hãy mở đến thư mục đó rồi tải riêng `Dicom-Originals`. Nếu Drive cung cấp tệp ZIP, giải nén trước. Bạn cũng có thể chỉ tải thư mục của một ca được phép sử dụng.
3. Trong thư mục chứa `start_cardiofat.bat`, tạo `private-assets`. Chép `Dicom-Originals` vào đó. Giữ tên và cấu trúc các thư mục ca. Nếu chỉ tải một ca, có thể đặt thư mục ca bên dưới `private-assets/Dicom-Originals/`.

```text
CardioFat-AI/
├── start_cardiofat.bat
├── requirements.txt
└── private-assets/
    └── Dicom-Originals/
        └── Dicom _ Treino/           # nếu thư mục tải về có cấp này
            └── <thư mục một ca>/
                ├── <lát DICOM>
                └── …
```

Trong ứng dụng, nhấn **Import DICOM** và chọn thư mục chứa các lát của **một ca**, ví dụ cấp `<thư mục một ca>` ở trên. Nếu có nhiều series, chọn series cần xem sau khi nhập. Đường dẫn trên là nơi lưu tệp tiện dùng. Trình duyệt chỉ gửi vào backend cục bộ những tệp bạn chọn.

## 3. Thêm model nếu cần chạy AI

`Dicom-Originals` cung cấp ảnh CT để xem và vẽ hoặc chỉnh ROI thủ công. Để dùng **Run AI Segmentation**, tải gói **Dataset503 Inference** từ `Models/Dataset503/Inference` trên Drive nếu được cấp quyền. Nếu chỉ có `Dicom-Originals`, xin gói model từ chủ dự án. Đặt toàn bộ thư mục `Inference` đúng vị trí:

```text
CardioFat-AI/
└── private-assets/
    ├── Dicom-Originals/
    └── Models/
        └── Dataset503/
            └── Inference/
                ├── MODEL_ARTIFACT_MANIFEST.json
                ├── model_config.example.json
                └── model/
                    ├── dataset.json
                    ├── plans.json
                    └── fold_0/
                        └── checkpoint_final.pth
```

Dừng ứng dụng nếu đang mở, sau đó nhấp đúp lại `start_cardiofat.bat`. Launcher sẽ tự tạo cấu hình cho đường dẫn cục bộ. Trong giao diện, kiểm tra có **CardioFat EAT Dataset503 Fine-tune (EXPERIMENTAL)**. Cấu hình đã chỉ định qua `CARDIOFAT_MODEL_CONFIG` được ưu tiên nếu bạn có thiết lập riêng. Chọn `CPU` hoặc `CUDA` khi khả dụng. Muốn cấu hình NVIDIA, xem [hướng dẫn GPU](GPU_USAGE_GUIDE.md).

## 4. Xem ảnh, chỉnh sửa và lưu

1. Mở series đã nhập, di chuyển qua các lát và chỉnh cửa sổ ảnh khi cần.
2. Nếu đã có model, chọn model và thiết bị rồi bấm **Run AI Segmentation**.
3. So sánh CT gốc với lớp phủ. Có thể xem 3D để định hướng, vẽ bổ sung hoặc xóa vùng đánh dấu thừa trên bản chỉnh.
4. Tính lại thể tích, xem trước báo cáo, rồi lưu revision hoặc xuất kết quả.

| Tình huống | Cách xử lý |
|---|---|
| Báo thiếu Python hoặc Git | Cài Python 3.12 64-bit hoặc đưa Git vào PATH, rồi nhấp đúp lại launcher. |
| Cài thư viện bị gián đoạn | Kiểm tra kết nối mạng và chạy lại launcher. Các thư viện đã cài có thể được dùng lại. |
| Cổng 8879 đang bận | Dừng đúng phiên CardioFat cũ nếu cần đổi model. Nếu cổng do ứng dụng khác sử dụng, chạy `.\start_cardiofat.bat --port 8880` trong PowerShell rồi mở `http://127.0.0.1:8880/`. |
| Nút chạy AI chưa bật | Kiểm tra đã chọn series hợp lệ, model và thiết bị. Nếu thiếu model, đối chiếu cây thư mục ở mục 3. |
| Series bị từ chối | Đọc lý do trong giao diện, chọn đúng thư mục một ca hoặc series khác có hình học hợp lệ. |

`private-assets/` đã được Git bỏ qua. Chỉ sử dụng DICOM theo quyền được cấp. Kết quả của model là kết quả nghiên cứu, cần chuyên gia rà soát trước khi diễn giải.
