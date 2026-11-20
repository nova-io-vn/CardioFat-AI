# Chạy model trên GPU

CardioFat AI dùng nnU-Net với checkpoint được đăng ký cục bộ. GPU chạy inference. Thể tích được tính từ mask đã đưa về lưới CT và spacing vật lý. Kết quả cần được rà soát chuyên môn.

## Cài runtime tùy chọn

Chuẩn bị `.venv` Python 3.12 theo [hướng dẫn chạy cục bộ](LOCAL_APPLICATION_TEST_GUIDE.md). Trên máy NVIDIA có driver tương thích CUDA 13.0, cài bản PyTorch CUDA rồi cài chung các phụ thuộc trong `requirements.txt`:

```powershell
.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cu130 torch==2.14.1+cu130 torchvision==0.29.1+cu130
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

Checkpoint và cấu hình model được cung cấp riêng. Xem [cách đăng ký và khôi phục](../data/STORAGE_AND_BACKUP.md).

## Chạy và kiểm tra kết quả

1. Khởi động lại backend sau khi đổi runtime hoặc cấu hình model.
2. Nhập thư mục CT được phép truy cập, chọn series và kiểm tra geometry.
3. Chọn model đã đăng ký và thiết bị `CUDA`, sau đó chạy phân đoạn.
4. Xem overlay qua từng lát. Dùng bản sao mask để chỉnh sửa, tính lại thể tích và lưu báo cáo.

Thanh tiến độ phản ánh các bước xử lý và số patch đã chạy. Thời gian phụ thuộc số lát, spacing, số patch, thiết bị và việc model đã được nạp hay chưa. Thời gian inference và định lượng được ghi riêng với công việc nhập ảnh, rà soát, chỉnh mask và lưu báo cáo.

## Xử lý lỗi

- **CUDA không khả dụng:** kiểm tra driver và PyTorch trong `.venv`, rồi khởi động lại. Có thể chọn CPU khi model hỗ trợ.
- **Thiếu bộ nhớ GPU:** giảm tải GPU từ các ứng dụng khác hoặc chọn CPU. Backend báo lỗi nếu inference thất bại.
- **Mask cần chỉnh:** rà soát ranh giới EAT, các khoang mỡ lân cận và độ phủ lát cắt. Ghi lại chỉnh sửa thành một revision mới để giữ được kết quả gốc.
