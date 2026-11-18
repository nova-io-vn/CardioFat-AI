"""Create a verified development-only local bundle; no network or model execution."""

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from cardiofat.annotations.models import validate_token


def sha256_file(path: Path) -> str:
    """Hash a local artifact without loading a full medical volume into memory."""
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def verify_development_bundle(root: Path, expected_manifest_sha256: str) -> dict:
    """Verify an allowlisted, hashed bundle before preprocessing, with no image decoding."""
    root = Path(root)
    manifest_path = root / "training_bundle_manifest.json"
    if sha256_file(manifest_path) != expected_manifest_sha256:
        raise ValueError("Bundle manifest does not match the frozen local revision")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["independent_test_included"] is not False:
        raise ValueError("Independent test data must not be included")
    expected_files = {"dataset.json", "splits_final.json"}
    for record in manifest["development_cases"]:
        case_id = record["case_id"]
        if not isinstance(case_id, str) or not case_id or any(c not in
                "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-" for c in case_id):
            raise ValueError("Unsafe case reference")
        if record["partition"] not in {"training", "validation"}:
            raise ValueError("Unexpected test record in development bundle")
        expected_files.update((f"imagesTr/{case_id}_0000.nii.gz", f"labelsTr/{case_id}.nii.gz"))
    if set(manifest["files_sha256"]) != expected_files:
        raise ValueError("Unexpected or missing files in bundle manifest")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if actual != expected_files | {"training_bundle_manifest.json"}:
        raise ValueError("Unexpected or missing bundle content")
    for name, checksum in manifest["files_sha256"].items():
        path = root / name
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or sha256_file(path) != checksum:
            raise ValueError("Bundle file checksum or location mismatch")
    return manifest


def unpack_development_archive(archive: Path, destination: Path, expected_archive_sha256: str,
                               expected_manifest_sha256: str, max_bytes: int = 2 * 1024**3) -> dict:
    """Restore a frozen bundle without extractall, traversal or overwrites."""
    archive, destination = Path(archive), Path(destination)
    if destination.exists():
        raise FileExistsError("Restore destination already exists")
    if sha256_file(archive) != expected_archive_sha256:
        raise ValueError("Transferred archive checksum mismatch")
    with zipfile.ZipFile(archive) as source:
        entries = source.infolist()
        names = [entry.filename for entry in entries]
        if len(names) != len(set(names)) or sum(entry.file_size for entry in entries) > max_bytes:
            raise ValueError("Duplicate entries or excessive uncompressed archive size")
        payload = source.read("training_bundle_manifest.json")
        if hashlib.sha256(payload).hexdigest() != expected_manifest_sha256:
            raise ValueError("Transferred manifest checksum mismatch")
        manifest = json.loads(payload)
        if set(names) != set(manifest["files_sha256"]) | {"training_bundle_manifest.json"}:
            raise ValueError("Unexpected archive content")
        for entry in entries:
            name = entry.filename
            if (entry.is_dir() or "\\" in name or ":" in name or ".." in name.split("/")
                    or name.startswith("/") or (entry.external_attr >> 16) & 0o170000 == 0o120000
                    or not (destination / name).resolve().is_relative_to(destination.resolve())):
                raise ValueError("Unsafe archive member path or file type")
        destination.mkdir(parents=True)
        for name in names:
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(name) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
    return verify_development_bundle(destination, expected_manifest_sha256)


def create_development_bundle(dataset: Path, destination: Path) -> dict:
    """Copy only approved train/validation artifacts, rejecting leakage and stale hashes.

    Destination must be a new private directory. Independent test images and labels
    are excluded. This local package is not an authorization for cloud transfer.
    """
    dataset, destination = Path(dataset), Path(destination)
    if destination.exists():
        raise FileExistsError("Bundle already exists; use a new revision")
    if destination.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError("Medical bundles must remain outside the repository")
    provenance = json.loads((dataset / "provenance.json").read_text(encoding="utf-8"))
    config = json.loads((dataset / "dataset.json").read_text(encoding="utf-8"))
    split = json.loads((dataset / "splits_final.json").read_text(encoding="utf-8"))
    if len(split) != 1 or set(split[0]) != {"train", "val"}:
        raise ValueError("One explicit fold-0 development split is required")
    groups, ids, development, files = {}, set(), [], []
    train, val = split[0]["train"], split[0]["val"]
    if not train or not val or len(set(train + val)) != len(train + val):
        raise ValueError("Development split must be nonempty, unique and disjoint")
    for record in provenance["cases"]:
        case_id = validate_token(record["case_id"], "case_id")
        group = validate_token(record["patient_group"], "patient_group")
        partition = record["partition"]
        if case_id in ids or partition not in {"training", "validation", "test"}:
            raise ValueError("Invalid case identity or partition")
        ids.add(case_id)
        if groups.setdefault(group, partition) != partition:
            raise ValueError("Patient-level leakage detected")
        if partition == "test":
            if case_id in train + val:
                raise ValueError("Independent test case entered development split")
            continue
        if case_id not in (train if partition == "training" else val):
            raise ValueError("Provenance and development split disagree")
        development.append(record)
        for relative, key in ((f"imagesTr/{case_id}_0000.nii.gz", "image_sha256"),
                              (f"labelsTr/{case_id}.nii.gz", "mask_sha256")):
            path = dataset / relative
            if path.is_symlink() or sha256_file(path) != record[key]:
                raise ValueError("Exported input checksum mismatch or symlink")
            files.append(relative)
    if {r["case_id"] for r in development} != set(train + val) or config["numTraining"] != len(development):
        raise ValueError("Dataset size and split disagree")
    if config["labels"] != {"background": 0, "EAT": 1, "ignore": 2}:
        raise ValueError("This handoff requires the explicit partial-label policy")
    files += ["dataset.json", "splits_final.json"]
    destination.mkdir(parents=True)
    checksums = {}
    for relative in files:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(dataset / relative, target)
        checksums[relative] = sha256_file(target)
        if checksums[relative] != sha256_file(dataset / relative):
            raise ValueError("Bundle copy checksum mismatch; incomplete bundle")
    manifest = {"format": "cardiofat-development-bundle-v1", "files_sha256": checksums,
                "development_cases": development, "independent_test_included": False,
                "source_provenance_sha256": sha256_file(dataset / "provenance.json"),
                "cloud_transfer_status": "NOT_AUTHORIZED_BY_BUNDLE_CREATION",
                "clinical_status": "NOT_VALIDATED"}
    (destination / "training_bundle_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    verify_development_bundle(destination, sha256_file(destination / "training_bundle_manifest.json"))
    return manifest
