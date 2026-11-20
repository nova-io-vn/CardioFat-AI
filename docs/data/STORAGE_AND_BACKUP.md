# Lưu trữ và sao lưu

## Nội dung Git

Git giữ code, test, cấu hình mẫu và tài liệu Markdown giải thích dự án. Dataset, checkpoint, cơ sở dữ liệu cục bộ, khóa API và hồ sơ công bố nằm trong vùng lưu trữ riêng. Các báo cáo kỹ thuật đã kiểm tra để chia sẻ được giữ làm bằng chứng thực nghiệm.

## Gói sao lưu riêng

| Thư mục | Nội dung |
|---|---|
| `Data/Original` | Bản sao nguyên trạng của thư mục dataset. Giữ cấu trúc và tên tệp để bảo toàn đối chiếu. |
| `Data/Derived/Dataset503` | 18 ca phát triển, gồm CT, mask, split và provenance theo bản đã lưu. |
| `Models/Pilot20` | Gói artifact pilot theo manifest, gồm checkpoint cuối và checkpoint tốt nhất. |
| `Models/Dataset503` | Gói inference, checkpoint đầy đủ để lưu training state và các bản ghi kiểm tra đi kèm. |
| `Reports/VAMIM` | PowerPoint, bài báo, kịch bản tiếng Anh, abstract và báo cáo kỹ thuật. |

Drive chỉ phù hợp khi dự án có quyền lưu trữ cloud cho dữ liệu tương ứng. Giữ chế độ **Restricted** và dùng tài khoản hoặc không gian lưu trữ đã được phê duyệt. DICOM gốc có thể chứa định danh. Các ảnh và dữ liệu đã xử lý cũng có thể còn nhạy cảm. Chỉ chia sẻ từng thư mục với những người được cấp quyền theo phạm vi công việc.

Hai ca test và mask tham chiếu được sao lưu riêng trong `CardioFatAI_Archive/Independent_Test_Local_Only`, ngoài gói development. Chúng vẫn được dành cho đánh giá độc lập.

## Khôi phục model

Để launcher tự đăng ký Dataset503, đặt toàn bộ thư mục gói `Inference` vào
`private-assets/Models/Dataset503/` theo [hướng dẫn cài đặt](../training/CAI_DAT_VA_SU_DUNG.md).
Nếu đặt model ở vị trí khác, dùng cấu hình thủ công dưới đây.

Sau khi giải nén hoặc tải gói model xuống ổ cứng, giữ nguyên cấu trúc tương đối giữa `MODEL_ARTIFACT_MANIFEST.json`, `plans.json`, `dataset.json` và `fold_0/checkpoint_final.pth`. Dùng cấu hình mẫu trong gói sao lưu, cập nhật `artifact_root` thành đường dẫn tuyệt đối trên máy đích và đặt `CARDIOFAT_MODEL_CONFIG` trước khi khởi động ứng dụng. Model Dataset503 được đăng ký là `dataset503-finetune20`. Khởi động lại backend sau mỗi lần đổi cấu hình.

Checkpoint đầy đủ của Dataset503 được phục hồi từ các thành phần PyTorch đã giải nén. Gói này phục vụ lưu trữ trạng thái đã khôi phục; đối chiếu SHA-256 của tệp Kaggle nguyên bản vẫn đang chờ. Giữ inference bundle, dữ liệu, plans, split và nguồn huấn luyện nếu cần tái lập hoặc tiếp tục fine-tune.
