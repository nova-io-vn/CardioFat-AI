# MODEL COMPARISON — CARDIOFAT AI

**Document path:** `docs/research/MODEL_COMPARISON.md`  
**Project:** CardioFat AI  
**Status:** Research Draft — Pending Dataset and Ground Truth Verification  
**Version:** 1.0

---

## 1. Purpose

Tài liệu này xác định và so sánh các phương pháp AI và xử lý ảnh có thể sử dụng để phân đoạn, xác định vùng và định lượng Epicardial Adipose Tissue (EAT) trên ảnh CT.

Mục tiêu là lựa chọn phương án phù hợp với:

- Khối lượng dữ liệu hiện có.
- Chất lượng và tính xác thực của Ground Truth.
- Khả năng triển khai MVP trong thời gian ngắn.
- Khả năng mở rộng sang huấn luyện và fine-tuning.
- Khả năng bảo toàn thông tin HU và hình học DICOM.
- Khả năng đánh giá kết quả bằng cả chỉ số segmentation và sai số thể tích.

**Nguyên tắc:** Không lựa chọn mô hình chỉ dựa trên Dice Score hoặc kết quả công bố trong nghiên cứu. Mô hình phải được đánh giá trên dữ liệu phù hợp với mục tiêu và quy trình của CardioFat AI.

## 2. Problem decomposition

Bài toán EAT segmentation nên được chia thành các nhiệm vụ riêng biệt.

### 2.1. Anatomical boundary segmentation

Xác định ranh giới giải phẫu cần thiết để giới hạn vùng EAT, đặc biệt là ranh giới màng ngoài tim (pericardium).

Đầu ra có thể là:

- Pericardium mask.
- Epicardial region mask.
- Anatomical ROI mask.

Đây là bước quan trọng vì mô mỡ bên ngoài màng ngoài tim không được tự động xem là EAT.

### 2.2. Fat tissue identification

Xác định các voxel có đặc tính HU phù hợp với mô mỡ.

Có thể sử dụng HU threshold sau khi đã chuyển đổi dữ liệu CT đúng cách.

Khoảng HU thường được nghiên cứu cho mô mỡ có thể tham khảo khoảng -190 đến -30 HU, nhưng đây không phải ngưỡng mặc định đã được xác nhận cho CardioFat AI.

Ngưỡng thực tế cần được xác minh theo:

- Loại CT và protocol chụp.
- Contrast hay non-contrast CT.
- Định nghĩa EAT được nhóm chuyên môn lựa chọn.
- Cách xây dựng Ground Truth.
- Đặc điểm dữ liệu của từng scanner.

### 2.3. EAT mask generation

Kết hợp anatomical ROI và fat tissue identification để tạo EAT mask.

Ví dụ về nguyên tắc xử lý:

```python
eat_mask = (
    anatomical_roi_mask
    & fat_threshold_mask
)
```

Đây chỉ là mô tả logic. Cách xác định anatomical ROI và hướng mask cần được xác nhận bằng dữ liệu thực tế.

### 2.4. EAT volume quantification

Tính thể tích từ số voxel được phân loại là EAT và kích thước voxel theo đơn vị vật lý.

\[
V_{mm^3}=N_{voxels}\times S_x\times S_y\times S_z
\]

\[
V_{mL}=\frac{V_{mm^3}}{1000}
\]

Không được sử dụng số lượng pixel đơn thuần để báo cáo thể tích nếu chưa có thông tin spacing hợp lệ.

---

## 3. Candidate approaches

CardioFat AI xem xét ba hướng tiếp cận chính.

| Approach | Description | Main output |
|---|---|---|
| Anatomical segmentation + HU threshold | AI xác định vùng giải phẫu, sau đó lọc voxel theo HU | EAT mask |
| Direct EAT segmentation | Mô hình dự đoán trực tiếp EAT mask từ CT | EAT mask |
| Hybrid / semi-automatic | Kết hợp xử lý ảnh, ROI, HU threshold và thao tác hiệu chỉnh | EAT mask có thể kiểm tra |

