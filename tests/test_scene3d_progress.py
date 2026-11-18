"""Synthetic physical-grid previews and real-work progress regressions."""
import base64
import time

import numpy as np
import pytest
import SimpleITK as sitk
from fastapi.testclient import TestClient

from backend.app.main import create_app
from cardiofat.inference.pipeline import InferenceRequest, run_inference
from cardiofat.inference.progress import progress_record
from cardiofat.inference.registry import ModelRegistry
from cardiofat.visualization.scene3d import build_scene
from tests.test_inference import (
    HU_STATUS,
    SyntheticAdapter,
    make_synthetic_dicom_series,
    metadata,
    synthetic_volume,
)


def unpack(data, dtype):
    return np.frombuffer(base64.b64decode(data), dtype=dtype)


@pytest.mark.parametrize("direction", [(0, -1, 0, 1, 0, 0, 0, 0, 1), (-1, 0, 0, 0, 1, 0, 0, 0, 1)])
def test_surface_and_reference_planes_keep_lps_geometry(direction):
    image = synthetic_volume()
    image.SetDirection(direction)
    values = np.zeros((3, 4, 5), dtype=np.uint8)
    values[0:2, 1:3, 2:4] = 1
    mask = sitk.GetImageFromArray(values)
    mask.CopyInformation(image)
    before = sitk.GetArrayFromImage(image)
    scene = build_scene(image, mask, window_level=0, window_width=100)
    physical = unpack(scene['mesh']['positions_b64'], '<f4').reshape(-1, 3)
    matrix = np.array(direction).reshape(3, 3)
    continuous_indices = ((physical - image.GetOrigin()) @ matrix) / image.GetSpacing()
    np.testing.assert_allclose(continuous_indices.min(axis=0), [1.5, .5, -.5], atol=1e-5)
    np.testing.assert_allclose(continuous_indices.max(axis=0), [3.5, 2.5, 1.5], atol=1e-5)
    assert scene['volume_ml'] == pytest.approx(8 * .7 * .8 * 2.5 / 1000)
    assert scene['heart_mask_available'] is False
    assert scene['measurement_source'] == 'ORIGINAL_BINARY_VOXEL_GRID'
    assert len(scene['reference_planes']) == 3
    for plane in scene['reference_planes']:
        points = unpack(plane['positions_b64'], '<f4').reshape(-1, 3)
        index = ((points - image.GetOrigin()) @ matrix) / image.GetSpacing()
        np.testing.assert_allclose(index[:, 'xyz'.index(plane['axis'])], plane['index'], atol=1e-5)
    np.testing.assert_array_equal(before, sitk.GetArrayFromImage(image))
    np.testing.assert_array_equal(values, sitk.GetArrayFromImage(mask))


def test_empty_mask_preview_and_invalid_geometry_are_explicit():
    image = synthetic_volume()
    mask = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    mask.CopyInformation(image)
    result = build_scene(image, mask)
    assert result['mesh']['empty'] and result['mesh']['faces'] == 0
    assert result['volume_ml'] == 0
    mask.SetOrigin((0, 0, 0))
    with pytest.raises(ValueError, match='physical grid'):
        build_scene(image, mask)
    mask.CopyInformation(image)
    mask[0, 0, 0] = 2
    with pytest.raises(ValueError, match='binary mask'):
        build_scene(image, mask)


@pytest.mark.parametrize('options', [{'slice_index': 999}, {'window_width': 0}, {'window_level': float('nan')}])
def test_preview_refuses_invalid_display_inputs(options):
    image = synthetic_volume()
    mask = sitk.Image(image.GetSize(), sitk.sitkUInt8)
    mask.CopyInformation(image)
    with pytest.raises(ValueError):
        build_scene(image, mask, **options)


def test_progress_is_work_based_and_rejects_invalid_counts():
    values = [progress_record('PREDICTING', done, 4)['percent'] for done in range(5)]
    assert values == [10, 30, 50, 70, 90]
    assert progress_record('SAVING')['percent'] < 100
    assert progress_record('COMPLETED')['percent'] == 100
    assert progress_record('PREDICTING', 1, 4)['is_eta'] is False
    with pytest.raises(ValueError):
        progress_record('PREDICTING', 5, 4)


class ReportingSyntheticAdapter(SyntheticAdapter):
    def set_progress_callback(self, callback):
        self.callback = callback

    def predict_scores(self, volume_zyx, parameters):
        for done in range(3):
            if self.callback:
                self.callback('PREDICTING', done + 1, 3)
        return super().predict_scores(volume_zyx, parameters)


def test_progress_callback_cleared_and_mask_unchanged():
    adapter = ReportingSyntheticAdapter()
    events = []
    image = synthetic_volume()
    result = run_inference(image, adapter, metadata(), InferenceRequest(input_is_hu=True, hu_status=HU_STATUS),
                           source_reference='synthetic', device='cpu',
                           progress=lambda *args: events.append(args))
    assert adapter.callback is None
    assert ('PREDICTING', 3, 3) in events
    assert events[-1][0] == 'QUANTIFYING'
    np.testing.assert_array_equal(sitk.GetArrayFromImage(result.mask), sitk.GetArrayFromImage(image) > 0)


def test_failed_prediction_clears_callback_without_completed_progress():
    adapter = ReportingSyntheticAdapter(invalid='nan')
    events = []
    with pytest.raises(ValueError, match='finite'):
        run_inference(synthetic_volume(), adapter, metadata(),
                      InferenceRequest(input_is_hu=True, hu_status=HU_STATUS),
                      source_reference='synthetic', device='cpu', progress=lambda *args: events.append(args))
    assert adapter.callback is None
    assert all(progress_record(*event)['percent'] < 100 for event in events)


def test_api_persists_completion_progress_and_scopes_3d_scene(tmp_path):
    registry = ModelRegistry(tmp_path / 'weights')
    model = metadata()
    registry.register(model, ReportingSyntheticAdapter)
    source = tmp_path / 'dicom'
    source.mkdir()
    paths = make_synthetic_dicom_series(source)
    with TestClient(create_app(tmp_path / 'storage', model_registry=registry)) as client:
        imported = client.post('/api/v1/studies/import', files=[
            ('files', (p.name, p.read_bytes(), 'application/dicom')) for p in paths])
        sid = imported.json()['series'][0]['id']
        started = client.post(f'/api/v1/series/{sid}/ai-inferences', json={
            'model_id': model.model_id, 'device': 'cpu', 'parameters': {'cutoff': -900}})
        iid = started.json()['id']
        assert started.json()['metadata']['progress']['percent'] == 0
        for _ in range(100):
            job = client.get(f'/api/v1/ai-inferences/{iid}').json()
            if job['status'] in ('COMPLETED', 'FAILED'):
                break
            time.sleep(.02)
        assert job['status'] == 'COMPLETED'
        assert job['metadata']['progress']['percent'] == 100
        response = client.get(f'/api/v1/series/{sid}/scene3d?inference_id={iid}')
        assert response.status_code == 200, response.text
        scene = response.json()
        assert scene['series_id'] == sid and scene['inference_id'] == iid
        assert scene['volume_ml'] == job['metadata']['volume_ml']
        assert scene['heart_mask_available'] is False
        mismatch = client.get(f'/api/v1/series/wrong-series/scene3d?inference_id={iid}')
        assert mismatch.status_code == 409
        assert client.get(f'/api/v1/series/{sid}/scene3d?inference_id={iid}&slice_index=999').status_code == 422
