"""Privacy-conscious, read-only directory inventory utilities."""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

EXPECTED_CATEGORIES = {
    "Dicom-Originals": {".dcm", ".dicom", ".ima"},
    "FatImages": {".bmp"},
    "GroundTruth-CombinedRange": {".bmp"},
    "GroundTruth-HigherRange": {".bmp"},
    "GroundTruth-FatRange": {".bmp"},
}


@dataclass(frozen=True)
class CategoryInventory:
    name: str
    file_count: int
    total_bytes: int
    extension_counts: dict[str, int]
    extension_bytes: dict[str, int]
    size_min_bytes: int | None
    size_max_bytes: int | None
    empty_directory_count: int
    subdirectory_count: int
    unexpected_file_count: int
    directory_aliases: tuple[str, ...]


@dataclass(frozen=True)
class DatasetInventory:
    root_label: str
    categories: tuple[CategoryInventory, ...]
    missing_categories: tuple[str, ...]
    duplicate_hash_count: int | None
    duplicate_hash_group_count: int | None
    duplicate_hash_category_patterns: tuple[tuple[str, int], ...]
    duplicate_hash_scan: str


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inventory_dataset(
    root: str | Path,
    *,
    hash_bmp_duplicates: bool = False,
    hash_byte_limit: int = 512 * 1024 * 1024,
) -> DatasetInventory:
    """Inventory dataset categories without returning raw child paths/names.

    Optional hashing is limited to BMP files and refuses a scan whose eligible
    bytes exceed ``hash_byte_limit``. DICOM content is never hashed here.
    """
    base = Path(root)
    if not base.is_dir():
        raise NotADirectoryError("Dataset root does not exist or is not a directory")
    categories: list[CategoryInventory] = []
    missing: list[str] = []
    bmp_paths: list[tuple[str, Path]] = []
    alias_index = 0
    for name, expected_extensions in EXPECTED_CATEGORIES.items():
        folder = base / name
        if not folder.is_dir():
            missing.append(name)
            continue
        files = sorted(p for p in folder.rglob("*") if p.is_file())
        dirs = sorted((p for p in folder.rglob("*") if p.is_dir()), key=lambda p: str(p).casefold())
        all_dirs = [folder, *dirs]
        ext_counts: Counter[str] = Counter()
        ext_bytes: Counter[str] = Counter()
        sizes: list[int] = []
        unexpected = 0
        for path in files:
            suffix = path.suffix.lower() or "<none>"
            size = path.stat().st_size
            ext_counts[suffix] += 1
            ext_bytes[suffix] += size
            sizes.append(size)
            if suffix not in expected_extensions:
                unexpected += 1
            if suffix == ".bmp":
                bmp_paths.append((name, path))
        empty_count = sum(not any(p.iterdir()) for p in all_dirs)
        aliases = []
        for _ in dirs:
            alias_index += 1
            aliases.append(f"SUBDIR_{alias_index:04d}")
        categories.append(CategoryInventory(
            name=name,
            file_count=len(files),
            total_bytes=sum(sizes),
            extension_counts=dict(sorted(ext_counts.items())),
            extension_bytes=dict(sorted(ext_bytes.items())),
            size_min_bytes=min(sizes) if sizes else None,
            size_max_bytes=max(sizes) if sizes else None,
            empty_directory_count=empty_count,
            subdirectory_count=len(dirs),
            unexpected_file_count=unexpected,
            directory_aliases=tuple(aliases),
        ))

    duplicate_hash_count: int | None = None
    duplicate_hash_group_count: int | None = None
    duplicate_patterns: Counter[str] = Counter()
    if not hash_bmp_duplicates:
        hash_status = "NOT_RUN (BMP SHA-256 scan not requested; DICOM is not hashed)"
    else:
        eligible_bytes = sum(p.stat().st_size for _, p in bmp_paths)
        if eligible_bytes > hash_byte_limit:
            hash_status = f"SKIPPED_BUDGET (eligible BMP bytes {eligible_bytes} exceed configured limit)"
        else:
            by_digest: dict[str, list[str]] = defaultdict(list)
            for category, path in bmp_paths:
                by_digest[_sha256(path)].append(category)
            duplicate_groups = [category_names for category_names in by_digest.values() if len(category_names) > 1]
            duplicate_hash_count = sum(len(category_names) - 1 for category_names in duplicate_groups)
            duplicate_hash_group_count = len(duplicate_groups)
            for category_names in duplicate_groups:
                duplicate_patterns[" + ".join(sorted(set(category_names)))] += 1
            hash_status = (f"COMPLETED ({len(bmp_paths)} BMP files; duplicate copies {duplicate_hash_count}; "
                           f"duplicate hash groups {duplicate_hash_group_count})")
    return DatasetInventory(
        root_label=(base.name + "/") if base.name.casefold() in {"dataset", "datasets"} else "dataset_root/",
        categories=tuple(categories),
        missing_categories=tuple(missing),
        duplicate_hash_count=duplicate_hash_count,
        duplicate_hash_group_count=duplicate_hash_group_count,
        duplicate_hash_category_patterns=tuple(sorted(duplicate_patterns.items())),
        duplicate_hash_scan=hash_status,
    )