Không nên nhầm lẫn mô hình phân đoạn màng ngoài tim với mô hình phân đoạn EAT. Hai mô hình có target khác nhau và không thể thay thế trực tiếp cho nhau.

## 4. Model architecture comparison

### 4.1. Classical HU threshold + anatomical ROI

**Mô tả**

Sử dụng HU threshold để tìm voxel thuộc vùng mỡ, sau đó giới hạn trong ROI giải phẫu.

ROI có thể được tạo bằng:

- Manual contour.
- Semi-automatic contour.
- Anatomical segmentation model.
- ROI đã được chuyên gia xác nhận.

**Ưu điểm**

- Dễ giải thích.
- Dễ kiểm tra từng bước.
- Không yêu cầu huấn luyện deep learning.
- Phù hợp xây dựng baseline.
- Có thể tính thể tích trực tiếp từ DICOM geometry.

**Hạn chế**

- Không tự xác định được ranh giới giải phẫu nếu chưa có ROI.
- Nhạy cảm với ngưỡng HU.
- Có thể bao gồm mô mỡ ngoài màng ngoài tim nếu ROI không chính xác.
- Không phù hợp để tuyên bố tự động hoàn toàn nếu ROI phải vẽ thủ công.

**Vai trò trong CardioFat AI**

Đây là baseline nên xây dựng trước để kiểm chứng toàn bộ pipeline DICOM → HU → ROI → EAT mask → volume.

### 4.2. 2D U-Net

**Mô tả**

Mô hình xử lý từng lát cắt CT riêng biệt.

Input:

```text
[H, W, 1]
```

Output:

```text
[H, W, C]
```

Trong đó C là số lớp segmentation.

**Ưu điểm**

- Kiến trúc tương đối đơn giản.
- Nhu cầu bộ nhớ thấp hơn mô hình 3D.
- Có nhiều implementation và tài liệu tham khảo.
- Dễ thử nghiệm trên tập dữ liệu nhỏ hơn so với mô hình 3D, dù vẫn cần đủ dữ liệu và kiểm soát overfitting.

**Hạn chế**

- Không trực tiếp sử dụng thông tin giữa các lát cắt.
- Có thể tạo mask không liên tục theo trục Z.
- Khó duy trì tính nhất quán của anatomical boundary trong không gian 3D.

**Failure modes cần kiểm tra**

- Mask biến dạng giữa hai lát cắt liên tiếp.
- Phân đoạn thiếu hoặc thừa ở vùng ranh giới.
- Dự đoán nhầm mô mỡ ngoài ROI.
- Hiệu quả giảm khi protocol CT thay đổi.

**Mức độ phù hợp**

Có thể dùng làm baseline deep learning nếu dữ liệu có mask 2D đã xác minh và nhóm nghiên cứu muốn đánh giá phương pháp slice-by-slice.

### 4.3. 2.5D U-Net / DeepLab

**Mô tả**

Sử dụng nhiều lát cắt lân cận làm đầu vào để bổ sung thông tin không gian mà không cần xử lý toàn bộ volume 3D.

Ví dụ:

```text
Input:
Slice(z-1)
Slice(z)
Slice(z+1)

Output:
Segmentation of Slice(z)
```

Có thể mở rộng thành nhiều lát cắt lân cận tùy thiết kế.

**Ưu điểm**

- Có thêm ngữ cảnh theo trục Z.
- Nhu cầu bộ nhớ thường thấp hơn 3D CNN.
- Có thể phù hợp với dữ liệu CT có số lượng bệnh nhân hạn chế.
- Dễ tận dụng các backbone 2D đã có.

**Hạn chế**

- Không biểu diễn đầy đủ quan hệ không gian 3D.
- Kết quả vẫn có thể thiếu nhất quán giữa các lát cắt.
- Cần thiết kế preprocessing để xử lý khoảng cách lát cắt khác nhau.

