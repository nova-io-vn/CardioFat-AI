"""Synthetic tests for preparation gates and geometry-preserving export."""

import hashlib
import inspect
import json
import zipfile
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import SimpleITK as sitk

from cardiofat.dataset.color_labels import (
    assemble_eat_mask,
    decode_channel_tints,
    decode_explicit_palette,
)
from cardiofat.training.handoff import (
    create_development_bundle,
    sha256_file,
    unpack_development_archive,
    verify_development_bundle,
)
from cardiofat.training.preparation import (
    TrainingCase,
    export_nnunet_dataset,
    validate_training_cases,
)


def case(case_id="case-a", patient="group-a", partition="training"):
    image = sitk.GetImageFromArray(np.arange(24, dtype=np.float32).reshape(2, 3, 4) - 100)
    image.SetSpacing((0.7, 0.8, 3))
    image.SetOrigin((13, -4, 19))
    image.SetDirection((0, -1, 0, 1, 0, 0, 0, 0, 1))
    mask = sitk.GetImageFromArray(np.ones((2, 3, 4), dtype=np.uint8))
    mask.CopyInformation(image)
    return TrainingCase(case_id, patient, partition, image, mask, "synthetic-protocol-1",
                        "synthetic-identity-grid", True, True, True, "RESCALE_APPLIED_ONCE_BY_PHASE1")


def test_decode_confirmed_color_convention():
    values = np.array([[[130, 0, 0], [0, 42, 0], [0, 0, 255], [0, 0, 0], [42, 42, 42]]], dtype=np.uint8)
    np.testing.assert_array_equal(decode_channel_tints(values), [[1, 2, 3, 0, 0]])
    values[0, 0] = (130, 42, 0)
    with pytest.raises(ValueError, match="mixed"):
        decode_channel_tints(values)


def test_explicit_palette_covers_mixed_colors_without_guessing():
    pixels = np.array([[[166, 0, 41]]], dtype=np.uint8)
    with pytest.raises(ValueError, match="Unknown palette"):
        decode_explicit_palette(pixels, {})
    assert decode_explicit_palette(pixels, {(166, 0, 41): 1}).item() == 1


def test_assembly_requires_complete_confirmed_mapping():
    image = case().hu_image
    with pytest.raises(ValueError, match="mapping"):
        assemble_eat_mask(image, {}, mapping_confirmed=False, mapping_evidence="")
    with pytest.raises(ValueError, match="Every source"):
        assemble_eat_mask(image, {0: np.ones((3, 4))}, mapping_confirmed=True, mapping_evidence="synthetic")
    mask = assemble_eat_mask(image, {z: np.ones((3, 4)) for z in range(2)},
                             mapping_confirmed=True, mapping_evidence="synthetic")
    assert mask.GetDirection() == image.GetDirection()
    assert mask.GetSpacing() == image.GetSpacing()


@pytest.mark.parametrize("changes", [
    {"permission_confirmed": False}, {"expert_review_confirmed": False},
    {"complete_annotation": False}, {"mapping_evidence": ""},
    {"protocol_version": "UNVERIFIED"}, {"hu_status": "UNKNOWN"},
    {"permission_confirmed": "false"},
])
def test_readiness_gate(changes, tmp_path):
    with pytest.raises(ValueError):
        export_nnunet_dataset([replace(case(), **changes)], tmp_path / "export")
    assert not (tmp_path / "export").exists()


def test_leakage_rejected_before_export(tmp_path):
    with pytest.raises(ValueError, match="leakage"):
        export_nnunet_dataset([case(), case("case-b", "group-a", "test")], tmp_path / "export")


def test_geometry_mismatch_rejected():
    value = case()
    value.mask.SetOrigin((0, 0, 0))
    with pytest.raises(ValueError, match="physical grid"):
        validate_training_cases([value])


def test_nnunet_export_readback_and_independent_test_labels(tmp_path):
    target = tmp_path / "Dataset501_CardioFat"
    export_nnunet_dataset([case(), case("case-b", "group-b", "validation"),
                          case("case-c", "group-c", "test")], target)
    assert json.loads((target / "dataset.json").read_text())["numTraining"] == 2
    assert not (target / "labelsTr/case-c.nii.gz").exists()
    assert (target / "referenceTs/case-c.nii.gz").is_file()
    splits = json.loads((target / "splits_final.json").read_text())
    assert splits == [{"train": ["case-a"], "val": ["case-b"]}]
    with pytest.raises(FileExistsError):
        export_nnunet_dataset([case()], target)


