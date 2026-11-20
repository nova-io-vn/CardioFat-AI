"""Local web launcher; run this file in PyCharm or use start_cardiofat.bat."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED_MODULES = {
    "fastapi": "fastapi", "uvicorn": "uvicorn", "numpy": "numpy",
    "SimpleITK": "SimpleITK", "pydicom": "pydicom", "scipy": "scipy",
    "PIL": "Pillow", "skimage": "scikit-image", "multipart": "python-multipart",
}
INFERENCE_MODULES = {name: name for name in ("torch", "torchvision", "nnunetv2", "timm")}
MODEL_CONFIG_ENV = "CARDIOFAT_MODEL_CONFIG"
INFERENCE_BUNDLE = Path("private-assets/Models/Dataset503/Inference")


@contextmanager
def downloaded_model_config() -> Iterator[None]:
    """Register a local Dataset503 bundle for this launch unless explicitly configured."""
    bundle = ROOT / INFERENCE_BUNDLE
    if os.environ.get(MODEL_CONFIG_ENV) or not bundle.is_dir():
        yield
        return

    required = (
        "MODEL_ARTIFACT_MANIFEST.json", "model_config.example.json",
        "model/plans.json", "model/dataset.json", "model/fold_0/checkpoint_final.pth",
    )
    if not all((bundle / name).is_file() for name in required):
        print(f"Incomplete Dataset503 bundle in {INFERENCE_BUNDLE.as_posix()}. "
              "Copy the entire Inference folder for AI segmentation.", flush=True)
        yield
        return

    config = json.loads((bundle / "model_config.example.json").read_text(encoding="utf-8-sig"))
    config["artifact_root"] = str(bundle.resolve())
    with tempfile.TemporaryDirectory(prefix="cardiofat-launcher-") as temporary:
        path = Path(temporary) / "model_config.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        os.environ[MODEL_CONFIG_ENV] = str(path)
        try:
            print("Using the local Dataset503 bundle.", flush=True)
            yield
        finally:
            os.environ.pop(MODEL_CONFIG_ENV, None)


def health_ready(url: str) -> bool:
    """Recognize the local application's health response without proxy use."""
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"{url}/api/v1/health", timeout=1) as response:
            body = json.loads(response.read(4096))
        return isinstance(body, dict) and all(body.get(key) == value for key, value in {
            "status": "ok", "api_version": "v1", "mode": "local-only",
            "clinical_status": "NOT_VALIDATED",
        }.items())
    except (OSError, ValueError, urllib.error.URLError):
        return False


def port_in_use(port: int) -> bool:
    """Check loopback only; never stop the process occupying the port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
        connection.settimeout(1)
        return connection.connect_ex(("127.0.0.1", port)) == 0


def open_when_ready(url: str, stopped: threading.Event, timeout: float = 120) -> None:
    """Open the viewer only after successful startup, or stop with the server."""
    deadline = time.monotonic() + timeout
    while not stopped.is_set() and time.monotonic() < deadline:
        if health_ready(url):
            if not stopped.is_set():
                webbrowser.open(url)
            return
        stopped.wait(0.5)


def main(argv: list[str] | None = None) -> int:
    """Start one loopback server, reusing an already running local instance."""
    parser = argparse.ArgumentParser(description="Start CardioFat AI locally")
    parser.add_argument("--port", type=int, default=8879)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--check", action="store_true", help="Check runtime without starting")
    parser.add_argument("--check-setup", action="store_true",
                        help="Check application and inference dependencies without starting")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    print(f"Python: {sys.executable}", flush=True)
    modules = REQUIRED_MODULES | INFERENCE_MODULES if args.check_setup else REQUIRED_MODULES
    missing = [package for module, package in modules.items()
               if importlib.util.find_spec(module) is None]
    if missing:
        print("Missing application packages: " + ", ".join(missing))
        print('Use .venv\\Scripts\\python.exe -m pip install -r requirements.txt')
        return 1
    if args.check:
        print("Application dependencies found. AI runtime is optional and checked by the model loader.")
        return 0
    if args.check_setup:
        print("Application and inference dependencies found.")
        return 0
    url = f"http://127.0.0.1:{args.port}"
    if port_in_use(args.port):
        if health_ready(url):
            print(f"CardioFat AI is already running: {url}")
            if not args.no_browser:
                webbrowser.open(url)
            return 0
        print(f"Port {args.port} is occupied by another service. Try --port 8880.")
        return 1
    # Uvicorn imports the backend as a package, preserving its relative imports.
    import uvicorn

    stopped = threading.Event()
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(url, stopped), daemon=True).start()
    print(f"Opening CardioFat AI at {url}; keep this terminal open. Ctrl+C stops the server.",
          flush=True)
    try:
        with downloaded_model_config():
            uvicorn.run("backend.app.main:app", host="127.0.0.1", port=args.port,
                        app_dir=str(ROOT), access_log=False)
    except (OSError, ValueError) as exc:
        print(f"CardioFat AI could not start: {exc}")
        return 1
    finally:
        stopped.set()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