**Nghiên cứu tham khảo**

Nghiên cứu năm 2021 về Automatic Deep Learning Segmentation and Quantification of EAT in Non-Contrast CT sử dụng hướng tiếp cận segmentation dựa trên DeepLab v3+ và dữ liệu CT không tiêm thuốc.

DOI: https://doi.org/10.1109/EMBC46164.2021.9630953

**Mức độ phù hợp**

Là ứng viên để thử nghiệm nếu dữ liệu Ground Truth chủ yếu được tổ chức theo lát cắt và tài nguyên GPU hạn chế.

### 4.4. 3D U-Net

**Mô tả**

Mô hình xử lý một volume hoặc patch 3D.

Input minh họa:

```text
[D, H, W, 1]
```

Output:

```text
[D, H, W, C]
```

**Ưu điểm**

- Khai thác thông tin không gian ba chiều.
- Có khả năng duy trì tính liên tục giữa các lát cắt.
- Phù hợp với bài toán segmentation thể tích.
- Có thể tận dụng hình học không gian của CT.

**Hạn chế**

- Yêu cầu bộ nhớ GPU lớn hơn.
- Khó huấn luyện ổn định khi dữ liệu nhỏ.
- Phải xử lý khác biệt spacing và kích thước volume.
- Cần kiểm soát patch sampling và class imbalance.

**Failure modes cần kiểm tra**

- Mất cấu trúc khi chia volume thành patch.
- Dự đoán thiếu vùng nhỏ.
- Sai lệch khi resampling.
- Overfitting theo bệnh nhân hoặc scanner.
- Sai khác giữa các protocol chụp.

**Mức độ phù hợp**

Phù hợp để nghiên cứu khi đã có dữ liệu 3D và Ground Truth đủ tin cậy.

### 4.5. 3D U-Net++

**Mô tả**

U-Net++ sử dụng cấu trúc skip connection lồng nhau để cải thiện việc kết hợp đặc trưng ở nhiều mức độ.

Phiên bản 3D có thể được sử dụng cho segmentation thể tích.

**Ưu điểm**

- Khả năng kết hợp đặc trưng ở nhiều cấp.
- Có thể phù hợp với anatomical segmentation.
- Có nghiên cứu ứng dụng trong phân đoạn pericardium và định lượng mỡ quanh tim.

**Hạn chế**

- Kiến trúc phức tạp hơn baseline.
- Yêu cầu kiểm soát memory và training.
- Không mặc nhiên tốt hơn 3D U-Net trên dataset nhỏ.
- Cần kiểm tra checkpoint và implementation cụ thể.

**Nghiên cứu tham khảo**

Nghiên cứu năm 2025 về tự động định lượng EAT trên CT sử dụng mô hình 3D UNet++ để phân đoạn pericardium, kết hợp HU thresholding để xác định mô mỡ.

DOI: https://doi.org/10.1093/ehjdh/ztaf116

Đây là tài liệu đáng chú ý cho hướng anatomical segmentation + HU threshold. Kết quả công bố không phải kết quả của CardioFat AI.

### 4.6. Residual U-Net

**Mô tả**

Sử dụng residual blocks để hỗ trợ truyền thông tin qua các tầng mạng sâu.

Có thể triển khai dưới dạng 2D hoặc 3D.

**Ưu điểm**

- Có thể hỗ trợ huấn luyện mạng sâu.
- Có thể sử dụng trong segmentation y tế.
- Có nhiều biến thể implementation.

**Hạn chế**

- Không giải quyết trực tiếp vấn đề thiếu Ground Truth.
- Tăng độ phức tạp so với baseline.
- Cần thực nghiệm để chứng minh lợi ích trên dữ liệu cụ thể.

**Mức độ phù hợp**

Là ứng viên nghiên cứu sau khi có baseline và protocol đánh giá ổn định.

---

## 5. Summary comparison matrix

