# Hướng dẫn giao diện CardioFat AI

Cập nhật 2026-11-17. Web prototype, EXPERIMENTAL / NOT_VALIDATED.

## Đo HU bằng cách rê chuột (2026-11-18)

### Soạn báo cáo đo lường · không cần API key

1. Sau khi AI hoàn tất, chọn đúng lần chạy và bấm **Soạn báo cáo đo lường từ AI**.
   Hệ thống mở bản sao; không sửa mask AI gốc và chưa lưu DB.
2. Xem thể tích, so sánh nguồn/AI gốc nếu truy xuất được, thống kê HU, geometry
   và giới hạn. Không xem đây là kết luận bệnh tim hoặc độ chính xác của ca.
3. Đóng preview để chỉnh mask nếu cần. Trong **Checklist & ghi chú báo cáo**,
   ghi nhận giải phẫu, phạm vi CT, artifact và ghi chú. Không nhập định danh.
   Checklist là tự khai, không xác thực tài khoản bác sĩ hay xác nhận lâm sàng.
4. Bấm **Xem báo cáo trước khi lưu** để tạo lại số liệu và bản mô tả. Mọi thay đổi
   mask/checklist/ghi chú đều cần preview mới; không sửa tay số đo của backend.
5. Đọc báo cáo, đánh dấu đồng ý và **Xác nhận lưu mask & báo cáo vào DB**.
   Một revision mới được lưu ở trạng thái DRAFT/UNVERIFIED/NOT_VALIDATED.
6. Chọn **Báo cáo đã lưu · theo revision** rồi **Xem báo cáo đã lưu** để mở bản
   chỉ đọc. Lưu không làm dữ liệu trở thành Ground Truth hoặc expert-reviewed.

Đây là soạn thảo theo mẫu cục bộ, không phải model ngôn ngữ. Không gọi OpenAI,
không gửi DICOM/số liệu ra ngoài, không tự đánh giá nguy cơ hay đề xuất điều trị.
Ghi chú là văn bản cục bộ chưa xác minh; không có cơ chế tự xóa PHI trong nội dung.

Mặc định hiển thị CT: **Level 50 HU / Width 350 HU** theo lựa chọn của người dùng.
Nút **Reset W/L** khôi phục hai giá trị này. Đây là cửa sổ hiển thị, không phải
ngưỡng chọn mỡ; không làm thay đổi HU gốc, kết quả AI hoặc thể tích mask.

**Phóng riêng ảnh:** bấm **⛶ Phóng to ảnh** ở góc trên bên phải ngay trong khung
CT có mask. Một ảnh CT lớn chiếm vùng làm việc; sidebar, bảng kết quả, khung CT
đối chiếu và 3D tạm ẩn. Thanh công cụ gọn phía trên giữ vẽ/tẩy/polygon/đo HU,
cỡ bút, Undo/Redo và tính báo cáo. Slider lát cắt và thông tin HU nằm dưới ảnh.
Cuộn chuột chuyển lát; Ctrl + cuộn để zoom; chuột giữa để pan; chuột phải kéo để
chỉnh W/L. Nhấn **Esc** hoặc **⛶ Thu nhỏ** để về bố cục trước, giữ nguyên lát,
zoom và bản chỉnh mask. Preview báo cáo vẫn mở được trước khi xác nhận lưu.
Nếu trình duyệt từ chối Fullscreen API, có thể dùng **F11** (chế độ toàn trình duyệt).

Mở bộ CT, chọn **Đo HU · rê chuột** rồi di chuột trên ảnh 2D.
Thanh dưới ảnh hiển thị HU gốc, tọa độ voxel XYZ và tọa độ vật lý LPS (mm).
Cả hai khung so sánh đọc cùng CT nguồn, kể cả vị trí có overlay. Zoom, pan và
tỷ lệ pixel được tính khi quy đổi vị trí chuột; không lấy HU từ màu ảnh hiển thị.
Giá trị cập nhật sau khi chuột dừng 60 ms để hạn chế truy vấn. Chọn công cụ khác
để ngừng đo. Đây là phép đọc một voxel, không phải HU trung bình ROI hay kết luận
loại mô. Công cụ không thay đổi CT, mask hoặc thể tích và không đo trên bề mặt 3D.

## Luồng chính: chỉ cần bốn bước

