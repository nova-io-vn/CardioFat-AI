"""Synthetic end-to-end draft, preview, geometry and immutable save tests."""
import base64
import copy
import hashlib

import numpy as np
import pytest
import SimpleITK as sitk
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.services import get_series
from cardiofat.inference.registry import ModelRegistry
from tests.test_inference import synthetic_volume


def packed(values):
    return base64.b64encode(np.packbits(np.asarray(values).ravel(), bitorder="little")).decode()


@pytest.fixture
def workspace(tmp_path):
    app = create_app(tmp_path / "storage", model_registry=ModelRegistry(tmp_path / "weights"))
    repository = app.state.repository
    image = synthetic_volume()
    study = repository.add_study()
    sid = repository.add_series(study, image, {"dimensions_xyz": list(image.GetSize()),
        "spacing_xyz_mm": list(image.GetSpacing()), "origin_lps_mm": list(image.GetOrigin()),
        "direction_lps": list(image.GetDirection()), "slice_count": 3,
        "geometry_status": "VALIDATED_BY_PHASE1", "hu_status": "RESCALE_APPLIED_ONCE_BY_PHASE1"})
    values = np.zeros((3,4,5), np.uint8)
    values[:,1,1:4] = 1
    mask = sitk.GetImageFromArray(values)
    mask.CopyInformation(image)
    record = repository.create_ai_inference(sid, "synthetic", "cpu", {})
    repository.update_ai_inference(record["id"], "RUNNING", {})
    record = repository.update_ai_inference(record["id"], "COMPLETED", {
        "model_name": "Synthetic model", "model_version": "1", "segmentation_type": "EAT",
        "PatientName": "SYNTHETIC_DO_NOT_ECHO"}, mask)
    grid = {"dimensions_xyz": list(image.GetSize()), "spacing_xyz_mm": list(image.GetSpacing()),
            "origin_lps_mm": list(image.GetOrigin()), "direction_lps": list(image.GetDirection())}
    body = {"source_type": "ai", "source_id": record["id"], "expected_revision": 0,
            "geometry": grid, "slices": []}
    with TestClient(app) as client:
        yield client, repository, sid, body, values


def test_preview_calculates_full_volume_without_any_persistence(workspace):
    client, repo, sid, body, values = workspace
    before = {str(p) for p in repo.root.rglob("*.mha")}
    original = hashlib.sha256(repo._file(repo.get_ai_inference(body["source_id"])["mask_file"]).read_bytes()).hexdigest()
    plane = values[1].copy(); plane[1,1] = 0; plane[2,3] = 1
    body["slices"] = [{"z_index":1,"packed_bits_base64":packed(plane)}]
    response = client.post(f"/api/v1/series/{sid}/workbench/preview", json=body)
    assert response.status_code == 200, response.text
    report = response.json()["report"]
    assert response.json()["persisted"] is False
    assert report["voxel_count"] == 9
    assert report["volume_ml"] == pytest.approx(9*.7*.8*2.5/1000)
    assert report["added_voxels"] == report["removed_voxels"] == 1
    assert report["modified_slices"] == [1]
    assert "SYNTHETIC_DO_NOT_ECHO" not in response.text
    assert before == {str(p) for p in repo.root.rglob("*.mha")}
    assert client.get(f"/api/v1/series/{sid}/workbench/results").json()["items"] == []
    assert original == hashlib.sha256(repo._file(repo.get_ai_inference(body["source_id"])["mask_file"]).read_bytes()).hexdigest()


def test_save_requires_exact_preview_and_ack_then_is_idempotent(workspace):
    client, repo, sid, body, _ = workspace
    path = f"/api/v1/series/{sid}/workbench"
    token = client.post(path+"/preview", json=body).json()["preview_token"]
    assert client.post(path+"/save", json={**body,"preview_token":token,"acknowledged":False}).status_code == 422
    assert client.post(path+"/save", json={**body,"preview_token":"forged","acknowledged":True}).status_code == 409
    altered = {**body,"reason":"REMOVE_FALSE_POSITIVE","preview_token":token,"acknowledged":True}
    assert client.post(path+"/save",json=altered).status_code == 409
    request = {**body,"preview_token":token,"acknowledged":True}
    first = client.post(path+"/save",json=request)
    assert first.status_code == 200, first.text
    second = client.post(path+"/save",json=request)
    assert second.json()["id"] == first.json()["id"]
    assert len(client.get(path+"/results").json()["items"]) == 1
    assert first.json()["report"]["workflow_status"] == "DRAFT"
    assert first.json()["report"]["clinical_status"] == "NOT_VALIDATED"
    assert "mask_file" not in first.json()
    assert repo.get_ai_inference(body["source_id"])["status"] == "COMPLETED"


