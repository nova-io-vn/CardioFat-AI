# CLINICAL VALIDATION PROTOCOL — CARDIOFAT AI

**Document path:** `docs/evaluation/CLINICAL_VALIDATION_PROTOCOL.md`  
**Project:** CardioFat AI  
**Version:** 1.0  
**Status:** Draft — Requires Clinical Expert Review

---

## 1. Purpose

Tài liệu này xác định quy trình đánh giá CardioFat AI từ góc độ chuyên môn y tế, tập trung vào khả năng phân đoạn và định lượng Epicardial Adipose Tissue (EAT) trên CT.

Mục tiêu:

1. Xác định kết quả segmentation có phù hợp với định nghĩa giải phẫu EAT đã thống nhất hay không.
2. Đánh giá mức độ phù hợp giữa thể tích EAT do hệ thống tính toán và kết quả tham chiếu.
3. Đánh giá khả năng phát hiện các lỗi segmentation.
4. Đánh giá khả năng kiểm tra và hiệu chỉnh kết quả của bác sĩ.
5. Xác định các giới hạn và tình huống hệ thống không nên đưa ra kết quả tự động.
6. Xây dựng bằng chứng cần thiết trước khi xem xét các bước đánh giá cao hơn.

**Nguyên tắc:** AI chỉ hỗ trợ phân đoạn và định lượng. Bác sĩ vẫn chịu trách nhiệm đánh giá chuyên môn và quyết định việc chấp nhận kết quả.

## 2. Scope of Clinical Validation

### 2.1. Primary validation targets

- EAT anatomical boundary.
- EAT segmentation mask.
- EAT volume.
- Segmentation failure detection.
- Visual review and correction workflow.

### 2.2. Out of scope

Protocol này không đánh giá:

- Khả năng chẩn đoán bệnh tim mạch.
- Khả năng dự đoán biến cố tim mạch.
- Khả năng phân tầng nguy cơ bệnh nhân.
- Khả năng đưa ra quyết định điều trị.
- Khả năng thay thế bác sĩ chẩn đoán hình ảnh.

Những mục tiêu trên cần các nghiên cứu riêng và bằng chứng chuyên môn phù hợp.

## 3. Intended Clinical Context

### 3.1. Intended users

Người đánh giá dự kiến:

- Bác sĩ chuyên khoa chẩn đoán hình ảnh.
- Bác sĩ có kinh nghiệm đọc CT tim.
- Chuyên gia có kiến thức về giải phẫu màng ngoài tim và mô mỡ quanh tim.

Vai trò cụ thể của người đánh giá phải được xác định trước khi thực hiện nghiên cứu.

### 3.2. Intended workflow

Quy trình dự kiến:

```text
CT Study
   |
   v
CardioFat AI Processing
   |
   v
Predicted EAT Mask
   |
   v
Volume Calculation
   |
   v
Visual Overlay
   |
   v
Physician Review
   |
   +------> Approve
   |
   +------> Correct
   |
   +------> Reject
   |
   v
Save Review Result
```

Kết quả AI không được tự động chuyển thành kết luận y khoa đã được xác nhận.

## 4. Clinical Definition and Ground Truth

### 4.1. EAT definition

Trước khi validation, nhóm cần thống nhất định nghĩa giải phẫu EAT.

Định nghĩa vận hành dự kiến:

EAT là mô mỡ nằm trong khoang màng ngoài tim, giữa cơ tim và lá thành tạng của màng ngoài tim theo định nghĩa giải phẫu được nhóm chuyên môn lựa chọn.

Cần phân biệt EAT với:

- Paracardial adipose tissue.
- Mediastinal adipose tissue.
- Mô mỡ ngoài màng ngoài tim.
- Các vùng mỡ lân cận không thuộc khoang EAT.

Định nghĩa này cần được bác sĩ chuyên môn xác nhận và chuyển thành hướng dẫn annotation cụ thể.

### 4.2. Ground Truth creation

Ground Truth có thể được tạo bằng:

- Manual annotation.
- Semi-automatic annotation có chuyên gia hiệu chỉnh.
- Existing research masks đã xác minh.

