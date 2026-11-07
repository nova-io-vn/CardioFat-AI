from cardiofat.dataset.inventory import inventory_dataset


def test_directory_inventory_counts_extensions_sizes_and_empty_dirs(tmp_path):
    root = tmp_path / "datasets"
    category = root / "FatImages"
    (category / "untrusted-private-case-name").mkdir(parents=True)
    (category / "untrusted-private-case-name" / "one.bmp").write_bytes(b"abc")
    (category / "empty-dir").mkdir()
    result = inventory_dataset(root)
    item = next(c for c in result.categories if c.name == "FatImages")
    assert item.file_count == 1
    assert item.extension_counts == {".bmp": 1}
    assert item.total_bytes == 3
    assert item.subdirectory_count == 2
    assert item.empty_directory_count == 1
    assert "untrusted-private-case-name" not in repr(result)
    assert result.duplicate_hash_count is None


def test_duplicate_hashes_are_optional_and_detect_exact_duplicate_files(tmp_path):
    root = tmp_path / "dataset"
    folder = root / "FatImages"
    folder.mkdir(parents=True)
    (folder / "a.bmp").write_bytes(b"same bytes")
    (folder / "b.bmp").write_bytes(b"same bytes")
    result = inventory_dataset(root, hash_bmp_duplicates=True, hash_byte_limit=1024)
    assert all(hasattr(category, "file_count") for category in result.categories)
    assert result.duplicate_hash_count == 1
    assert "COMPLETED" in result.duplicate_hash_scan


def test_hashing_respects_io_budget(tmp_path):
    root = tmp_path / "dataset"
    folder = root / "FatImages"
    folder.mkdir(parents=True)
    (folder / "a.bmp").write_bytes(b"too large")
    result = inventory_dataset(root, hash_bmp_duplicates=True, hash_byte_limit=1)
    assert result.duplicate_hash_count is None
    assert "SKIPPED_BUDGET" in result.duplicate_hash_scan