@pytest.mark.parametrize("field,value", [("dimensions_xyz",[5,4,4]),("spacing_xyz_mm",[.7,.8,3]),
                                       ("origin_lps_mm",[0,0,0]),("direction_lps",[-1,0,0,0,1,0,0,0,1])])
def test_mismatched_grid_rejected_without_repair(workspace, field, value):
    client, _, sid, body, _ = workspace
    altered = copy.deepcopy(body); altered["geometry"][field] = value
    assert client.post(f"/api/v1/series/{sid}/workbench/preview",json=altered).status_code == 409


def test_source_full_mask_and_unsaved_scene_preserve_geometry(workspace):
    client, _, sid, body, values = workspace
    path = f"/api/v1/series/{sid}/workbench"
    source = client.post(path+"/source",json=body)
    assert source.status_code == 200, source.text
    bits = np.unpackbits(np.frombuffer(base64.b64decode(source.json()["packed_bits_zyx_base64"]),dtype=np.uint8),bitorder="little")
    np.testing.assert_array_equal(bits[:values.size].reshape(values.shape),values)
    scene = client.post(path+"/scene3d?slice_index=1",json=body)
    assert scene.status_code == 200, scene.text
    assert scene.json()["coordinate_system"] == "LPS"
    assert scene.json()["persisted"] is False
    assert scene.json()["spacing_xyz_mm"] == body["geometry"]["spacing_xyz_mm"]
    assert not client.get(path+"/results").json()["items"]


def test_saved_revisions_keep_original_and_reject_stale_parent(workspace):
    client, repo, sid, body, _values = workspace
    path = f"/api/v1/series/{sid}/workbench"
    def save(draft):
        preview = client.post(path+"/preview",json=draft)
        assert preview.status_code == 200, preview.text
        return client.post(path+"/save",json={**draft,"preview_token":preview.json()["preview_token"],"acknowledged":True})
    first = save(body).json()
    second_body = {**body,"source_type":"saved","source_id":first["id"],"expected_revision":1,
                   "slices":[{"z_index":0,"packed_bits_base64":packed(np.zeros((4,5),np.uint8))}]}
    second = save(second_body)
    assert second.status_code == 200, second.text
    assert second.json()["revision"] == 2
    assert second.json()["parent_id"] == first["id"]
    assert client.post(path+"/preview",json=second_body).status_code == 409
    assert repo.get_ai_inference(body["source_id"])["mask_file"]
    assert len(client.get(path+"/results").json()["items"]) == 2


def test_empty_manual_roi_can_be_previewed_and_saved_then_used_for_threshold(workspace):
    client, _, sid, body, _ = workspace
    path = f"/api/v1/series/{sid}/workbench"
    roi = {**body,"source_type":"empty_roi","source_id":None,"slices":[]}
    preview = client.post(path+"/preview",json=roi)
    assert preview.json()["report"]["target"] == "ROI"
    assert preview.json()["report"]["voxel_count"] == 0
    roi["slices"] = [{"z_index":1,"packed_bits_base64":packed(np.ones((4,5),np.uint8))}]
    preview = client.post(path+"/preview",json=roi)
    saved = client.post(path+"/save",json={**roi,"preview_token":preview.json()["preview_token"],"acknowledged":True}).json()
    baseline = {**body,"source_type":"threshold","source_id":saved["id"],"expected_revision":1,
                "threshold":{"roi_id":saved["id"],"lower_hu":-9,"upper_hu":-1}}
    response = client.post(path+"/preview",json=baseline)
    assert response.status_code == 200, response.text
    assert response.json()["report"]["voxel_count"] == 9
    assert response.json()["report"]["target"] == "MASK_CANDIDATE"
    assert len(client.get(path+"/results").json()["items"]) == 1
    committed = client.post(path+"/save",json={**baseline,"preview_token":response.json()["preview_token"],"acknowledged":True})
    assert committed.status_code == 200, committed.text
    assert committed.json()["report"]["provenance"]["roi_reference"] == saved["id"]
    assert len(client.get(path+"/results").json()["items"]) == 2


def test_wrong_series_bad_padding_and_unknown_fields_are_rejected(workspace):
    client, repo, sid, body, _ = workspace
    other = repo.add_series(repo.add_study(),synthetic_volume(),{})
    assert client.post(f"/api/v1/series/{other}/workbench/preview",json=body).status_code == 404
    assert client.post(f"/api/v1/series/{sid}/workbench/preview",json={**body,"patient_name":"SYNTHETIC"}).status_code == 422
    body["slices"]=[{"z_index":0,"packed_bits_base64":base64.b64encode(b'\x00\x00\xf0').decode()}]
    assert client.post(f"/api/v1/series/{sid}/workbench/preview",json=body).status_code == 422