Mỗi Ground Truth phải có:

- Patient pseudonymized ID.
- Study ID.
- Series ID.
- Annotation version.
- Label definition.
- Annotation method.
- Reviewer status.
- Review timestamp.
- Quality control status.

Không coi một mask là Ground Truth hợp lệ chỉ vì nó nằm trong thư mục có tên `GroundTruth`.

### 4.3. Expert review

Cần xác định:

- Số lượng bác sĩ tham gia.
- Chuyên môn và kinh nghiệm liên quan.
- Hướng dẫn annotation.
- Quy trình xử lý bất đồng.
- Cách xác định reference result.

Nếu có nhiều bác sĩ đánh giá độc lập, cần quy định cách tổng hợp hoặc xử lý khác biệt giữa các annotation.

Không tự động xem majority vote là Ground Truth tối ưu trong mọi tình huống.

## 5. Validation Study Design

### 5.1. Study type

Giai đoạn đầu có thể thực hiện retrospective technical-clinical evaluation trên các CT đã được phép sử dụng cho nghiên cứu.

Các bước nghiên cứu tiếp theo có thể bao gồm:

- Independent reader evaluation.
- Multi-reader comparison.
- External dataset evaluation.
- Prospective evaluation, nếu được phê duyệt.

Không mặc định một nghiên cứu retrospective nhỏ đủ để chứng minh hiệu quả lâm sàng.

### 5.2. Case selection

Case cần được lựa chọn dựa trên:

- CT protocol.
- Chất lượng hình ảnh.
- Tính đầy đủ của series.
- Khả năng xác định EAT.
- Tình trạng Ground Truth.
- Sự đa dạng của các trường hợp giải phẫu.

Tiêu chí đưa vào và loại trừ phải được xác định trước khi đánh giá.

### 5.3. Sample size

Số lượng bệnh nhân chưa được xác định.

Cần căn cứ vào:

- Số lượng dữ liệu có thể sử dụng hợp pháp.
- Mục tiêu nghiên cứu.
- Độ biến thiên của volume.
- Sai số định lượng dự kiến.
- Khả năng tham gia của bác sĩ.
- Phương pháp phân tích thống kê.

Không tuyên bố đủ cỡ mẫu chỉ dựa trên số lượng slice.

## 6. Clinical Evaluation Questions

Bác sĩ cần đánh giá các câu hỏi sau:

### 6.1. Anatomical correctness

- Mask có nằm đúng vùng EAT không?
- Có đưa nhầm mô mỡ ngoài màng ngoài tim vào không?
- Có bỏ sót vùng EAT không?
- Ranh giới giải phẫu có hợp lý trên các lát cắt liên tiếp không?
- Có vùng anatomy khó mà model xử lý không tốt không?

### 6.2. Segmentation quality

- Mask có liên tục trong không gian 3D không?
- Có vùng mask bất thường không?
- Có vùng bị phân đoạn thiếu hoặc thừa không?
- Overlay có dễ kiểm tra không?
- Có thể xác định lỗi nhanh chóng không?

### 6.3. Volume reliability

- Thể tích có được tính từ physical geometry đúng không?
- Kết quả có phù hợp với reference volume không?
- Sai lệch có tập trung ở các trường hợp cụ thể không?
- Sai lệch có liên quan đến protocol hoặc chất lượng ảnh không?

### 6.4. Review usability

- Bác sĩ có hiểu rõ vùng AI đã phân đoạn không?
- Có thể chỉnh sửa mask thuận tiện không?
- Có thể xem kết quả trước và sau hiệu chỉnh không?
- Có thể truy xuất model version và processing configuration không?

## 7. Clinical Review Form

Mỗi case cần được đánh giá bằng một biểu mẫu thống nhất.

### 7.1. Case information

| Field | Description |
|---|---|
| Case ID | Pseudonymized ID |
| Study ID | Study identifier |
| CT protocol | NCCT / CCTA / Other / Unknown |
| Image quality | Reviewer assessment |
| Model version | Version được sử dụng |
| GT version | Ground Truth version |

