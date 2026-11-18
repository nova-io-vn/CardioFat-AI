import base64
import json
import zipfile
from io import BytesIO

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image
from pydicom import dcmread
from pydicom.uid import generate_uid

from backend.app.main import create_app
from tests.fixtures.dicom_factory import write_slice


def make_dicom_series(directory, *, add_synthetic_patient_tags=False):
    study_uid, series_uid = generate_uid(), generate_uid()
    files = []
    for z in range(3):
        path = write_slice(directory / f"instance-{z}.dcm", study_uid=study_uid,
                           series_uid=series_uid, z=float(z))
        if add_synthetic_patient_tags:
            dataset = dcmread(path)
            dataset.PatientName = "SYNTHETIC^TEST_ONLY"
            dataset.PatientID = "SYNTHETIC-ID-NOT-REAL"
            dataset.PatientBirthDate = "20000101"
            dataset.save_as(path, enforce_file_format=True)
        files.append(path)
    return files


def bits64(values):
    return base64.b64encode(np.packbits(np.asarray(values, dtype=np.uint8), bitorder="little").tobytes()).decode()


def test_api_dicom_view_roi_revision_baseline_review_and_export(tmp_path, caplog):
    source = tmp_path / "synthetic"
    source.mkdir()
    files = make_dicom_series(source, add_synthetic_patient_tags=True)
    app = create_app(tmp_path / "storage")
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.headers.get("x-request-id")
        assert health.headers.get("content-security-policy")
        web = client.get("/")
        app_script = client.get("/assets/app.js")
        assert web.status_code == app_script.status_code == 200
        assert 'id="viewer"' in web.text
        assert "loopback backend" in app_script.text

        upload = client.post("/api/v1/studies/import", files=[
            ("files", (f"../../SYNTHETIC_{index}.dcm", path.read_bytes(), "application/dicom"))
            for index, path in enumerate(files)
        ])
        assert upload.status_code == 200, upload.text
        payload = upload.json()
        assert len(payload["series"]) == 1
        assert payload["issue_counts"] == {}
        response_text = upload.text
        for synthetic_identifier in ("SYNTHETIC^TEST_ONLY", "SYNTHETIC-ID-NOT-REAL", "20000101"):
            assert synthetic_identifier not in response_text
            assert synthetic_identifier not in caplog.text

        study_id = payload["studies"][0]["id"]
        series_id = payload["series"][0]["id"]
        assert client.get(f"/api/v1/studies/{study_id}").status_code == 200
        series_list = client.get(f"/api/v1/studies/{study_id}/series").json()["items"]
        assert len(series_list) == 1
        assert "volume_file" not in client.get(f"/api/v1/series/{series_id}").json()
        geometry = client.get(f"/api/v1/series/{series_id}/geometry").json()
        assert geometry["dimensions_xyz"] == [2, 2, 3]
        assert geometry["hu_status"] == "RESCALE_APPLIED_ONCE_BY_PHASE1"
        slice_response = client.get(f"/api/v1/series/{series_id}/slices/0?window_level=-824&window_width=100")
        assert slice_response.status_code == 200
        assert Image.open(BytesIO(slice_response.content)).size == (2, 2)
        probe = client.get(f"/api/v1/series/{series_id}/probe?x=1&y=1&z=0").json()
        assert probe["hu"] == -824
        assert probe["physical_lps_mm"] == [0.7, 0.8, 0.0]

        empty_roi = client.post(f"/api/v1/series/{series_id}/roi", json={}).json()
        roi_id = empty_roi["id"]
        assert empty_roi["expert_status"] == "UNVERIFIED"
        listed_rois = client.get(f"/api/v1/series/{series_id}/rois").json()["items"]
        assert [item["id"] for item in listed_rois] == [roi_id]
        assert "mask_file" not in listed_rois[0]
        invalid = client.post(f"/api/v1/series/{series_id}/segmentations", json={
            "roi_id": roi_id, "lower_hu": -824, "upper_hu": -824,
        })
        assert invalid.status_code == 422
        bad_dimensions = client.put(f"/api/v1/roi/{roi_id}", json={
            "expected_revision": 1,
            "slices": [{"z_index": 0, "packed_bits_base64": base64.b64encode(b"\x10").decode()}],
        })
        assert bad_dimensions.status_code == 422

        updated_roi = client.put(f"/api/v1/roi/{roi_id}", json={
            "expected_revision": 1,
            "slices": [{"z_index": 0, "packed_bits_base64": bits64([0, 0, 0, 1])}],
        })
        assert updated_roi.status_code == 200
        assert updated_roi.json()["revision"] == 2
        assert client.get(f"/api/v1/roi/{roi_id}?revision=1").json()["revision"] == 1
        stale = client.put(f"/api/v1/roi/{roi_id}", json={
            "expected_revision": 1,
            "slices": [{"z_index": 0, "packed_bits_base64": bits64([0, 0, 0, 1])}],
        })
        assert stale.status_code == 409

        segmentation = client.post(f"/api/v1/series/{series_id}/segmentations", json={
            "roi_id": roi_id, "lower_hu": -824, "upper_hu": -824,
        })
        assert segmentation.status_code == 200, segmentation.text
        seg = segmentation.json()
        assert seg["status"] == "EXPERIMENTAL"
        assert seg["voxel_count"] == 1
        assert seg["volume_ml"] == 0.00056
        listed_segmentations = client.get(f"/api/v1/series/{series_id}/segmentations").json()["items"]
        assert [item["id"] for item in listed_segmentations] == [seg["id"]]
        assert "mask_file" not in listed_segmentations[0]
        original_bits = client.get(f"/api/v1/segmentations/{seg['id']}/mask?slice_index=0").json()
        assert base64.b64decode(original_bits["packed_bits_base64"]) == b"\x08"

        in_review = client.post("/api/v1/reviews", json={
            "object_type": "segmentation", "object_id": seg["id"], "action": "BEGIN_REVIEW",
        })
        assert in_review.status_code == 200
        assert in_review.json()["workflow_status"] == "IN_REVIEW"
        accepted = client.post("/api/v1/reviews", json={
            "object_type": "segmentation", "object_id": seg["id"], "action": "ACCEPT",
        })
        assert accepted.status_code == 200
        assert accepted.json()["workflow_status"] == "ACCEPTED_FOR_WORKFLOW"
        assert accepted.json()["expert_status"] == "UNVERIFIED"
        assert accepted.json()["clinical_status"] == "NOT_VALIDATED"
        edited = client.put(f"/api/v1/segmentations/{seg['id']}/mask", json={
            "expected_revision": 1,
            "slices": [{"z_index": 0, "packed_bits_base64": bits64([0, 0, 0, 0])}],
        })
        assert edited.status_code == 200
        assert edited.json()["revision"] == 2
        assert edited.json()["is_original"] is False
        original_again = client.get(f"/api/v1/segmentations/{seg['id']}/mask?slice_index=0&revision=1").json()
        assert base64.b64decode(original_again["packed_bits_base64"]) == b"\x08"
        latest = client.get(f"/api/v1/segmentations/{seg['id']}/mask?slice_index=0").json()
        assert base64.b64decode(latest["packed_bits_base64"]) == b"\x00"

        reviews = client.get(f"/api/v1/series/{series_id}/reviews").json()["items"]
        assert len(reviews) == 4
        assert reviews[-1]["workflow_status"] == "DRAFT"
        assert client.get(f"/api/v1/segmentations/{seg['id']}/history").json()["items"]
        export = client.post("/api/v1/exports", json={
            "object_type": "segmentation", "object_id": seg["id"], "include_mask": True,
        })
        assert export.status_code == 200
        download = client.get(export.json()["download_url"])
        with zipfile.ZipFile(BytesIO(download.content)) as archive:
            assert set(archive.namelist()) == {"mask.mha", "manifest.json"}
            manifest = json.loads(archive.read("manifest.json"))
            assert manifest["algorithm_configuration"]["lower_hu"] == -824.0
            assert manifest["clinical_status"] == "NOT_VALIDATED"
            assert manifest["patient_identifiers_included"] is False
            for synthetic_identifier in ("SYNTHETIC^TEST_ONLY", "SYNTHETIC-ID-NOT-REAL", "20000101"):
                assert synthetic_identifier not in archive.read("manifest.json").decode()
        assert client.get("/api/docs").status_code == 200
        assert client.get("/api/openapi.json").status_code == 200


