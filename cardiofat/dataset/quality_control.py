"""Aggregated quality issues for inventory, DICOM, images, and annotations."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class QualityIssue:
    severity: str
    code: str
    count: int
    description: str


def build_quality_issues(inventory, dicom, image_inspections, correspondence) -> tuple[QualityIssue, ...]:
    """Build privacy-safe QC findings; unknown semantics block supervised use."""
    issues: list[QualityIssue] = []
    if inventory.missing_categories:
        issues.append(QualityIssue("WARNING", "MISSING_CATEGORIES", len(inventory.missing_categories),
                                   "One or more expected dataset categories are absent."))
    if inventory.duplicate_hash_count:
        issues.append(QualityIssue("INFO", "DUPLICATE_BMP_CONTENT", inventory.duplicate_hash_count,
                                   "Exact SHA-256 duplicate BMP copies were found; duplicates are reported, not removed."))
    for category in inventory.categories:
        if category.unexpected_file_count:
            issues.append(QualityIssue("WARNING", "UNEXPECTED_FILE_TYPES", category.unexpected_file_count,
                                       f"Unexpected extensions occur in category {category.name}."))
        if category.empty_directory_count:
            issues.append(QualityIssue("INFO", "EMPTY_DIRECTORIES", category.empty_directory_count,
                                       f"Empty subdirectories occur in category {category.name}."))
    for code, count in dicom.issue_counts:
        severity = "ERROR" if code in {
            "UNREADABLE_DICOM", "INCONSISTENT_DIMENSIONS", "INCONSISTENT_ORIENTATION",
            "DUPLICATE_SLICE_POSITION", "UNSUPPORTED_MULTIFRAME", "INVALID_GEOMETRY",
            "PIXEL_DATA_UNREADABLE", "MISSING_SLICE_POSITION", "UNSUPPORTED_PIXEL_FORMAT",
            "INVALID_INSTANCE_UID", "INVALID_UID_FIELDS", "MISSING_STUDY_OR_SERIES_UID", "INVALID_PIXEL_SPACING",
        } else "WARNING"
        issues.append(QualityIssue(severity, code, count, "Reported by DICOM inspection/validation."))
    identifier_tag_count = max(
        dicom.patient_name_tag_present,
        dicom.patient_id_tag_present,
        dicom.birth_date_tag_present,
    )
    if identifier_tag_count:
        issues.append(QualityIssue(
            "WARNING", "DIRECT_IDENTIFIER_TAGS_PRESENT", identifier_tag_count,
            "Non-empty PatientName, PatientID, and/or PatientBirthDate tags were observed; values are redacted and files must remain access-controlled.",
        ))
    for image in image_inspections:
        if image.corrupted_count:
            issues.append(QualityIssue("ERROR", "CORRUPTED_BMP", image.corrupted_count,
                                       f"Unreadable bitmap files in {image.category}."))
        if image.empty_or_constant_count:
            issues.append(QualityIssue("WARNING", "CONSTANT_IMAGE_CANDIDATE", image.empty_or_constant_count,
                                       f"Constant images in {image.category}; semantic emptiness is unknown."))
    issues.append(QualityIssue("BLOCKER", "GROUND_TRUTH_SEMANTICS_UNKNOWN", 3,
                               "All three annotation categories lack verified semantics/provenance; not approved for training or evaluation."))
    issues.append(QualityIssue("BLOCKER", "DICOM_BMP_MAPPING_UNKNOWN", 1,
                               "Filename/dimension evidence alone cannot establish physical slice correspondence."))
    if correspondence.unique_stem_matches == 0:
        issues.append(QualityIssue("WARNING", "NO_UNIQUE_STEM_MATCHES", 1,
                                   "No unique exact-stem filename matches were found."))
    return tuple(issues)