### 7.2. Review assessment

| Question | Suggested response |
|---|---|
| Anatomical boundary correct? | Yes / Partially / No / Unable to assess |
| EAT region correctly identified? | Yes / Partially / No / Unable to assess |
| Extrapericardial fat included? | Yes / No / Uncertain |
| EAT missed? | Yes / No / Uncertain |
| 3D continuity acceptable? | Yes / Partially / No |
| Volume result acceptable? | Yes / No / Requires reference |
| Manual correction needed? | Yes / No |
| Result usable for intended research task? | Yes / No / Conditional |

Các lựa chọn trả lời chỉ là cấu trúc biểu mẫu. Tiêu chí chấm điểm chi tiết phải được nhóm chuyên môn thống nhất trước khi thu thập dữ liệu.

### 7.3. Reviewer comments

Mỗi case cần có trường ghi chú:

- Anatomical issue.
- Segmentation issue.
- Volume issue.
- Image quality issue.
- Suggested correction.
- Other comments.

Không đưa thông tin định danh bệnh nhân vào ghi chú.

## 8. Reference Comparison

### 8.1. Segmentation comparison

So sánh predicted mask với Ground Truth đã được xác minh bằng:

- Dice.
- IoU.
- Precision.
- Recall.
- HD95.

Các metric này hỗ trợ định lượng mức độ khác biệt giữa hai mask, nhưng không thay thế đánh giá chuyên môn về giải phẫu.

### 8.2. Volume comparison

So sánh:

\[
V_{AI}
\]

với:

\[
V_{Reference}
\]

Báo cáo:

- Absolute volume error.
- Relative volume error.
- Mean absolute error.
- Mean bias.
- Limits of agreement.

Nếu reference volume được tạo từ mask của một bác sĩ, cần ghi rõ đây là reference annotation và không mặc định nó hoàn toàn không có sai số.

### 8.3. Inter-reader variability

Nếu nhiều bác sĩ annotation độc lập:

- So sánh volume giữa các bác sĩ.
- So sánh segmentation masks.
- Đánh giá mức độ khác biệt.
- Xác định cách xử lý trường hợp bất đồng.

Mục tiêu là hiểu cả sai số của AI và biến thiên giữa người đánh giá.

## 9. Human-in-the-loop Evaluation

CardioFat AI cần hỗ trợ người dùng:

1. Xem ảnh CT.
2. Xem segmentation overlay.
3. Bật/tắt mask.
4. Di chuyển qua các lát cắt.
5. Xem volume.
6. Hiệu chỉnh segmentation.
7. So sánh mask ban đầu và mask đã hiệu chỉnh.
8. Xác nhận hoặc từ chối kết quả.

### 9.1. Review outcomes

| Outcome | Meaning |
|---|---|
| `APPROVED` | Bác sĩ chấp nhận kết quả |
| `CORRECTED` | Bác sĩ đã chỉnh sửa |
| `REJECTED` | Bác sĩ không chấp nhận |
| `PENDING_REVIEW` | Chưa đánh giá |
| `FAILED` | Không tạo được kết quả hợp lệ |

### 9.2. Correction tracking

Nếu bác sĩ hiệu chỉnh:

- Lưu original prediction.
- Lưu corrected mask.
- Lưu version.
- Lưu thời gian hiệu chỉnh.
- Lưu reviewer pseudonym.
- Lưu lý do hiệu chỉnh nếu có.

Không ghi đè prediction ban đầu.

## 10. Failure and Safety Analysis

### 10.1. Potential failure modes

| Failure mode | Potential consequence | Proposed control |
|---|---|---|
| Sai ranh giới màng ngoài tim | Sai vùng EAT | Visual review |
| Nhầm mỡ ngoài màng ngoài tim | Overestimation | Anatomical boundary check |
| Bỏ sót EAT | Underestimation | Overlay and correction |
| Sai HU conversion | Sai phân loại mô mỡ | HU validation |
| Sai voxel spacing | Sai thể tích | Geometry validation |
| Sai series ordering | Sai volume mask | Series consistency check |
| CT protocol khác training data | Generalization failure | Protocol identification |
| Model inference failure | Không có kết quả | Explicit failure state |

