"""Deterministic local report drafting; no language model or network access."""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from .schemas import StrictSchema


class ReportReview(StrictSchema):
    """Unverified operator observations, separate from expert verification."""

    anatomy: Literal["NOT_ASSESSED", "CHECKED", "NEEDS_REVISION"] = "NOT_ASSESSED"
    coverage: Literal["NOT_ASSESSED", "CHECKED", "NEEDS_REVISION"] = "NOT_ASSESSED"
    artifacts: Literal["NOT_ASSESSED", "CHECKED", "NEEDS_REVISION"] = "NOT_ASSESSED"
    note: str = Field(default="", max_length=2000)


def draft_narrative(report: dict) -> dict:
    """Describe authoritative measurements without interpreting cardiac health.

    No clinical cut-offs, model-quality claims or risk classification are used.
    A review checklist does not change the expert/clinical status.
    """
    target = {"ROI": "ROI (vùng quan tâm; không phải phép đo EAT)",
              "EAT_CANDIDATE": "mask ứng viên EAT thử nghiệm",
              "MASK_CANDIDATE": "mask thử nghiệm chưa xác nhận đối tượng giải phẫu"}[report["target"]]
    geometry = report["geometry"]
    source_volume = report["source_volume_ml"]
    relative = (report["volume_change_ml"] / source_volume * 100) if source_volume > 0 else None
    statistics = report["hu_statistics"]
    hu_text = (f"HU trong mask: trung bình {statistics['mean']:.2f}, "
               f"độ lệch chuẩn {statistics['std']:.2f}, "
               f"min/max {statistics['min']:.2f}/{statistics['max']:.2f}. "
               "Đây là thống kê voxel được chọn, không phải tiêu chuẩn xác nhận mô mỡ."
               if statistics["status"] == "AVAILABLE" else
               "Không có thống kê HU hợp lệ trong mask (mask rỗng hoặc nguồn HU chưa xác nhận).")
    comparison = (f"So với nguồn trực tiếp: {source_volume:.4f} mL → {report['volume_ml']:.4f} mL; "
                  f"chênh lệch có dấu {report['volume_change_ml']:+.4f} mL. "
                  + (f"Thay đổi tương đối {relative:+.2f}%. " if relative is not None else
                     "Thay đổi tương đối không xác định vì thể tích nguồn bằng 0. ")
                  + "Đây là khác biệt giữa các mask, không phải sai số so với chuẩn tham chiếu.")
    original_ai = report.get("original_ai_measurement")
    if original_ai:
        comparison += (f" Mask AI gốc: {original_ai['volume_ml']:.4f} mL; "
                       f"chênh lệch từ AI gốc {report['volume_ml'] - original_ai['volume_ml']:+.4f} mL.")
    sections = [
        {"title": "Phạm vi báo cáo", "text": f"Báo cáo định lượng {target}. Nguồn: {report['source_type']}; "
         f"revision nguồn {report['source_revision']}. Kết quả đang chờ kiểm tra chuyên môn."},
        {"title": "Kết quả đo", "text": f"Thể tích mask {report['volume_ml']:.4f} mL; "
         f"{report['voxel_count']} voxel; thể tích mỗi voxel {report['voxel_volume_mm3']:.6f} mm³. "
         "Công thức: số voxel × spacing X × spacing Y × spacing Z / 1000."},
        {"title": "Đối chiếu mask", "text": comparison},
        {"title": "Đặc tính HU", "text": hu_text},
        {"title": "Kiểm tra kỹ thuật", "text": f"Mask khớp grid CT: {geometry['dimensions_xyz']} voxel; "
         f"spacing {geometry['spacing_xyz_mm']} mm; hệ tọa độ LPS. "
         f"{len(report['modified_slices'])} lát đã thay đổi so với nguồn trực tiếp. "
         "Geometry hợp lệ không chứng minh ranh giới giải phẫu đúng hoặc CT bao phủ đầy đủ EAT."},
        {"title": "Giới hạn và bước tiếp theo", "text": "Cần người có chuyên môn kiểm tra ranh giới màng ngoài tim, "
         "phần mỡ gán dư/bỏ sót, phạm vi lát cắt và artifact trước khi diễn giải. "
         "Không suy ra chẩn đoán, mức nguy cơ tim mạch hoặc điều trị từ bản báo cáo này. "
         "Chưa có đánh giá độc lập với tham chiếu đầy đủ để xác nhận độ chính xác thể tích."},
    ]
    return {"engine": "LOCAL_TEMPLATE", "template_version": "cardiofat-measurement-report-v1",
            "external_api_used": False, "status": "DRAFT_PENDING_REVIEW",
            "patient_health_assessment": "NOT_PERFORMED", "sections": sections,
            "relative_change_from_source_percent": relative,
            "review": report["report_review"], "review_identity": "NOT_AUTHENTICATED"}