def test_api_rejects_invalid_files_upload_limit_cross_origin_and_bad_hosts(tmp_path):
    source = tmp_path / "synthetic"
    source.mkdir()
    valid_file = make_dicom_series(source)[0]
    app = create_app(tmp_path / "storage", max_upload_bytes=100, max_upload_files=2)
    with TestClient(app) as client:
        invalid = client.post("/api/v1/studies/import", files={
            "files": ("invalid.dcm", b"not a dicom", "application/dicom")
        })
        assert invalid.status_code == 422
        assert "not a dicom" not in invalid.text
        unsupported = client.post("/api/v1/studies/import", files={
            "files": ("payload.txt", b"x", "text/plain")
        })
        assert unsupported.status_code == 422
        assert unsupported.json()["details"]["rejected_file_count"] == 1
        oversized = client.post("/api/v1/studies/import", files={
            "files": ("large.dcm", valid_file.read_bytes(), "application/dicom")
        })
        assert oversized.status_code == 413
        traversal = client.get("/api/v1/series/%2E%2E%2F%2E%2E%2Foutside")
        assert traversal.status_code in {400, 404, 405}
        cross_origin = client.post("/api/v1/series/abc/roi", json={},
                                  headers={"Origin": "https://evil.example"})
        assert cross_origin.status_code == 403
        bad_host = client.get("/api/v1/health", headers={"Host": "evil.example"})
        assert bad_host.status_code == 400
        assert not (tmp_path / "outside").exists()

    remote_app = create_app(tmp_path / "remote-storage")
    with TestClient(remote_app, client=("192.0.2.5", 12345)) as remote_client:
        spoofed_local_host = remote_client.get("/api/v1/health", headers={"Host": "localhost"})
        assert spoofed_local_host.status_code == 400
        assert spoofed_local_host.json()["error"] == "Loopback client required"


