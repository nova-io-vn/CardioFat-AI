"""Synthetic integration checks for the shared Phase 4 client API contract."""

import base64
import hashlib
import io
import json
import zipfile

import numpy as np
import SimpleITK as sitk
from fastapi.testclient import TestClient
from pydicom.uid import generate_uid

from backend.app.main import create_app
from tests.fixtures.dicom_factory import write_slice


def _pack(bits: list[int]) -> str:
    data = np.packbits(np.asarray(bits, dtype=np.uint8), bitorder="little").tobytes()
    return base64.b64encode(data).decode("ascii")


def test_shared_api_mask_revision_geometry_baseline_and_export_round_trip(tmp_path):
    source = tmp_path / "synthetic-dicom"
    source.mkdir()
    study_uid, series_uid = generate_uid(), generate_uid()
    files = [write_slice(source / f"slice-{index}.dcm", study_uid=study_uid,
                         series_uid=series_uid, z=float(index)) for index in range(3)]
    source_hashes = [hashlib.sha256(path.read_bytes()).digest() for path in files]
    app = create_app(tmp_path / "local-storage")

    # Two independent HTTP clients model the Web and Desktop API consumers.
    with TestClient(app) as web_client, TestClient(app) as desktop_client:
        imported = web_client.post("/api/v1/studies/import", files=[
            ("files", (f"synthetic-{index}.dcm", path.read_bytes(), "application/dicom"))
            for index, path in enumerate(files)
        ])
        assert imported.status_code == 200
        series_id = imported.json()["series"][0]["id"]
        geometry = web_client.get(f"/api/v1/series/{series_id}/geometry").json()
        assert web_client.get(f"/api/v1/series/{series_id}/probe?x=1&y=1&z=1").json()["hu"] == -824

        roi = web_client.post(f"/api/v1/series/{series_id}/roi", json={}).json()
        roi_saved = web_client.put(f"/api/v1/roi/{roi['id']}", json={
            "expected_revision": 1,
            "slices": [{"z_index": 1, "packed_bits_base64": _pack([0, 0, 0, 1])}],
        })
        assert roi_saved.status_code == 200
        roi_from_desktop = desktop_client.get(
            f"/api/v1/roi/{roi['id']}/mask?slice_index=1"
        ).json()
        assert base64.b64decode(roi_from_desktop["packed_bits_base64"]) == b"\x08"
        assert roi_from_desktop["geometry"]["spacing_xyz_mm"] == geometry["spacing_xyz_mm"]
        assert roi_from_desktop["geometry"]["origin_lps_mm"] == geometry["origin_lps_mm"]
        assert roi_from_desktop["geometry"]["direction_lps"] == geometry["direction_lps"]

        desktop_roi = desktop_client.post(f"/api/v1/series/{series_id}/roi", json={}).json()
        desktop_roi_save = desktop_client.put(f"/api/v1/roi/{desktop_roi['id']}", json={
            "expected_revision": 1,
            "slices": [{"z_index": 2, "packed_bits_base64": _pack([1, 0, 0, 0])}],
        })
        assert desktop_roi_save.status_code == 200
        roi_from_web = web_client.get(
            f"/api/v1/roi/{desktop_roi['id']}/mask?slice_index=2"
        ).json()
        assert roi_from_web["revision"] == 2
        assert base64.b64decode(roi_from_web["packed_bits_base64"]) == b"\x01"

        baseline = desktop_client.post(f"/api/v1/series/{series_id}/segmentations", json={
            "roi_id": roi["id"], "lower_hu": -824, "upper_hu": -824,
        })
        assert baseline.status_code == 200
        segmentation_id = baseline.json()["id"]
        original = web_client.get(
            f"/api/v1/segmentations/{segmentation_id}/mask?slice_index=1&revision=1"
        ).json()
        assert base64.b64decode(original["packed_bits_base64"]) == b"\x08"

        edited = desktop_client.put(f"/api/v1/segmentations/{segmentation_id}/mask", json={
            "expected_revision": 1,
            "slices": [{"z_index": 1, "packed_bits_base64": _pack([0, 1, 0, 0])}],
        })
        assert edited.status_code == 200
        web_latest = web_client.get(
            f"/api/v1/segmentations/{segmentation_id}/mask?slice_index=1"
        ).json()
        assert web_latest["revision"] == 2
        assert base64.b64decode(web_latest["packed_bits_base64"]) == b"\x02"
        preserved = desktop_client.get(
            f"/api/v1/segmentations/{segmentation_id}/mask?slice_index=1&revision=1"
        ).json()
        assert base64.b64decode(preserved["packed_bits_base64"]) == b"\x08"
        history = web_client.get(
            f"/api/v1/segmentations/{segmentation_id}/history"
        ).json()["items"]
        assert [item["action"] for item in history] == [
            "CREATE_BASELINE", "SAVE_EDITED_REVISION", "SAVE_DRAFT",
        ]

        export = web_client.post("/api/v1/exports", json={
            "object_type": "segmentation", "object_id": segmentation_id, "include_mask": True,
        })
        assert export.status_code == 200
        archive_response = web_client.get(export.json()["download_url"])
        with zipfile.ZipFile(io.BytesIO(archive_response.content)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            mask_path = tmp_path / "round-trip-mask.mha"
            mask_path.write_bytes(archive.read("mask.mha"))
        round_trip = sitk.ReadImage(str(mask_path))
        assert list(round_trip.GetSize()) == geometry["dimensions_xyz"]
        assert list(round_trip.GetSpacing()) == geometry["spacing_xyz_mm"]
        assert list(round_trip.GetOrigin()) == geometry["origin_lps_mm"]
        assert list(round_trip.GetDirection()) == geometry["direction_lps"]
        assert manifest["clinical_status"] == "NOT_VALIDATED"
        assert manifest["patient_identifiers_included"] is False
        assert [hashlib.sha256(path.read_bytes()).digest() for path in files] == source_hashes
