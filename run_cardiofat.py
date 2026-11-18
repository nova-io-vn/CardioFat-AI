"""Local web launcher; run this file in PyCharm or use start_cardiofat.bat."""

from __future__ import annotations

import argparse
import importlib.util
import json
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED_MODULES = {
    "fastapi": "fastapi", "uvicorn": "uvicorn", "numpy": "numpy",
    "SimpleITK": "SimpleITK", "pydicom": "pydicom", "scipy": "scipy",
    "PIL": "Pillow", "skimage": "scikit-image", "multipart": "python-multipart",
}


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
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    print(f"Python: {sys.executable}", flush=True)
    missing = [package for module, package in REQUIRED_MODULES.items()
               if importlib.util.find_spec(module) is None]
    if missing:
        print("Missing application packages: " + ", ".join(missing))
        print('Use .venv\\Scripts\\python.exe -m pip install -r requirements-app.txt')
        return 1
    if args.check:
        print("Application dependencies found. AI runtime is optional and checked by the model loader.")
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
        uvicorn.run("backend.app.main:app", host="127.0.0.1", port=args.port,
                    app_dir=str(ROOT), access_log=False)
    finally:
        stopped.set()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