def test_invalid_request_does_not_echo_supplied_patient_like_value(tmp_path):
    app = create_app(tmp_path / "storage")
    with TestClient(app) as client:
        response = client.post("/api/v1/reviews", json={
            "object_type": "roi", "object_id": "secret-person-name", "action": "ACCEPT",
            "extra": "SYNTHETIC-PHI-SHOULD-NOT-ECHO",
        })
        assert response.status_code == 422
        assert "SYNTHETIC-PHI-SHOULD-NOT-ECHO" not in response.text


def test_folder_batch_import_accepts_extensionless_files_groups_series_and_preserves_workspaces(tmp_path):
    source = tmp_path / "folder"
    source.mkdir()
    study_uid = generate_uid()
    series_a, series_b = generate_uid(), generate_uid()
    files = []
    for z in reversed(range(44)):
        files.append(write_slice(source / ("slice-a-" + str(z)), study_uid=study_uid,
                                 series_uid=series_a, z=float(z)))
    for z in reversed(range(4)):
        files.append(write_slice(source / ("slice-b-" + str(z)), study_uid=study_uid,
                                 series_uid=series_b, z=float(z)))
    (source / "readme.txt").write_text("not DICOM", encoding="utf-8")
    upload_files = [("files", ("../../untrusted-name", path.read_bytes(), "application/octet-stream"))
                    for path in files]
    upload_files.append(("files", ("notes.txt", b"not dicom", "text/plain")))
    app = create_app(tmp_path / "storage")
    with TestClient(app) as client:
        first = client.post("/api/v1/studies/import", files=upload_files)
        assert first.status_code == 200, first.text
        payload = first.json()
        assert payload["uploaded_file_count"] == 49
        assert payload["valid_file_count"] == 48
        assert payload["rejected_file_count"] == 1
        assert payload["valid_series_count"] == 2
        assert payload["issue_counts"]["NON_DICOM_FILES_SKIPPED"] == 1
        assert {series["slice_count"] for series in payload["series"]} == {4, 44}
        for series in payload["series"]:
            geometry = client.get(f"/api/v1/series/{series['id']}/geometry").json()
            assert geometry["origin_lps_mm"][2] == 0.0
            assert geometry["slice_count"] == series["slice_count"]
        first_ids = {study["id"] for study in payload["studies"]}
        second = client.post("/api/v1/studies/import", files=upload_files)
        assert second.status_code == 200
        assert first_ids.isdisjoint({study["id"] for study in second.json()["studies"]})
        assert len(client.get("/api/v1/studies").json()["items"]) == 2


def test_import_rejects_irregular_geometry_without_creating_volume(tmp_path):
    source = tmp_path / "irregular"
    source.mkdir()
    study_uid, series_uid = generate_uid(), generate_uid()
    paths = [write_slice(source / ("slice" + str(i)), study_uid=study_uid,
                         series_uid=series_uid, z=z) for i, z in enumerate((0.0, 1.0, 3.0))]
    app = create_app(tmp_path / "storage")
    with TestClient(app) as client:
        response = client.post("/api/v1/studies/import", files=[
            ("files", ("unimportant", path.read_bytes(), "application/octet-stream")) for path in paths
        ])
        assert response.status_code == 422
        details = response.json()["details"]
        assert details["valid_file_count"] == 0
        assert details["rejected_file_count"] == 3
        assert details["issue_counts"]["IRREGULAR_SLICE_SPACING"] == 1
        assert details["series_results"][0]["status"] == "REJECTED"
        assert client.get("/api/v1/studies").json()["items"] == []


def test_overlay_refuses_mask_with_different_physical_geometry(tmp_path):
    source = tmp_path / "synthetic"
    source.mkdir()
    files = make_dicom_series(source)
    app = create_app(tmp_path / "storage")
    with TestClient(app) as client:
        response = client.post("/api/v1/studies/import", files=[
            ("files", ("instance", path.read_bytes(), "application/dicom")) for path in files
        ])
        assert response.status_code == 200
        series_id = response.json()["series"][0]["id"]
        roi = client.post(f"/api/v1/series/{series_id}/roi", json={}).json()
        repository = app.state.repository
        record = repository.get_roi(roi["id"])
        mask = repository.read_image(record["mask_file"])
        mask.SetOrigin((1.0, 0.0, 0.0))
        wrong_geometry_file = repository.write_image(mask, prefix="synthetic-mismatched")
        with repository._connect() as db:
            db.execute("UPDATE roi_revisions SET mask_file=? WHERE roi_id=?", (wrong_geometry_file, roi["id"]))
        rendered = client.get(f"/api/v1/roi/{roi['id']}/mask.png?slice_index=0")
        assert rendered.status_code == 409
        assert "geometry" in rendered.json()["error"].lower()