| Approach | Spatial context | GT requirements | Compute | Main advantage | Main limitation |
|---|---|---|---|---|---|
| HU + manual ROI | 2D/3D tùy pipeline | ROI được xác minh | Low | Dễ kiểm tra, dễ triển khai | Không tự động xác định ROI |
| 2D U-Net | 2D | 2D masks | Low–Medium | Đơn giản, dễ thử nghiệm | Thiếu ngữ cảnh 3D |
| 2.5D U-Net | Local 3D context | Slice masks có liên kết | Medium | Cân bằng context và memory | Không xử lý full 3D |
| 3D U-Net | Full/local 3D | 3D masks | High | Không gian 3D | Tốn memory, cần dữ liệu |
| 3D U-Net++ | Full/local 3D | 3D masks | High | Multi-scale feature fusion | Phức tạp hơn |
| Residual U-Net | Tùy phiên bản | 2D/3D masks | Medium–High | Residual learning | Cần chứng minh lợi ích |

Mức compute trong bảng là đánh giá tương đối theo kiến trúc, không phải benchmark trên phần cứng của dự án.

---

## 6. Research references and candidate implementations

Các tài liệu sau được dùng để định hướng, không phải bằng chứng rằng có sẵn checkpoint tương thích với CardioFat AI.

### 6.1. DeepFat

Paper: DeepFat: Automatic segmentation and quantification of epicardial adipose tissue from cardiac CT scans.

Link: https://doi.org/10.1038/s41598-022-06351-z

Ý nghĩa:

- Nghiên cứu trực tiếp về EAT.
- Có thể tham khảo cách xây dựng segmentation pipeline.
- Cần đọc kỹ modality, preprocessing, label definition và cách đánh giá.

Không giả định rằng model weights hoặc mã nguồn đầy đủ có sẵn.

### 6.2. HARTA

Repository: https://github.com/aforebelo/HARTA

Đây là một hướng tiếp cận semi-automatic để định lượng EAT từ CT.

Cần kiểm tra:

- Repository còn hoạt động hay không.
- Ngôn ngữ và framework.
- Input format.
- Cách xử lý DICOM.
- Phụ thuộc phần mềm.
- License.
- Có model weights hay chỉ có mã xử lý.
- Có thể tái sử dụng từng module hay không.

Không mặc định HARTA có thể chạy trực tiếp trên dataset của dự án.

### 6.3. EAT_Assessment

Repository: https://github.com/ukb-rad-cfqiai/EAT_Assessment

Đây là một pipeline nghiên cứu liên quan đến định vị aortic valve và segmentation EAT.

Cần xác minh:

- Kiến trúc cụ thể.
- Model checkpoint.
- Input CT protocol.
- Input geometry.
- Preprocessing.
- Label definition.
- License.
- Khả năng chạy inference độc lập.

Đặc biệt cần kiểm tra sự tương thích giữa checkpoint và phiên bản code trước khi sử dụng.

### 6.4. MultiD4CAD

Reference: https://doi.org/10.5281/zenodo.15063615

Có thể khảo sát như một nguồn dữ liệu liên quan đến cardiac CT/CCTA.

Trước khi sử dụng, phải xác minh:

- Có ảnh NIfTI hay không.
- Có segmentation masks hay không.
- Mask thuộc cấu trúc giải phẫu nào.
- Có EAT labels hay chỉ anatomical structures.
- Có đủ metadata spacing, origin và direction không.
- License và điều kiện sử dụng.

Không coi dataset có cardiac masks là dataset EAT Ground Truth nếu chưa xác minh.

### 6.5. Visual Lab Cardiac Fat Database

Website: https://visual.ic.uff.br/en/cardio/ctfat/

Đây là nguồn dữ liệu dự án đã báo cáo tải xuống.

Các thư mục đã được ghi nhận:

```text
Dicom-Originals/
FatImages/
GroundTruth-CombinedRange/
GroundTruth-HigherRange/
GroundTruth-FatRange/
```

Chưa được kết luận tên thư mục tương ứng với semantic label nào.

