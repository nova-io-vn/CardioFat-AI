"""Markdown rendering for anonymized Phase 2 inspection reports."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date


def _table(headers: list[str], rows: list[list[object]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out.extend("| " + " | ".join(str(cell).replace("|", "\\|") for cell in row) + " |" for row in rows)
    return "\n".join(out)


def _fmt_counts(counts) -> str:
    if isinstance(counts, Mapping):
        counts = counts.items()
    return ", ".join(f"`{key}`: {value}" for key, value in counts) if counts else "None observed"


def render_inventory(inventory) -> str:
    rows = [[c.name, c.file_count, f"{c.total_bytes:,}", c.subdirectory_count,
             c.empty_directory_count, c.size_min_bytes, c.size_max_bytes,
             _fmt_counts(c.extension_counts), _fmt_counts(c.extension_bytes), c.unexpected_file_count]
            for c in inventory.categories]
    aliases = "\n".join(f"- {c.name}: {', '.join(c.directory_aliases) or 'none'}"
                        for c in inventory.categories)
    return f"""# Dataset inventory

Generated: {date.today().isoformat()}  
Dataset root: `{inventory.root_label}` (relative label; no absolute path recorded)  
Operation: read-only

## Category inventory

{_table(['Category','Files','Total bytes','Subdirectories','Empty dirs','Min file bytes','Max file bytes','Counts by extension','Bytes by extension','Unexpected files'], rows)}

Missing expected categories: {', '.join(inventory.missing_categories) or 'None'}.

## Subdirectory names

Subdirectory names were considered potentially identifying and are represented by aliases. Alias mappings were not written to disk.

{aliases}

## Duplicate content scan

{inventory.duplicate_hash_scan}. Repeated SHA-256 digests by category combination: {_fmt_counts(inventory.duplicate_hash_category_patterns)}. DICOM content was not hashed.
"""


def render_dicom(inspection) -> str:
    return f"""# DICOM inspection

Generated: {date.today().isoformat()}  
Source category: `Dicom-Originals`  
Inspection: metadata and pixel decoding only; identifiers and UID values are omitted.

## Aggregate counts

{_table(['Measure','Count'], [
    ['DICOM-extension candidates', inspection.candidate_files],
    ['Readable headers', inspection.readable_headers],
    ['Pixel-decodable instances', inspection.pixel_decodable_files],
    ['Unreadable headers', inspection.unreadable_files],
    ['Studies (unique Study UID count)', inspection.studies],
    ['Series (unique Study/Series UID pairs)', inspection.series],
    ['Instances grouped into valid-UID series', inspection.grouped_instances],
    ['Readable instances excluded from series grouping', inspection.excluded_from_series_grouping],
    ['Duplicate valid SOP Instance UIDs', inspection.duplicate_sop_instances],
    ['Files with slope and intercept', inspection.hu_available_files],
    ['Series passing Phase 1 geometry validation', inspection.geometry_valid_series],
    ['Series with validation errors', inspection.geometry_invalid_series],
    ['Distinct orientations', inspection.orientation_count],
])}

## Technical distributions

- Modality: {_fmt_counts(inspection.modality_counts)}
- Dimensions: {_fmt_counts(inspection.dimensions)}
- Pixel spacing (row x column, mm): {_fmt_counts(inspection.pixel_spacing_values)}
- Inter-slice position spacing (mm): {_fmt_counts(inspection.slice_spacing_values)}
- Rescale slope values: {_fmt_counts(inspection.slope_values)}
- Rescale intercept values: {_fmt_counts(inspection.intercept_values)}
- Validation/inspection issue counts: {_fmt_counts(inspection.issue_counts)}

## Privacy risk indicator

Non-empty PatientName tag count: **{inspection.patient_name_tag_present}**; PatientID tag count: **{inspection.patient_id_tag_present}**; PatientBirthDate tag count: **{inspection.birth_date_tag_present}**. Values were not retained or reported. Any non-zero count means the source files contain direct identifier fields and must remain access-controlled.

`Studies` and `Series` count syntactically valid UID groups. Instances with malformed required UIDs are readable files but excluded from grouping; geometry validation applies only to grouped instances. The Phase 1 validator identifies irregular and duplicate slice spacing. A dataset-level summary cannot establish that every series is a complete, cardiac, or EAT-suitable study.
"""


def render_images(inspections) -> str:
    rows = []
    for item in inspections:
        rows.append([item.category, item.file_count, item.readable_count, item.corrupted_count,
                     item.empty_or_constant_count, _fmt_counts(item.dimensions), _fmt_counts(item.modes),
                     _fmt_counts(item.bit_depths), item.value_min, item.value_max,
                     item.unique_value_count_max, _fmt_counts(item.appearance_counts),
                     item.unexpected_file_count])
    values = "\n".join(
        f"### {item.category}\n\n- Common raw pixel values/colors (bounded top 32): {_fmt_counts(item.common_pixel_values)}"
        for item in inspections
    )
    return f"""# BMP image inspection