### 10.2. Unsafe output handling

Nếu xảy ra một trong các tình huống sau, hệ thống không được đưa ra volume như một kết quả đã xác nhận:

- DICOM geometry không hợp lệ.
- Series không đầy đủ.
- HU conversion không xác định được.
- ROI không hợp lệ.
- Model inference thất bại.
- Mask không cùng không gian với ảnh.
- Không xác định được label semantics.

Hệ thống cần hiển thị trạng thái lỗi hoặc yêu cầu người dùng kiểm tra.

## 11. Clinical Validation Metrics

Các nhóm metric cần báo cáo:

### 11.1. Technical metrics

- Dice.
- IoU.
- Precision.
- Recall.
- HD95.
- Volume MAE.
- Bland–Altman agreement.

### 11.2. Expert review metrics

Có thể tổng hợp:

- Tỷ lệ case được chấp nhận.
- Tỷ lệ case cần hiệu chỉnh.
- Tỷ lệ case bị từ chối.
- Nhóm lỗi giải phẫu thường gặp.
- Mức độ nhất quán giữa reviewer.

Cần định nghĩa rõ mẫu số và tiêu chí trước khi tính tỷ lệ.

### 11.3. Workflow metrics

Nếu mục tiêu nghiên cứu bao gồm khả năng hỗ trợ thao tác của bác sĩ, có thể đo:

- Thời gian review mỗi case.
- Thời gian hiệu chỉnh.
- Số thao tác hiệu chỉnh.
- Tỷ lệ case cần can thiệp thủ công.

Các chỉ số này chỉ có ý nghĩa khi có protocol quan sát và so sánh phù hợp.

## 12. Validation Report Template

### 12.1. Study information

| Field | Value |
|---|---|
| Study ID | Pending |
| Study design | Pending |
| Dataset version | Pending |
| Model version | Pending |
| Ground Truth version | Pending |
| Number of patients | Pending |
| Number of reviewers | Pending |
| CT protocols | Pending |
| Study approval status | Pending |

### 12.2. Technical results

| Metric | Result |
|---|---|
| Dice | Pending |
| IoU | Pending |
| Volume MAE | Pending |
| Mean volume bias | Pending |
| Limits of agreement | Pending |
| Runtime | Pending |

### 12.3. Expert review results

| Metric | Result |
|---|---|
| Approved cases | Pending |
| Corrected cases | Pending |
| Rejected cases | Pending |
| Unreviewable cases | Pending |
| Common failure types | Pending |
| Reviewer agreement | Pending |

### 12.4. Interpretation

Báo cáo phải nêu:

- Kết quả chính.
- Các giới hạn.
- Các nhóm case hoạt động không tốt.
- Sự khác biệt giữa reviewer.
- Ảnh hưởng của CT protocol.
- Những vấn đề cần khắc phục.

Không sử dụng kết quả của một nhóm nhỏ case để khẳng định model hoạt động tốt trên toàn bộ bệnh nhân.

## 13. Governance and Ethical Requirements

Trước khi thực hiện validation trên dữ liệu bệnh nhân, nhóm cần xác minh:

- Quyền sử dụng dữ liệu.
- Phê duyệt nghiên cứu nếu cần.
- Yêu cầu của hội đồng đạo đức hoặc đơn vị quản lý.
- Quy trình pseudonymization.
- Quyền truy cập của reviewer.
- Quy định lưu trữ và chia sẻ dữ liệu.
- Quy định đối với phần mềm hỗ trợ y tế áp dụng tại đơn vị.

Không mặc định dữ liệu nội bộ được phép sử dụng cho mọi mục đích nghiên cứu hoặc huấn luyện.

## 14. Validation Stages

Đề xuất tiến trình:

### Stage 1 — Technical verification

- Kiểm tra DICOM.
- Kiểm tra HU.
- Kiểm tra geometry.
- Kiểm tra mask alignment.
- Kiểm tra volume calculation.