def test_report_uses_measured_hu_and_describes_no_clinical_conclusion(workspace):
    client, repo, sid, body, values = workspace
    response = client.post(f"/api/v1/series/{sid}/workbench/preview", json=body)
    assert response.status_code == 200
    report = response.json()["report"]
    _, image = get_series(repo, sid)
    selected = sitk.GetArrayFromImage(image)[values == 1]
    statistics = report["hu_statistics"]
    assert statistics["status"] == "AVAILABLE"
    assert statistics["count"] == int(selected.size)
    assert statistics["mean"] == pytest.approx(float(selected.mean()))
    assert statistics["std"] == pytest.approx(float(selected.std()))
    assert statistics["min"] == float(selected.min())
    assert statistics["max"] == float(selected.max())
    narrative = report["narrative"]
    assert narrative["engine"] == "LOCAL_TEMPLATE"
    assert narrative["external_api_used"] is False
    assert narrative["patient_health_assessment"] == "NOT_PERFORMED"
    assert narrative["status"] == "DRAFT_PENDING_REVIEW"
    assert len(narrative["sections"]) == 6
    assert "SYNTHETIC_DO_NOT_ECHO" not in response.text
    assert "0.8245" not in response.text  # Never present pilot metrics as case-level certainty.
    assert report["original_ai_measurement"]["volume_ml"] == report["volume_ml"]


def test_report_notes_and_checklist_are_sealed_and_do_not_verify_expert(workspace, caplog):
    client, _, sid, body, _ = workspace
    path = f"/api/v1/series/{sid}/workbench"
    body["report_review"] = {"anatomy":"CHECKED", "coverage":"CHECKED", "artifacts":"CHECKED",
                             "note":"SYNTHETIC_PRIVATE_NOTE <img src=x onerror=alert(1)>"}
    preview = client.post(path+"/preview", json=body).json()
    token = preview["preview_token"]
    changed = copy.deepcopy(body)
    changed["report_review"]["note"] = "changed after preview"
    assert client.post(path+"/save",json={**changed,"preview_token":token,"acknowledged":True}).status_code == 409
    committed = client.post(path+"/save",json={**body,"preview_token":token,"acknowledged":True}).json()
    report = committed["report"]
    assert report["report_review"] == body["report_review"]
    assert report["expert_status"] == "UNVERIFIED"
    assert report["clinical_status"] == "NOT_VALIDATED"
    assert report["narrative"]["review_identity"] == "NOT_AUTHENTICATED"
    assert client.get(path+"/results").json()["items"][0]["report"] == report
    assert "SYNTHETIC_PRIVATE_NOTE" not in caplog.text
    # Report-only changes create a new immutable mask/report revision.
    revised = {**body,"source_type":"saved","source_id":committed["id"],"expected_revision":1,
               "report_review":{**body["report_review"],"note":"Second revision note"}}
    next_preview = client.post(path+"/preview",json=revised).json()
    second = client.post(path+"/save",json={**revised,"preview_token":next_preview["preview_token"],"acknowledged":True}).json()
    assert second["revision"] == 2
    assert second["report"]["original_ai_measurement"] == report["original_ai_measurement"]
    history = client.get(path+"/results").json()["items"]
    assert len(history) == 2
    assert history[0]["report"]["report_review"]["note"] == body["report_review"]["note"]


def test_report_empty_roi_and_zero_source_are_not_a_health_assessment(workspace):
    client, _, sid, body, _ = workspace
    body.update(source_type="empty_roi", source_id=None)
    report = client.post(f"/api/v1/series/{sid}/workbench/preview",json=body).json()["report"]
    assert report["hu_statistics"]["status"] == "NOT_AVAILABLE"
    assert report["narrative"]["relative_change_from_source_percent"] is None
    assert report["original_ai_measurement"] is None
    assert report["target"] == "ROI"
    assert "không phải phép đo EAT" in report["narrative"]["sections"][0]["text"]


@pytest.mark.parametrize("review", [{"anatomy":"EXPERT_VERIFIED"}, {"note":"x"*2001},
                                    {"patient_name":"SYNTHETIC_SECRET"}, {"clinical_status":"VALIDATED"}])
def test_report_rejects_forged_status_and_invalid_notes_without_echo(workspace, review):
    client, _, sid, body, _ = workspace
    response = client.post(f"/api/v1/series/{sid}/workbench/preview", json={**body,"report_review":review})
    assert response.status_code == 422
    assert "SYNTHETIC_SECRET" not in response.text
    assert "x"*100 not in response.text


def test_local_report_preview_does_not_open_network_connections(workspace, monkeypatch):
    import socket
    import urllib.request

    def denied(*args, **kwargs):
        raise AssertionError("Report must not contact an external service")

    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(urllib.request, "urlopen", denied)
    client, _, sid, body, _ = workspace
    response = client.post(f"/api/v1/series/{sid}/workbench/preview", json=body)
    assert response.status_code == 200
    assert response.json()["report"]["narrative"]["external_api_used"] is False
