"""Launcher regression checks without patient data or a real browser."""

import io
import json
import threading
from pathlib import Path
from unittest.mock import Mock

import pytest

import run_cardiofat as launcher


def test_missing_runtime_is_actionable(monkeypatch, capsys):
    monkeypatch.setattr(launcher.importlib.util, "find_spec", lambda name: None)
    assert launcher.main(["--check"]) == 1
    assert "requirements.txt" in capsys.readouterr().out


def test_setup_check_includes_inference_runtime(monkeypatch, capsys):
    monkeypatch.setattr(launcher.importlib.util, "find_spec",
                        lambda name: None if name == "nnunetv2" else object())
    assert launcher.main(["--check"]) == 0
    assert launcher.main(["--check-setup"]) == 1
    assert "nnunetv2" in capsys.readouterr().out


def test_downloaded_model_uses_local_bundle_and_cleans_up(monkeypatch, tmp_path):
    monkeypatch.setattr(launcher, "ROOT", tmp_path)
    monkeypatch.delenv(launcher.MODEL_CONFIG_ENV, raising=False)
    bundle = tmp_path / launcher.INFERENCE_BUNDLE
    for name in ("MODEL_ARTIFACT_MANIFEST.json", "model/plans.json", "model/dataset.json",
                 "model/fold_0/checkpoint_final.pth"):
        file = bundle / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
    template = bundle / "model_config.example.json"
    original = {"artifact_root": "old-path", "model_variant": "dataset503-finetune20"}
    template.write_text(json.dumps(original), encoding="utf-8")

    with launcher.downloaded_model_config():
        config_path = Path(launcher.os.environ[launcher.MODEL_CONFIG_ENV])
        active = json.loads(config_path.read_text(encoding="utf-8"))
        assert active == {**original, "artifact_root": str(bundle.resolve())}
    assert launcher.MODEL_CONFIG_ENV not in launcher.os.environ
    assert not config_path.exists()
    assert json.loads(template.read_text(encoding="utf-8")) == original


def test_manual_model_config_takes_priority(monkeypatch, tmp_path):
    monkeypatch.setattr(launcher, "ROOT", tmp_path)
    (tmp_path / launcher.INFERENCE_BUNDLE).mkdir(parents=True)
    monkeypatch.setenv(launcher.MODEL_CONFIG_ENV, "explicit.json")
    with launcher.downloaded_model_config():
        assert launcher.os.environ[launcher.MODEL_CONFIG_ENV] == "explicit.json"


def test_incomplete_model_bundle_allows_viewer(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(launcher, "ROOT", tmp_path)
    monkeypatch.delenv(launcher.MODEL_CONFIG_ENV, raising=False)
    (tmp_path / launcher.INFERENCE_BUNDLE).mkdir(parents=True)
    with launcher.downloaded_model_config():
        assert launcher.MODEL_CONFIG_ENV not in launcher.os.environ
    assert "Incomplete Dataset503" in capsys.readouterr().out


def test_existing_server_opens_without_starting_another(monkeypatch):
    monkeypatch.setattr(launcher, "port_in_use", lambda port: True)
    monkeypatch.setattr(launcher, "health_ready", lambda url: True)
    browser = Mock()
    monkeypatch.setattr(launcher.webbrowser, "open", browser)
    assert launcher.main([]) == 0
    browser.assert_called_once_with("http://127.0.0.1:8879")


def test_foreign_port_is_rejected(monkeypatch):
    monkeypatch.setattr(launcher, "port_in_use", lambda port: True)
    monkeypatch.setattr(launcher, "health_ready", lambda url: False)
    browser = Mock()
    monkeypatch.setattr(launcher.webbrowser, "open", browser)
    assert launcher.main([]) == 1
    browser.assert_not_called()


@pytest.mark.parametrize("body", [{"status": "ok"}, [], "ok", {
    "status": "ok", "api_version": "v1", "mode": "local-only",
    "clinical_status": "NOT_VALIDATED",
}])
def test_health_identifies_application(monkeypatch, body):
    opener = Mock()
    opener.open.return_value = io.BytesIO(json.dumps(body).encode())
    monkeypatch.setattr(launcher.urllib.request, "build_opener", lambda *args: opener)
    assert launcher.health_ready("http://127.0.0.1:8879") == (isinstance(body, dict)
                                                           and "clinical_status" in body)


def test_cancelled_startup_does_not_open_browser(monkeypatch):
    stopped = threading.Event()
    stopped.set()
    browser = Mock()
    monkeypatch.setattr(launcher.webbrowser, "open", browser)
    launcher.open_when_ready("http://127.0.0.1:8879", stopped)
    browser.assert_not_called()


def test_invalid_port_is_rejected():
    with pytest.raises(SystemExit):
        launcher.main(["--port", "0"])


def test_launch_preserves_package_context_and_loopback(monkeypatch):
    import uvicorn

    monkeypatch.setattr(launcher, "port_in_use", lambda port: False)
    run = Mock()
    browser = Mock()
    monkeypatch.setattr(uvicorn, "run", run)
    monkeypatch.setattr(launcher.webbrowser, "open", browser)
    assert launcher.main(["--port", "8880", "--no-browser"]) == 0
    run.assert_called_once_with("backend.app.main:app", host="127.0.0.1", port=8880,
                                app_dir=str(launcher.ROOT), access_log=False)
    browser.assert_not_called()


def test_browser_opens_after_health_success(monkeypatch):
    monkeypatch.setattr(launcher, "health_ready", lambda url: True)
    browser = Mock()
    monkeypatch.setattr(launcher.webbrowser, "open", browser)
    launcher.open_when_ready("http://127.0.0.1:8879", threading.Event())
    browser.assert_called_once_with("http://127.0.0.1:8879")


def test_startup_failure_cancels_browser_worker(monkeypatch):
    import uvicorn

    monkeypatch.setattr(launcher, "port_in_use", lambda port: False)
    monkeypatch.setattr(uvicorn, "run", Mock(side_effect=SystemExit(1)))
    worker = Mock()
    monkeypatch.setattr(launcher.threading, "Thread", worker)
    with pytest.raises(SystemExit):
        launcher.main([])
    assert worker.call_args.kwargs["args"][1].is_set()