### Stage 2 — Expert annotation verification

- Xác nhận định nghĩa EAT.
- Xác nhận Ground Truth.
- Kiểm tra một số case mẫu.
- Xử lý bất đồng annotation.

### Stage 3 — Retrospective evaluation

- Khóa dataset và model version.
- Chạy benchmark.
- Bác sĩ review kết quả.
- Phân tích failure cases.

### Stage 4 — Independent evaluation

- Sử dụng tập dữ liệu độc lập nếu có.
- Đánh giá trên patient cohort chưa dùng trong development.
- Xem xét khác biệt scanner và protocol.

### Stage 5 — Further clinical study

Chỉ thực hiện khi có kế hoạch nghiên cứu, phê duyệt và nguồn lực phù hợp.

Không coi việc hoàn thành Stage 1–3 là tự động đủ điều kiện sử dụng lâm sàng.

## 15. Acceptance Criteria

Không đặt ra ngưỡng Dice hoặc MAE tùy ý khi chưa có ý kiến chuyên môn.

Trước khi tuyên bố đạt một mục tiêu validation, cần:

- [ ] Định nghĩa EAT được chuyên gia xác nhận.
- [ ] Ground Truth được xác minh.
- [ ] Dataset và protocol được tài liệu hóa.
- [ ] Patient-level split hợp lệ.
- [ ] Không có leakage.
- [ ] DICOM geometry được xác minh.
- [ ] HU conversion được kiểm tra.
- [ ] Segmentation metrics được tính.
- [ ] Volume metrics được tính.
- [ ] Bác sĩ đánh giá overlay.
- [ ] Failure cases được phân tích.
- [ ] Giới hạn của model được ghi nhận.
- [ ] Quyền sử dụng dữ liệu được xác minh.
- [ ] Báo cáo không đưa ra tuyên bố vượt quá bằng chứng.

## 16. Instructions for Codex

Khi xây dựng các chức năng phục vụ clinical review:

1. Không tạo chức năng chẩn đoán tự động.
2. Không hiển thị prediction như Ground Truth.
3. Không tự động chuyển trạng thái sang `APPROVED`.
4. Phải cho phép bác sĩ xem mask overlay.
5. Phải lưu prediction ban đầu.
6. Phải lưu corrected mask riêng.
7. Phải lưu model version và processing configuration.
8. Phải hiển thị lỗi khi geometry hoặc HU không hợp lệ.
9. Phải có trạng thái `PENDING_REVIEW`.
10. Không lưu thông tin định danh bệnh nhân vào log.
11. Không gửi DICOM ra bên ngoài nếu chưa được cho phép.
12. Không tuyên bố model đã được clinical validation khi chưa có báo cáo thực tế.

### Suggested review data structure

```json
{
  "case_id": "PSEUDONYMIZED_ID",
  "model_version": "cardiofat-segmentation-v0.1",
  "prediction_status": "COMPLETED",
  "review_status": "PENDING_REVIEW",
  "original_prediction_uri": "INTERNAL_STORAGE_REFERENCE",
  "corrected_mask_uri": null,
  "reviewer_id": null,
  "review_timestamp": null,
  "review_comment": null
}
```

Đây là schema minh họa, không phải dữ liệu bệnh nhân thực tế.

## 17. Current Validation Status

| Area | Status |
|---|---|
| Clinical target definition | Proposed, requires expert confirmation |
| Ground Truth | Pending verification |
| Reviewer protocol | Drafted |
| Retrospective validation | Not performed |
| Independent validation | Not performed |
| Clinical validation | Not performed |
| Regulatory assessment | Pending |

**Conclusion**

CardioFat AI hiện được định hướng là công cụ nghiên cứu và hỗ trợ định lượng EAT trên CT.

Việc đánh giá phải bao gồm tính đúng đắn giải phẫu, độ chính xác thể tích, khả năng phát hiện lỗi và khả năng kiểm tra của bác sĩ. Chưa có bằng chứng để tuyên bố hệ thống đã được xác nhận lâm sàng.

**End of document.**