Generated: {date.today().isoformat()}  
Pixel statistics are descriptive. They do not establish label semantics or HU values.

{_table(['Category','BMP files','Readable','Corrupted','Constant candidates','Dimensions (top 20)','Modes','BMP bit depths','Min raw value','Max raw value','Max unique values/file','Appearance counts','Unexpected files'], rows)}

{values}

Binary-like, multiclass-like, and constant classifications are based only on observed encoding/pixel cardinality. Palette-indexed images may encode multiple display colors despite few raw indices. Constant images are only potential empty-mask candidates until background semantics are verified.
"""


def render_ground_truth(findings, correspondences) -> str:
    rows = [[f.category, f.verification_status, f.observed_representation,
             f.semantic_interpretation, f.training_eligibility, f.evaluation_eligibility]
            for f in findings]
    correspondence_rows = [[name, result.dicom_files, result.bmp_files, result.unique_stem_matches,
                            result.ambiguous_stem_matches, result.dimension_matches,
                            result.exact_pixel_matches, result.confidence]
                           for name, result in correspondences]
    return f"""# Ground Truth analysis and correspondence

Generated: {date.today().isoformat()}

## Ground Truth categories

{_table(['Category','Status','Observed representation','Semantic interpretation','Training use','Evaluation use'], rows)}

No local source reviewed in this inspection establishes annotation provenance, anatomical target, label mapping, HU threshold method, or expert review. Therefore semantic status remains `UNKNOWN` for all categories, regardless of pixel appearance.

## DICOM/BMP file-level evidence

{_table(['BMP category','DICOM files','BMP files','Unique stem pairs','Ambiguous stem pairs','Dimension matches within unique stem pairs','Exact raw pixel matches','Confidence'], correspondence_rows)}

Exact stem, matching dimensions, or exact pixel values are only file-level clues. They do not establish patient/study identity, physical slice ordering, or image-mask spatial alignment. Overall DICOM/BMP physical correspondence remains `UNKNOWN`.
"""


def render_quality(issues) -> str:
    rows = [[issue.severity, issue.code, issue.count, issue.description] for issue in issues]
    return f"""# Data quality report

Generated: {date.today().isoformat()}  
Original files were inspected read-only. No repair or normalization was performed.

{_table(['Severity','Issue','Count','Finding'], rows)}

`BLOCKER` findings describe use restrictions: unverified annotation semantics and unverified physical DICOM/BMP correspondence block supervised training and independent benchmark use. File-level WARNINGS/ERRORS require review; no case was silently repaired or removed from the report.
"""


def render_summary(root_label, inventory, dicom, images, findings, correspondences, issues) -> str:
    gt_status = ", ".join(f"{f.category}: {f.verification_status}" for f in findings)
    return f"""# Phase 2 summary

**Phase:** 2 — Dataset and Ground Truth Inspection  
**Status:** Inspection complete; training/evaluation eligibility not established  
**Dataset root:** `{root_label}`  
**Generated:** {date.today().isoformat()}

## Verified counts and observations

- DICOM extension candidates: {dicom.candidate_files}; readable headers: {dicom.readable_headers}; pixel-decodable: {dicom.pixel_decodable_files}.
- Valid UID groups: {dicom.studies} studies and {dicom.series} Study/Series pairs; instances grouped: {dicom.grouped_instances}; readable instances excluded from grouping: {dicom.excluded_from_series_grouping}; duplicate SOP instances: {dicom.duplicate_sop_instances}.
- BMP inventory: {sum(i.file_count for i in images)} across {len(images)} inspected categories; readable: {sum(i.readable_count for i in images)}; corrupted: {sum(i.corrupted_count for i in images)}.
- Ground Truth semantic statuses: {gt_status}.
- DICOM/BMP physical correspondence: `UNKNOWN` for all categories.
- Potential direct-identifier fields were counted without recording values; see DICOM inspection report.

## Eligibility

- **Training:** Not approved. Annotation provenance/semantics and image-mask physical alignment are unverified.
- **Independent evaluation:** Not approved. Ground Truth reference eligibility and DICOM correspondence are unverified.
- **Technical file inspection:** Completed read-only; results do not imply clinical validation.

## Open questions requiring expert/source confirmation

1. What anatomical structures/classes each annotation category represents and whether categories differ by HU range or another workflow.
2. Annotation provenance: manual, semi-automatic, threshold-derived, or mixed; reviewer and quality-control status.
3. A verified mapping from each BMP to its DICOM study, series, and physical slice position.
4. Dataset license, permitted research use, and any data-access authorization conditions.
5. Whether each DICOM series is complete, cardiac, and appropriate for the intended task.

## Quality findings

Total aggregated QC findings: {len(issues)}. See `DATA_QUALITY_REPORT.md` for severity and counts.
"""