Cần kiểm tra file thực tế, tài liệu dataset, pixel values, dimensions và correspondence giữa ảnh với DICOM.

---

## 7. Recommended development strategy

### 7.1. Phase A — Baseline kỹ thuật

**Mục tiêu:** Chứng minh pipeline xử lý CT và định lượng EAT có thể hoạt động trên một case được kiểm tra.

Xác minh Ground Truth và quy mô dữ liệu trước khi cân nhắc huấn luyện mô hình deep learning.

Pipeline đề xuất:

```text
DICOM Import
     |
     v
Series Validation
     |
     v
HU Conversion
     |
     v
3D Volume Construction
     |
     v
Anatomical ROI
(Manual / Verified Existing Mask)
     |
     v
HU Thresholding
     |
     v
EAT Candidate Mask
     |
     v
Manual Review / Correction
     |
     v
Volume Quantification
     |
     v
3D Visualization + Export
```

Yêu cầu:

1. Đọc đúng một CT series.
2. Xác định thứ tự lát cắt bằng thông tin hình học.
3. Chuyển đổi HU đúng một lần.
4. Giữ spacing, origin và direction.
5. Xác định ROI bằng phương pháp đã được xác minh.
6. Áp dụng HU threshold theo cấu hình có thể thay đổi.
7. Hiển thị mask overlay.
8. Cho phép người dùng kiểm tra và hiệu chỉnh.
9. Tính volume theo đơn vị mL.
10. Lưu lại cấu hình và trạng thái review.

**Điều kiện quan trọng:** Nếu chưa có ROI được xác minh, có thể xây dựng giao diện ROI thủ công để demo. Khi đó phải mô tả đây là quy trình bán tự động, không phải mô hình tự động phân đoạn EAT đã được kiểm chứng.

### 7.2. Phase B — Verified anatomical segmentation

Sau khi xác minh Ground Truth, nghiên cứu mô hình phân đoạn anatomical ROI/pericardium.

Ứng viên:

- 2D U-Net.
- 2.5D U-Net.
- 3D U-Net.
- 3D U-Net++.

Nên bắt đầu bằng kiến trúc đơn giản để có baseline trước khi tăng độ phức tạp.

### 7.3. Phase C — Direct EAT segmentation

Chỉ thực hiện khi có EAT mask với semantic meaning rõ ràng và được xác nhận.

So sánh:

- Direct EAT segmentation.
- Anatomical segmentation + HU threshold.
- Hybrid model + HU threshold + manual correction.

Không giả định direct EAT segmentation luôn tốt hơn hướng anatomical segmentation kết hợp thresholding.

### 7.4. Phase D — Generalization and validation

Đánh giá trên patient-level split.

Nếu có đủ dữ liệu, cần đánh giá thêm trên:

- Scanner khác nhau.
- Protocol chụp khác nhau.
- Contrast và non-contrast CT.
- Các trường hợp anatomy khó.
- Các trường hợp có artifact.

Không được gộp các lát cắt của cùng một bệnh nhân vào cả train và test.

---

## 8. Model selection decision matrix

| Criterion | HU + ROI | 2D/2.5D | 3D U-Net | 3D U-Net++ |
|---|---|---|---|---|
| Initial technical baseline | High suitability | Conditional | Low suitability | Low suitability |
| Need verified labels | ROI required | Yes | Yes | Yes |
| 3D consistency | Depends on ROI | Limited | Strong potential | Strong potential |
| Compute demand | Low | Low–Medium | High | High |
| Interpretability | High | Medium | Medium | Medium |
| Small dataset risk | Lower model risk | Overfitting risk | Higher overfitting risk | Higher overfitting risk |
| Automatic anatomical boundary | No, unless supplied | Potentially | Potentially | Potentially |

Đây là đánh giá định tính để định hướng lựa chọn, không phải kết quả benchmark.

### 8.1. Conditional recommendation

**For the initial technical baseline:**

