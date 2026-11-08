# Hướng dẫn giao diện CardioFat AI

Cập nhật 2026-11-08. Web prototype, EXPERIMENTAL / NOT_VALIDATED.

## Luồng chính: chỉ cần bốn bước

1. **Nạp CT:** chọn **Chọn folder CT** hoặc kéo folder vào vùng import. Bấm **Nạp & kiểm tra DICOM**. Kéo folder mới chỉ chọn file, chưa chạy AI.
2. **Mở series:** một series hợp lệ tự mở; nếu có nhiều series, chọn nút CT trong **Ca & series**. Ảnh CT phải xuất hiện. Thanh trên cùng báo bước cần làm tiếp.
3. **Chạy AI:** trong bảng **Phân đoạn AI**, chọn model pilot và **CUDA (GPU)** nếu khả dụng; bấm **Chạy AI segmentation**. Không cần vẽ ROI hoặc nhập ngưỡng HU. Khi đang xử lý, không cần bấm lại; vẫn xem các lát CT được.
4. **Kiểm tra & xuất:** chọn **Lần chạy**, xem overlay từng lát, thể tích và thời gian xử lý. Bấm **Xuất kết quả AI**. Nếu vừa mở lại trang hoặc mất kết nối, dùng **Cập nhật kết quả** để lấy trạng thái từ backend.

Nhấn **Ctrl+F5** khi chưa thấy giao diện mới. Luồng này dùng backend tại URL bạn đã khởi động, ví dụ `http://127.0.0.1:8879`; không mở trực tiếp file HTML.

## Xem CT và kết quả

| Điều khiển | Chức năng |
| --- | --- |
| Lát cắt / wheel / Arrow Up–Down | Chuyển lát; Home/End đến đầu/cuối khi viewport có focus. |
| Công cụ: Pan / HU probe | Di chuyển ảnh hoặc bấm một điểm để đọc HU và tọa độ CT. |
| Level / Width / Áp dụng W/L | Thay sáng/tương phản hiển thị; không thay HU nguồn. Reset W/L khôi phục hiển thị ban đầu. |
| Zoom / + / − / Reset khung nhìn | Phóng to/thu nhỏ hoặc trả zoom/pan ban đầu. Ctrl+wheel zoom; chuột giữa pan; chuột phải kéo chỉnh W/L. |
| Model / Thiết bị | Chọn model và CPU/GPU. Không đổi được trong lúc lệnh AI đang được theo dõi. |
| Lần chạy / Cập nhật kết quả | Xem kết quả đã lưu của series; cập nhật không chỉnh sửa mask. |
| Hiện mask AI / Độ phủ | Bật/tắt overlay, chỉnh độ trong suốt; không thay mask hoặc thể tích. |
| Thể tích mask dự đoán | Số mL do backend đo từ mask và geometry. Không phải số đo lâm sàng được xác nhận. |
| Xuất kết quả AI | Chỉ bật khi kết quả đang chọn đã COMPLETED. Gồm mask và metadata/provenance. |

## Mục nâng cao — không bắt buộc để chạy AI

Mở **ROI thủ công, baseline & review** phía dưới CT.

- **Tạo ROI mới**, chọn ROI/Baseline và **Đối tượng chỉnh**. Công cụ vẽ ở thanh CT: Vẽ mask, Xóa mask, Polygon thêm/xóa. Bấm các đỉnh và double-click để kết thúc polygon.
- **Cỡ bút** là số voxel. **Undo/Redo** hoàn tác/làm lại. **Xóa mask lát này** xóa toàn bộ mask trên lát đang xem, có thể Undo trước khi lưu. Đây không phải hủy thay đổi.
- **Lưu revision** tạo phiên bản mới, không ghi đè phiên bản trước. Khi có thay đổi chưa lưu, ứng dụng yêu cầu lưu/hoàn tác trước khi chuyển bước.
- **Threshold baseline** cần ROI không rỗng và Lower/Upper HU được cung cấp rõ ràng. Đây là phương pháp khác với AI; không tự chọn ngưỡng EAT.
- **Review ROI / baseline** ghi trạng thái của đối tượng thủ công đang chọn. Accept không xác nhận protocol, không biến mask thành Ground Truth và không review kết quả AI riêng đang hiển thị.
- **Xuất ROI / baseline + manifest** khác với **Xuất kết quả AI**.

Nếu nút bị khóa, xem thông báo hướng dẫn trên thanh bốn bước. Chưa mở CT, chưa chọn model, đang import/AI, đang lưu hoặc có mask chưa lưu là những lý do khóa nút tương ứng. Không bỏ qua lỗi geometry để ép chạy.

Model pilot chưa được xác thực trên ca mới. Bác sĩ cần kiểm tra đúng khoang EAT, vùng bỏ sót/gán nhầm và bao phủ lát cắt. Xem GPU_USAGE_GUIDE.md để biết thời gian đã đo và các giới hạn runtime. Kiểm tra trực tiếp hiện mới bao gồm màn hình khởi đầu; import/chạy AI đầy đủ trên bố cục mới còn chờ visual QA.
