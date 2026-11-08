# Notebook-cell template: named inputs come from preceding authorized cells, not a standalone CLI.
# Authorized Colab-only source fix, regression test and dataset restore.
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from importlib import metadata
from pathlib import Path

PINNED_NNUNET_COMMIT = "4d545737e61fffe3399bcca83501e853b8cdec1a"
direct = json.loads(metadata.distribution("nnunetv2").read_text("direct_url.json") or "{}")
if direct.get("vcs_info", {}).get("commit_id") != PINNED_NNUNET_COMMIT:
    subprocess.run([sys.executable,"-m","pip","install","--no-deps","--force-reinstall","git+https://github.com/MIC-DKFZ/nnUNet.git@"+PINNED_NNUNET_COMMIT],check=True)
from packaging.requirements import Requirement

missing=[]
for text in metadata.requires("nnunetv2"):
    req=Requirement(text)
    if req.marker and not req.marker.evaluate():
        continue
    try:
        installed=metadata.version(req.name)
    except metadata.PackageNotFoundError:
        installed=None
    if installed is None or (req.specifier and installed not in req.specifier):
        missing.append(str(req))
if missing:
    subprocess.run([sys.executable,"-m","pip","install",*missing],check=True)
assert json.loads(metadata.distribution("nnunetv2").read_text("direct_url.json"))["vcs_info"]["commit_id"]==PINNED_NNUNET_COMMIT
check = "import numpy as np; from nnunetv2.experiment_planning.dataset_fingerprint.fingerprint_extractor import DatasetFingerprintExtractor as D; s=np.array([[[[1,2]]]],dtype=np.uint8); x=np.array([[[[-100.,999.]]]],dtype=np.float32); a,_=D.collect_foreground_intensities(s,x,num_samples=16,ignore_label=2); assert np.all(np.asarray(a[0])==-100.); print('IGNORE_HU_REGRESSION_PASSED')"
subprocess.run([sys.executable,"-c",check],check=True)
CLOUD_TRANSFER_AUTHORIZED=True
CLOUD_DESTINATION_REFERENCE="owner-approved-current-colab-runtime-20261107"
SOURCE_BUNDLE=Path("/content/APPROVED_TRANSFER/Dataset502_CardioFatPartialV2")
EXPECTED_MANIFEST_SHA256='05b1c51df9e837e372abbe9485ac034a3273cf164671057daaf8c906c11eaca0'
EXPECTED_ARCHIVE_SHA256='2d583d3ab6f5d54e69940031abdd90b52776622fe88b0b6c3689508baf781772'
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

if SOURCE_BUNDLE.exists():
    bundle_manifest=verify_development_bundle(SOURCE_BUNDLE,EXPECTED_MANIFEST_SHA256)
else:
    bundle_manifest=unpack_development_archive(Path("/content/Dataset502_Development8.zip"),SOURCE_BUNDLE,EXPECTED_ARCHIVE_SHA256,EXPECTED_MANIFEST_SHA256)
assert len(bundle_manifest["development_cases"])==8
print("VERIFIED: official source fix; ignore/HU regression; archive and bundle hashes; 8 development cases; no holdout")