Ưu tiên HU + anatomical ROI + manual review.

Lý do:

- Có thể kiểm tra từng bước.
- Không phụ thuộc vào việc huấn luyện model từ đầu.
- Cho phép xác minh tính đúng đắn của HU và volume.
- Phù hợp để xây dựng pipeline hoàn chỉnh trước.

**For the first deep learning experiment:**

- Nếu Ground Truth là mask 2D: bắt đầu với 2D U-Net hoặc 2.5D U-Net.
- Nếu Ground Truth là mask 3D đã xác minh: so sánh 3D U-Net với 3D U-Net++.
- Nếu có model pretrained tương thích: đánh giá checkpoint trên validation set trước khi quyết định fine-tuning.
- Nếu chỉ có anatomical masks: không coi đó là EAT masks.

**For direct EAT segmentation:**

Chỉ lựa chọn khi có nhãn EAT đúng định nghĩa và mapping được xác nhận.

---

## 9. Pretrained model and checkpoint verification

Trước khi sử dụng một model pretrained, cần ghi lại:

| Item | Verification requirement |
|---|---|
| Repository | URL và commit/version |
| Architecture | Model class và cấu hình |
| Checkpoint | File weights thực tế |
| License | Điều kiện sử dụng |
| Modality | NCCT, CCTA hoặc modality khác |
| Input | Shape, spacing, intensity range |
| Preprocessing | Resampling, normalization, crop |
| Output | Class mapping và mask semantics |
| Training data | Dataset và label definition |
| Inference | Dependencies và runtime |
| Compatibility | Khả năng chạy với dữ liệu CardioFat AI |

Không được nhầm lẫn giữa:

- Repository có mã nguồn.
- Repository có model architecture.
- Repository có checkpoint.
- Checkpoint có thể chạy.
- Checkpoint có thể áp dụng cho EAT segmentation.

Đây là các trạng thái khác nhau.

Không được tự tạo đường dẫn tải weights hoặc khẳng định pretrained weights tồn tại khi chưa kiểm tra.

---

## 10. Evaluation requirements for model selection

Mọi ứng viên phải được đánh giá trên cùng patient-level split và cùng Ground Truth.

### 10.1. Segmentation metrics

- Dice Similarity Coefficient.
- Intersection over Union.
- Precision.
- Recall.
- HD95.

Các metric cần được tính trên đúng vùng đánh giá và theo cùng quy tắc xử lý empty mask.

### 10.2. Volume metrics

- Absolute Volume Error.
- Mean Absolute Error.
- Relative Volume Error.
- Bland–Altman analysis.
- Correlation, nếu phù hợp.

Dice cao không đảm bảo volume chính xác. Vì vậy, không được lựa chọn model chỉ bằng Dice.

### 10.3. Operational metrics

- Inference time.
- Peak memory.
- GPU/CPU requirement.
- Failed case rate.
- Manual correction time.
- Model loading time.

### 10.4. Failure analysis

Mỗi experiment cần kiểm tra các lỗi:

- Pericardium boundary bị phân đoạn sai.
- EAT bị bỏ sót.
- Mô mỡ ngoài màng ngoài tim bị đưa vào mask.
- Sai lệch khi resampling.
- Không xử lý đúng spacing.
- Dự đoán không liên tục giữa các lát cắt.
- Sai khác giữa scanner/protocol.
- Lỗi khi đọc DICOM hoặc xử lý series không hợp lệ.

---

## 11. Model selection criteria

Model cuối cùng không chỉ dựa trên một metric.

Đề xuất đánh giá theo các nhóm tiêu chí:

1. **Anatomical correctness:** mask đúng vùng EAT theo định nghĩa đã xác nhận.
2. **Quantification accuracy:** thể tích phù hợp với Ground Truth.
3. **Generalization:** hoạt động ổn định trên bệnh nhân chưa xuất hiện trong training.
4. **Reproducibility:** có thể tái tạo kết quả bằng cùng dữ liệu và cấu hình.
5. **Compute feasibility:** phù hợp phần cứng triển khai.
6. **Integration feasibility:** dễ tích hợp vào CardioFat AI.
7. **Licensing:** quyền sử dụng model, code và dataset phù hợp.
8. **Clinical reviewability:** bác sĩ có thể xem, kiểm tra và sửa kết quả.

