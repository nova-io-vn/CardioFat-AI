# Ground Truth analysis and correspondence

Generated: 2026-11-07

## Ground Truth categories

| Category | Status | Observed representation | Semantic interpretation | Training use | Evaluation use |
|---|---|---|---|---|---|
| GroundTruth-CombinedRange | UNKNOWN | PARTIALLY_VERIFIED — encoding modes RGB=849; bit depths 24=849; observed appearances grayscale_rgb=38, rgb_color_image=811; maximum unique pixel values/colors in one file=4001 | UNKNOWN — no verified annotation protocol or label mapping inspected | NOT APPROVED — semantics, provenance, and alignment are unverified | NOT APPROVED — independent reference eligibility is unverified |
| GroundTruth-HigherRange | UNKNOWN | PARTIALLY_VERIFIED — encoding modes RGB=849; bit depths 24=849; observed appearances grayscale_rgb=38, rgb_color_image=811; maximum unique pixel values/colors in one file=778 | UNKNOWN — no verified annotation protocol or label mapping inspected | NOT APPROVED — semantics, provenance, and alignment are unverified | NOT APPROVED — independent reference eligibility is unverified |
| GroundTruth-FatRange | UNKNOWN | PARTIALLY_VERIFIED — encoding modes RGB=844; bit depths 24=844; observed appearances grayscale_rgb=38, rgb_color_image=806; maximum unique pixel values/colors in one file=4015 | UNKNOWN — no verified annotation protocol or label mapping inspected | NOT APPROVED — semantics, provenance, and alignment are unverified | NOT APPROVED — independent reference eligibility is unverified |

No local source reviewed in this inspection establishes annotation provenance, anatomical target, label mapping, HU threshold method, or expert review. Therefore semantic status remains `UNKNOWN` for all categories, regardless of pixel appearance.

## DICOM/BMP file-level evidence

| BMP category | DICOM files | BMP files | Unique stem pairs | Ambiguous stem pairs | Dimension matches within unique stem pairs | Exact raw pixel matches | Confidence |
|---|---|---|---|---|---|---|---|
| FatImages | 878 | 926 | 0 | 0 | 0 | 0 | UNKNOWN |
| GroundTruth-CombinedRange | 878 | 849 | 0 | 0 | 0 | 0 | UNKNOWN |
| GroundTruth-HigherRange | 878 | 849 | 0 | 0 | 0 | 0 | UNKNOWN |
| GroundTruth-FatRange | 878 | 844 | 0 | 0 | 0 | 0 | UNKNOWN |

Exact stem, matching dimensions, or exact pixel values are only file-level clues. They do not establish patient/study identity, physical slice ordering, or image-mask spatial alignment. Overall DICOM/BMP physical correspondence remains `UNKNOWN`.
