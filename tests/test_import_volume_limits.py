"""Resource-limit regressions; all DICOM inputs are synthetic."""

from contextlib import ExitStack

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydicom.uid import generate_uid

from backend.app.main import create_app
from cardiofat.inference.registry import ModelRegistry
from tests.fixtures.dicom_factory import write_slice


def test_import_188_full_resolution_slices_and_preserve_hu_geometry(tmp_path):
    """Reproduce the 49.3M-voxel case rejected by the former 25M default."""
    source = tmp_path / "synthetic"
    source.mkdir()
    study, series = generate_uid(), generate_uid()
    paths = [write_slice(source / f"reverse-{187-z:03d}", study_uid=study, series_uid=series,
                         z=z * 1.25, pixels=np.full((512, 512), z, dtype=np.int16))
             for z in range(188)]
    app = create_app(tmp_path / "storage", model_registry=ModelRegistry(tmp_path / "weights"))
    with TestClient(app) as client, ExitStack() as stack:
        response = client.post("/api/v1/studies/import", files=[
            ("files", ("instance", stack.enter_context(path.open("rb")), "application/dicom"))
            for path in paths
        ])
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["valid_file_count"] == 188
        assert result["rejected_file_count"] == 0
        assert result["valid_series_count"] == 1
        identifier = result["series"][0]["id"]
        geometry = client.get(f"/api/v1/series/{identifier}/geometry").json()
        assert geometry["dimensions_xyz"] == [512, 512, 188]
        assert geometry["spacing_xyz_mm"] == pytest.approx([.7, .8, 1.25])
        for z in (0, 187):
            probe = client.get(f"/api/v1/series/{identifier}/probe?x=0&y=0&z={z}").json()
            assert probe["hu"] == z - 1024
            assert probe["physical_lps_mm"] == pytest.approx([0, 0, z * 1.25])


def test_configured_limit_returns_resource_error_without_creating_volume(tmp_path):
    study, series = generate_uid(), generate_uid()
    paths = [write_slice(tmp_path / f"slice-{z}", study_uid=study, series_uid=series, z=z)
             for z in range(3)]
    app = create_app(tmp_path / "storage", max_volume_voxels=11,
                     model_registry=ModelRegistry(tmp_path / "weights"))
    with TestClient(app) as client:
        response = client.post("/api/v1/studies/import", files=[
            ("files", ("instance", path.read_bytes(), "application/dicom")) for path in paths
        ])
        assert response.status_code == 413
        details = response.json()["details"]
        assert details["issue_counts"] == {"VOLUME_SIZE_LIMIT": 1}
        assert details["series_results"][0]["volume_voxel_count"] == 12
        assert details["series_results"][0]["max_volume_voxels"] == 11
        assert client.get("/api/v1/studies").json()["items"] == []
        assert not list((tmp_path / "storage").rglob("*.mha"))


def test_mixed_series_preserves_valid_series_and_reports_oversized_series(tmp_path):
    study = generate_uid()
    paths = []
    for group, count in enumerate((3, 4)):
        series = generate_uid()
        paths.extend(write_slice(tmp_path / f"group-{group}-{z}", study_uid=study,
                                 series_uid=series, z=z) for z in range(count))
    app = create_app(tmp_path / "storage", max_volume_voxels=12,
                     model_registry=ModelRegistry(tmp_path / "weights"))
    with TestClient(app) as client:
        response = client.post("/api/v1/studies/import", files=[
            ("files", ("instance", path.read_bytes(), "application/dicom")) for path in paths
        ])
        assert response.status_code == 200
        data = response.json()
        assert data["valid_file_count"] == 3
        assert data["rejected_file_count"] == 4
        assert data["valid_series_count"] == 1
        assert data["issue_counts"] == {"VOLUME_SIZE_LIMIT": 1}


@pytest.mark.parametrize("limit", [0, -1])
def test_nonpositive_volume_limit_is_rejected(tmp_path, limit):
    with pytest.raises(ValueError, match="positive"):
        create_app(tmp_path / "storage", max_volume_voxels=limit)