Các tiêu chí và trọng số cụ thể sẽ được xác định sau khi có baseline và ý kiến chuyên môn.

---

## 12. Open questions

Các câu hỏi cần giải quyết trước khi chốt kiến trúc:

| Question | Why it matters | Status |
|---|---|---|
| CT là non-contrast hay CCTA? | Ảnh hưởng preprocessing và HU threshold | Pending |
| EAT được định nghĩa chính xác thế nào? | Xác định target segmentation | Pending |
| Các thư mục GroundTruth có semantic mapping nào? | Xác định loại mask | Pending |
| Có mask pericardium riêng không? | Lựa chọn anatomical segmentation | Pending |
| Có bao nhiêu patient có mask hợp lệ? | Xác định khả năng huấn luyện | Pending |
| GPU và VRAM hiện có? | Chọn kiến trúc | Pending |
| Có được phép sử dụng pretrained weights không? | License và triển khai | Pending |
| Có cần xử lý nhiều scanner không? | Đánh giá generalization | Pending |

---

## 13. Instructions for Codex

Khi triển khai theo tài liệu này:

1. Đọc `PROJECT_SPECIFICATION.md`, `DATA_DICTIONARY.md`, `DATASET_DOCUMENTATION.md` và `GROUND_TRUTH_PROTOCOL.md`.
2. Không tự suy luận semantic meaning của Ground Truth từ tên thư mục.
3. Không huấn luyện nếu chưa xác minh nhãn.
4. Không sử dụng test set để tuning.
5. Không chia train/test theo slice; phải chia theo patient.
6. Không thay đổi HU, spacing, origin hoặc direction ngoài preprocessing đã định nghĩa.
7. Không tự tải hoặc sử dụng checkpoint không rõ license và nguồn gốc.
8. Không đưa metric giả vào UI, báo cáo hoặc tài liệu.
9. Mọi model cần có config và version.
10. Giữ baseline threshold-based độc lập với deep learning module.
11. Tách preprocessing, inference, postprocessing và volume calculation thành các module.
12. Viết test cho HU conversion, mask alignment và volume calculation.

### Expected implementation structure

```text
app/
├── data/
│   ├── dicom_reader.py
│   ├── series_validator.py
│   └── volume_builder.py
├── preprocessing/
│   ├── hu_converter.py
│   └── resampling.py
├── segmentation/
│   ├── base.py
│   ├── threshold_baseline.py
│   ├── anatomical_roi.py
│   └── models/
│       ├── unet2d.py
│       ├── unet25d.py
│       └── unet3d.py
├── quantification/
│   └── eat_volume.py
└── evaluation/
    ├── segmentation_metrics.py
    └── volume_metrics.py
```

Đây là cấu trúc tham khảo, không bắt buộc phải tạo toàn bộ module ngay trong MVP.

---

## 14. Final decision status

| Decision | Current status |
|---|---|
| MVP approach | Proposed: HU + anatomical ROI + manual review |
| First deep learning architecture | Pending GT verification |
| Direct EAT segmentation | Pending semantic label verification |
| Pretrained checkpoint | Not selected |
| Fine-tuning | Not started |
| Final model | Not selected |
| Clinical validation | Not performed |

**Current conclusion**

CardioFat AI nên ưu tiên xây dựng baseline định lượng có thể kiểm tra và tái lập trước. Sau khi xác minh Ground Truth, nhóm mới tiến hành so sánh các mô hình segmentation phù hợp.

Không có mô hình nào được tuyên bố là tốt nhất cho CardioFat AI cho đến khi được đánh giá trên dữ liệu của chính dự án.

**End of document.**
