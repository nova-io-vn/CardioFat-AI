# Chạy AI bằng GPU trên máy cục bộ

Trạng thái: EXPERIMENTAL / NOT_VALIDATED. Không thay đổi weights, nhãn hoặc split.

## Runtime repair (2026-11-17)

The missing `.venv` was recreated using Python 3.12.5. Double-click
`start_cardiofat.bat`, or run `.\start_cardiofat.bat` in PowerShell. In PyCharm,
run root `run_cardiofat.py` with `.venv\Scripts\python.exe`.

The adapter now explicitly executes network patches in float32, with CUDA
autocast disabled inside network forward. CUDA autocast returned nonfinite
probabilities on a previously successful synthetic fixture; CPU and explicit
CUDA float32 passed. Invalid outputs are still rejected. No automatic mask repair,
CPU fallback, HU conversion, resampling change or weight change occurs.
Configuration records `inference_precision: float32` and `cuda_autocast: false`.
Upstream tiling, Gaussian accumulation and inverse transforms remain in use.
Exact lower-level driver/kernel attribution is unresolved. Timing tables below
are historical measurements, not guarantees for the repaired precision setting.
See [repair verification](../../reports/training_preparation/STARTUP_REPAIR_20261117.md).

## Cấu hình máy đã kiểm tra

- NVIDIA GeForce GTX 1650 Ti, VRAM 4 GB, driver 581.57.
- PyTorch đã chuyển từ 2.15.0 CPU sang 2.14.1+cu130; torchvision từ 0.29.2 sang 0.29.1+cu130.
- CUDA nhận GPU và phép nhân ma trận trên GPU chạy thành công. Phiên bản CUDA của PyTorch là 13.0; không cần cài riêng CUDA Toolkit để chạy wheel này.
- Bộ cài tái lập: `requirements-gpu.txt`. Không cài lại toàn bộ requirements. CPU vẫn được hỗ trợ.