def test_explicit_ignore_label_is_preserved_and_not_a_volume_reference(tmp_path):
    value = case()
    value.mask.SetPixel(0, 0, 0, 2)
    with pytest.raises(ValueError, match="labels"):
        validate_training_cases([value])
    value = replace(value, ignore_label=2)
    export_nnunet_dataset([value], tmp_path / "partial")
    config = json.loads((tmp_path / "partial/dataset.json").read_text())
    assert config["labels"]["ignore"] == 2
    record = json.loads((tmp_path / "partial/provenance.json").read_text())["cases"][0]
    assert record["ignored_voxel_count"] == 1
    assert not record["full_volume_reference_eligible"]


def test_partial_annotation_bundle_excludes_holdout_and_detects_tampering(tmp_path):
    values = [replace(case(), ignore_label=2, complete_annotation=False),
              replace(case("case-b", "group-b", "validation"), ignore_label=2, complete_annotation=False),
              replace(case("case-c", "group-c", "test"), ignore_label=2, complete_annotation=False)]
    for value in values:
        value.mask.SetPixel(0, 0, 0, 2)
    dataset = tmp_path / "dataset"
    export_nnunet_dataset(values, dataset)
    bundle = tmp_path / "bundle"
    manifest = create_development_bundle(dataset, bundle)
    assert len(manifest["development_cases"]) == 2
    assert not (bundle / "imagesTs").exists() and not (bundle / "referenceTs").exists()
    assert not any("case-c" in name for name in manifest["files_sha256"])
    assert not manifest["development_cases"][0]["complete_annotation"]
    digest = sha256_file(bundle / "training_bundle_manifest.json")
    assert verify_development_bundle(bundle, digest)["independent_test_included"] is False
    archive = tmp_path / "transfer.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for source in bundle.rglob("*"):
            if source.is_file():
                z.write(source, source.relative_to(bundle).as_posix())
    restored = tmp_path / "restored"
    assert len(unpack_development_archive(archive, restored, sha256_file(archive), digest)["development_cases"]) == 2
    with pytest.raises(FileExistsError):
        unpack_development_archive(archive, restored, sha256_file(archive), digest)
    with pytest.raises(ValueError, match="size"):
        unpack_development_archive(archive, tmp_path / "too-large", sha256_file(archive), digest, max_bytes=1)
    with pytest.raises(ValueError, match="checksum"):
        unpack_development_archive(archive, tmp_path / "bad-hash", "0"*64, digest)
    (bundle / "accidental-extra.txt").write_text("SYNTHETIC-ONLY")
    with pytest.raises(ValueError, match="Unexpected"):
        verify_development_bundle(bundle, digest)
    with pytest.raises(ValueError, match="frozen"):
        verify_development_bundle(bundle, "0" * 64)
    with pytest.raises(FileExistsError):
        create_development_bundle(dataset, bundle)
    (dataset / "labelsTr/case-a.nii.gz").write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        create_development_bundle(dataset, tmp_path / "refused")
    assert not (tmp_path / "refused").exists()


def test_handoff_rejects_patient_leakage_in_provenance(tmp_path):
    dataset = tmp_path / "dataset"
    values = [replace(case(), ignore_label=2),
              replace(case("case-b", "group-b", "validation"), ignore_label=2),
              replace(case("case-c", "group-c", "test"), ignore_label=2)]
    export_nnunet_dataset(values, dataset)
    path = dataset / "provenance.json"
    data = json.loads(path.read_text())
    data["cases"][2]["patient_group"] = "group-a"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="leakage"):
        create_development_bundle(dataset, tmp_path / "refused")


def test_colab_notebook_compiles_and_uses_tested_bundle_verifier():
    path = Path(__file__).resolve().parents[1] / "notebooks/CARDIOFAT_COLAB_HANDOFF.ipynb"
    notebook = json.loads(path.read_text(encoding="utf-8"))
    code_cells = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
    for index, source in enumerate(code_cells):
        compile(source, f"colab-cell-{index}", "exec")
    source = "\n".join(code_cells)
    assert inspect.getsource(verify_development_bundle) in source
    assert "START_TRAINING = False" in source and "CLOUD_TRANSFER_AUTHORIZED = False" in source
    assert "TRAINING_BUDGET_CONFIRMED = False" in source
    assert "drive.mount" not in source and "extractall" not in source


@pytest.mark.parametrize("member", ["../escape", "C:/escape", "imagesTr\\escape"])
def test_colab_archive_rejects_unsafe_members_before_writing(tmp_path, member):
    payload = json.dumps({"files_sha256": {member: "0" * 64}}).encode()
    archive = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("training_bundle_manifest.json", payload)
        z.writestr(member, b"SYNTHETIC-ONLY")
    destination = tmp_path / "refused"
    with pytest.raises(ValueError, match="Unsafe|Unexpected"):
        unpack_development_archive(archive, destination, sha256_file(archive), hashlib.sha256(payload).hexdigest())
    assert not destination.exists()