1. **Nạp CT:** chọn **Chọn folder CT** hoặc kéo folder vào vùng import. Bấm **Nạp & kiểm tra DICOM**. Kéo folder mới chỉ chọn file, chưa chạy AI.
2. **Mở bộ ảnh:** một series hợp lệ tự mở; nếu có nhiều series, chọn **Bộ ảnh N · số lát CT** trong **Ca CT đã nạp**. Một ca có thể có nhiều bộ ảnh. Mã ca rút gọn chỉ là mã nội bộ; thời gian bên dưới là lúc nạp, không phải lúc chụp hay mã bệnh nhân.
3. **Chạy AI:** trong bảng **Phân đoạn AI**, chọn model pilot và **CUDA (GPU)** nếu khả dụng; bấm **Chạy AI segmentation**. Không cần vẽ ROI hoặc nhập ngưỡng HU. Khi đang xử lý, không cần bấm lại; vẫn xem các lát CT được.
4. **Kiểm tra & xuất:** chọn **Lần chạy**, xem overlay từng lát, thể tích và thời gian xử lý. Bấm **Xuất kết quả AI**. Nếu vừa mở lại trang hoặc mất kết nối, dùng **Cập nhật kết quả** để lấy trạng thái từ backend.

Nhấn **Ctrl+F5** khi chưa thấy giao diện mới. Luồng này dùng backend tại URL bạn đã khởi động, ví dụ `http://127.0.0.1:8879`; không mở trực tiếp file HTML.

## Xem CT và kết quả

### Nếu nạp CT bị từ chối vì kích thước

Thông báo **Bộ ảnh vượt giới hạn voxel của ứng dụng** là giới hạn tài nguyên,
không tự động có nghĩa DICOM hỏng. Giao diện hiển thị số lát, số voxel của bộ ảnh
và giới hạn hiện tại. Mặc định mới là 67.108.864 voxel; thay cấu hình
`CARDIOFAT_MAX_VOLUME_VOXELS` cần khởi động lại backend. Giới hạn dung lượng
upload, số file và mọi kiểm tra geometry vẫn được áp dụng. Không resize hoặc
cắt bớt DICOM gốc để ép nạp.

| Điều khiển | Chức năng |
| --- | --- |
| Lát cắt / wheel / Arrow Up–Down | Chuyển lát; Home/End đến đầu/cuối khi viewport có focus. |
| Công cụ: Pan / HU probe | Di chuyển ảnh hoặc bấm một điểm để đọc HU và tọa độ CT. |
| Level / Width / Áp dụng W/L | Thay sáng/tương phản hiển thị; không thay HU nguồn. Reset W/L khôi phục hiển thị ban đầu. |
| Zoom / + / − / Vừa khung | Phóng to/thu nhỏ hoặc trả zoom/pan ban đầu. 100% là vừa khung. Ctrl+wheel zoom; chuột giữa pan; chuột phải kéo chỉnh W/L. |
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

## So sánh CT gốc và mask AI

Nhấn **Ctrl+F5** để nạp giao diện mới. Chế độ mặc định **CT gốc | CT + AI** hiển thị CT gốc bên trái và mask AI trên CT bên phải. Khung trái luôn không có overlay. Hai khung dùng cùng lát, W/L, zoom và pan; có thể thao tác trên một trong hai khung. **100%** là ảnh vừa khung. Dùng **Vừa khung** để đặt lại zoom/pan.

Bật/tắt **Hiện mask AI**, kéo **Độ phủ** để đối chiếu vùng được gán nhãn. Nếu chưa có kết quả COMPLETED hoặc ảnh mask bị lỗi tải, xem thông báo trên khung phải; không coi ảnh trống là mask âm tính. Chế độ so sánh không trộn ROI/baseline vào mask AI. Chọn công cụ vẽ sẽ chuyển sang **Một khung · ROI / baseline / AI**; lưu revision trước khi trở lại so sánh nếu có sửa chưa lưu.

## Mỡ 3D và CT tham chiếu

Chọn kết quả AI đã hoàn tất, bấm **Xem mỡ 3D + CT tham chiếu**. Kéo chuột để xoay, wheel để zoom. **Góc xiên / XY / XZ / YZ** đổi góc nhìn theo hệ LPS. **Căn theo mask** phóng vùng mask lên; **Toàn bộ CT** trả lại toàn bộ phạm vi CT. Bật/tắt mask và CT riêng, chỉnh **Độ phủ mask** và **Độ phủ CT** độc lập. Đây là mask dự đoán và các mặt cắt tham chiếu, chưa phải tim đã được phân đoạn.

Phía trên preview có lát và W/L của mặt cắt tham chiếu. Khi đổi lát hoặc W/L trong viewer 2D, bấm **Cập nhật theo lát CT đang xem** để cập nhật preview. Không chạy lại AI. Thể tích luôn lấy từ mask và geometry gốc, không đo trên bề mặt 3D.

Thanh tiến độ AI biểu thị các bước xử lý và patch đã hoàn thành; không phải thời gian còn lại. 100% chỉ xuất hiện sau khi lưu kết quả. Các thay đổi giao diện này đã được kiểm tra logic bằng dữ liệu tổng hợp; visual QA tương tác trên trình duyệt còn bị chặn bởi công cụ xác minh URL. Xem báo cáo COMPARISON_VIEWER_UX_20261117.md.