Nguồn kiểm tra tương thích: [ma trận chính thức PyTorch](https://github.com/pytorch/pytorch/blob/main/RELEASE.md), [kho wheel CUDA 13.0](https://download.pytorch.org/whl/cu130/torch/). Không đổi driver máy trong bước này.

## Cách sử dụng

1. Dừng backend cũ bằng Ctrl+C tại đúng cửa sổ bạn đã chạy nó; không tắt process khác. Cần khởi động mới để dùng bản PyTorch CUDA.
2. Mở PowerShell tại thư mục dự án và chạy:

   ```powershell
   .\start_cardiofat.bat
   ```

3. Mở `http://127.0.0.1:8879` trong Chrome/Edge; nhấn Ctrl+F5 để nạp lại giao diện.
4. Chọn **Choose CT folder**, chọn folder chứa các lát DICOM của ca được phép sử dụng, rồi **Import folder**. Chọn series cần xem nếu có nhiều series. Không chọn folder chứa BMP, toàn bộ kho dữ liệu hoặc thư mục model.
5. Kiểm tra số lát, spacing và trạng thái geometry. Series sai geometry hoặc UID có thể bị từ chối; không sửa bản gốc để ép import.
6. Chọn **CardioFat EAT Pilot (EXPERIMENTAL)**, Device **CUDA (GPU)**, rồi **Run AI segmentation**. Giao diện ưu tiên CUDA khi khả dụng; nếu không nhận GPU, CUDA sẽ bị khóa và CPU được chọn.
7. Chờ COMPLETED. Kết quả hiển thị số voxel, thể tích mL và thời gian xử lý. Bật/tắt **AI mask overlay**, chỉnh opacity, kiểm tra toàn bộ lát. **Export AI result** để lưu mask và provenance.

Không gửi ca mới lên Colab: inference này chạy cục bộ. Không cần train lại cho từng ca. Nếu port bận, dùng một port loopback khác và mở URL tương ứng.

## Thời gian trả kết quả

Không có thời gian cố định cho mọi CT. Thời gian phụ thuộc số lát, kích thước ảnh, spacing sau preprocessing, số patch, tải GPU/RAM/ổ đĩa và việc model đã được nạp hay chưa. Lượt đầu cần đọc, kiểm tra checksum và nạp weights; các lượt sau trong cùng backend tái sử dụng model.

Sau khi AI hoàn tất, thể tích được tính trong cùng pipeline từ mask và physical voxel volume; không cần chạy một model đo thể tích khác. Thời gian hiển thị là thời gian worker xử lý gồm đọc volume/nạp model/inference/định lượng, chưa gồm import DICOM, thời gian chờ hàng đợi hoặc ghi/render kết quả. Nó không phải toàn bộ thời gian từ lúc chọn folder.

Mốc đo tổng hợp và giới hạn được ghi ở `reports/training_preparation/GPU_ENABLEMENT_REPORT_20261108.md`. Không dùng thời gian của một fixture để cam kết thời gian cho CT thật. Không suy tốc độ theo số lát nếu spacing/kích thước thay đổi.

Đã đo trên volume tổng hợp 48 lát × 512 × 512, spacing 0,3515625 × 0,3515625 × 3 mm:

| Công đoạn | Thời gian đo được |
| --- | ---: |
| Tải và kiểm tra model | 36,6 giây |
| AI + tính thể tích, lượt đầu | 44,3 giây |
| AI + tính thể tích, dùng lại model | 39,5 giây |
| Tải model + AI lượt đầu | 81,0 giây |

Chưa đo turnaround trên CT bệnh nhân mới. Một fixture đồng nhất rất nhỏ 32 × 32 khi chạy CUDA tạo đầu ra không hữu hạn và đã bị từ chối; nguyên nhân số học chưa chốt. Không coi mọi volume đều được model hỗ trợ chỉ vì geometry hợp lệ. Kiểm tra trực quan tương tác Web/Desktop vẫn chưa hoàn tất.

## Khi gặp lỗi

- **CUDA không chọn được:** kiểm tra đã dùng `.venv` và khởi động backend mới. Lệnh kiểm tra: `.venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available())"`.
- **Thiếu VRAM/inference FAILED:** đóng ứng dụng khác đang dùng GPU, thử lại hoặc chọn CPU. Backend không âm thầm báo thành công khi GPU lỗi. Bộ đệm kết quả của nnU-Net được giữ trên RAM để giảm VRAM; mỗi patch vẫn cần đủ bộ nhớ để chạy network.
- **Mask rỗng, khác kỳ vọng:** kiểm tra domain CT và nhờ bác sĩ review; không coi COMPLETED là phân đoạn đúng. Model pilot chưa được xác nhận trên ca mới, CT có cản quang hoặc các scanner/protocol khác.
- Không đổi HU threshold hoặc mask để làm kết quả trông tốt hơn. Không dùng hai ca test độc lập để chỉnh model.

## Bác sĩ cần kiểm chứng

Đúng khoang EAT, ranh giới màng ngoài tim, vùng bỏ sót/gán nhầm, bao phủ lát cắt, artifact và sai số thể tích với reference đầy đủ. Model hiện là pilot 20 epoch; metric trên hai ca validation có nhãn một phần không chứng minh độ chính xác lâm sàng.

## Ti?n ?? CUDA v? xem 3D

Backend m?i ghi nh?n s? patch th?c s? ho?n t?t, ??ng b? CUDA tr??c khi b?o ho?n th?nh t?ng patch. Thanh % d?ng tr?ng s? c?c b??c, kh?ng ph?i ETA. Kh?i ??ng l?i backend ?? n?p thay ??i Python v? Ctrl+F5 tr?n Web. Khi ho?n t?t, m? **Xem m? 3D + CT tham chi?u**. Ph?n n?y d?ng WebGL c?a tr?nh duy?t ?? hi?n th?, kh?ng ch?y th?m model tim ho?c thay ??i checkpoint EAT.
