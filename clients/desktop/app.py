"""Lightweight Tkinter client; all image processing remains in the backend."""

from __future__ import annotations

import base64
import http.client
import io
import json
import os
import subprocess
import sys
import tkinter as tk
import urllib.error
import urllib.request
import uuid
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import urlsplit

import numpy as np
from PIL import Image, ImageDraw, ImageTk

from .coordinates import displayed_size, screen_to_voxel

ROOT = Path(__file__).resolve().parents[2]


def launch_local_backend(port: int = 8000) -> subprocess.Popen:
    """Start one loopback-only uvicorn process without a visible console window."""
    if not 1 <= port <= 65535:
        raise ValueError("Port is invalid")
    command = [sys.executable, "-m", "uvicorn", "backend.app.main:app",
               "--host", "127.0.0.1", "--port", str(port)]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    return subprocess.Popen(command, cwd=ROOT, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, creationflags=flags)


class CardioFatDesktop:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("CardioFat AI — Local Human Review")
        root.geometry("1400x900")
        self.base_url = tk.StringVar(value="http://127.0.0.1:8000")
        self.status = tk.StringVar(value="API not connected")
        self.series_id: str | None = None
        self.roi_id: str | None = None
        self.segmentation_id: str | None = None
        self.object_type = tk.StringVar(value="roi")
        self.z = 0
        self.width = 0
        self.height = 0
        self.depth = 0
        self.geometry: dict = {}
        self.mask = np.zeros(0, dtype=np.uint8)
        self.mask_revision = 1
        self.undo_stack: list[np.ndarray] = []
        self.redo_stack: list[np.ndarray] = []
        self.dirty = False
        self.drawing = False
        self.last_point: tuple[int, int] | None = None
        self.polygon: list[tuple[int, int]] = []
        self.scale = 1.0
        self.tk_image: ImageTk.PhotoImage | None = None
        self.show_roi = tk.BooleanVar(value=True)
        self.show_segmentation = tk.BooleanVar(value=True)
        self.overlay_opacity = tk.IntVar(value=45)
        self.roi_lookup: dict[str, str] = {}
        self.segmentation_lookup: dict[str, str] = {}
        self._build_ui()
        self.refresh_studies()
        root.after(250, self.check_health)

    def _build_ui(self) -> None:
        # Match the Web client's restrained local imaging review palette.
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background="#1c2530", foreground="#e7edf3")
        style.configure("TEntry", fieldbackground="#202a35", foreground="#e7edf3")
        style.configure("TCombobox", fieldbackground="#202a35", foreground="#e7edf3")
        style.configure("Treeview", background="#151b23", fieldbackground="#151b23",
                        foreground="#e7edf3", rowheight=26)
        style.map("Treeview", background=[("selected", "#17639e")])
        self.root.configure(background="#11161d")
        top = ttk.Frame(self.root, padding=6); top.pack(fill="x")
        ttk.Label(top, text="Backend URL").pack(side="left")
        ttk.Entry(top, textvariable=self.base_url, width=32).pack(side="left", padx=4)
        ttk.Button(top, text="Connect", command=self.check_health).pack(side="left")
        ttk.Button(top, text="Start local API", command=self.start_backend).pack(side="left", padx=4)
        ttk.Button(top, text="Open Web client", command=self.open_web_client).pack(side="left")
        ttk.Label(top, textvariable=self.status).pack(side="right")

        panes = ttk.Panedwindow(self.root, orient="horizontal"); panes.pack(fill="both", expand=True)
        side = ttk.Frame(panes, padding=8, width=280); panes.add(side, weight=0)
        main = ttk.Frame(panes, padding=8); panes.add(main, weight=1)
        ttk.Button(side, text="Choose CT folder", command=self.import_folder).pack(fill="x")
        ttk.Button(side, text="Choose DICOM files…", command=self.import_files).pack(fill="x", pady=(4, 0))
        ttk.Button(side, text="Refresh studies", command=self.refresh_studies).pack(fill="x", pady=(4, 8))
        self.study_tree = ttk.Treeview(side, show="tree", height=24)
        self.study_tree.pack(fill="both", expand=True)
        self.study_tree.bind("<<TreeviewSelect>>", self.on_select_series)

        toolrow = ttk.Frame(main); toolrow.pack(fill="x")
        ttk.Label(toolrow, text="Tool").pack(side="left")
        self.tool = tk.StringVar(value="pan")
        ttk.Combobox(toolrow, textvariable=self.tool, state="readonly", width=13,
                     values=("pan", "brush", "eraser", "polygon add", "polygon remove", "HU probe")).pack(side="left", padx=4)
        ttk.Label(toolrow, text="Brush (voxels)").pack(side="left", padx=(8, 2))
        self.brush_size = tk.IntVar(value=5)
        ttk.Spinbox(toolrow, from_=1, to=80, textvariable=self.brush_size, width=5).pack(side="left")
        ttk.Label(toolrow, text="Edit").pack(side="left", padx=(8, 2))
        ttk.Combobox(toolrow, textvariable=self.object_type, state="readonly", width=14,
                     values=("roi", "segmentation")).pack(side="left")
        ttk.Label(toolrow, text="ROI").pack(side="left", padx=(6, 2))
        self.roi_choice = tk.StringVar()
        self.roi_combo = ttk.Combobox(toolrow, textvariable=self.roi_choice, state="readonly", width=12)
        self.roi_combo.pack(side="left"); self.roi_combo.bind("<<ComboboxSelected>>", self.select_roi)
        ttk.Label(toolrow, text="Baseline").pack(side="left", padx=(6, 2))
        self.seg_choice = tk.StringVar()
        self.seg_combo = ttk.Combobox(toolrow, textvariable=self.seg_choice, state="readonly", width=12)
        self.seg_combo.pack(side="left"); self.seg_combo.bind("<<ComboboxSelected>>", self.select_segmentation)
        ttk.Button(toolrow, text="New ROI", command=self.new_roi).pack(side="left", padx=4)
        ttk.Button(toolrow, text="Undo", command=self.undo).pack(side="left")
        ttk.Button(toolrow, text="Redo", command=self.redo).pack(side="left", padx=3)
        ttk.Button(toolrow, text="Save revision", command=self.save_mask).pack(side="left")
        ttk.Button(toolrow, text="Clear edit", command=self.clear_edit).pack(side="left", padx=4)

        controls = ttk.Frame(main); controls.pack(fill="x", pady=6)
        ttk.Label(controls, text="Slice").pack(side="left")
        self.slice_slider = tk.Scale(controls, from_=0, to=0, orient="horizontal", showvalue=True,
                                     command=self.on_slice, length=340)
        self.slice_slider.pack(side="left")
        ttk.Label(controls, text="Window level").pack(side="left", padx=(8, 2))
        self.window_level = tk.StringVar(value="-500")
        ttk.Entry(controls, textvariable=self.window_level, width=7).pack(side="left")
        ttk.Label(controls, text="Width").pack(side="left", padx=(5, 2))
        self.window_width = tk.StringVar(value="1500")
        ttk.Entry(controls, textvariable=self.window_width, width=7).pack(side="left")
        ttk.Button(controls, text="Apply W/L", command=self.render).pack(side="left", padx=4)
        ttk.Label(controls, text="Zoom").pack(side="left", padx=(8, 2))
        self.zoom = tk.StringVar(value="100%")
        zoombox = ttk.Combobox(controls, textvariable=self.zoom, state="readonly", width=7,
                               values=("50%", "75%", "100%", "125%", "150%", "200%", "300%"))
        zoombox.pack(side="left"); zoombox.bind("<<ComboboxSelected>>", lambda _: self.render())
        ttk.Button(controls, text="Reset view", command=self.reset_view).pack(side="left", padx=4)
        ttk.Checkbutton(controls, text="ROI", variable=self.show_roi, command=self.render).pack(side="left")
        ttk.Checkbutton(controls, text="Baseline", variable=self.show_segmentation, command=self.render).pack(side="left")
        ttk.Label(controls, text="Opacity").pack(side="left", padx=(6, 1))
        ttk.Scale(controls, from_=0, to=100, variable=self.overlay_opacity,
                  command=lambda _: self.render(), length=90).pack(side="left")

        viewframe = ttk.Frame(main); viewframe.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(viewframe, background="black", highlightthickness=0)
        xscroll = ttk.Scrollbar(viewframe, orient="horizontal", command=self.canvas.xview)
        yscroll = ttk.Scrollbar(viewframe, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=xscroll.set, yscrollcommand=yscroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew"); yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        viewframe.rowconfigure(0, weight=1); viewframe.columnconfigure(0, weight=1)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Double-Button-1>", self.on_double_click)
        self.canvas.bind("<MouseWheel>", self.on_wheel)
        self.canvas.bind("<Up>", lambda _: self.navigate_slice(self.z + 1))
        self.canvas.bind("<Down>", lambda _: self.navigate_slice(self.z - 1))
        self.canvas.bind("<Home>", lambda _: self.navigate_slice(0))
        self.canvas.bind("<End>", lambda _: self.navigate_slice(self.depth - 1))
        self.canvas.bind("<ButtonPress-2>", lambda e: self.canvas.scan_mark(e.x, e.y))
        self.canvas.bind("<B2-Motion>", lambda e: self.canvas.scan_dragto(e.x, e.y, gain=1))
        self.canvas.bind("<ButtonPress-3>", self.start_window_drag)
        self.canvas.bind("<B3-Motion>", self.drag_window)
        self.probe_text = tk.StringVar(value="HU probe: select a pixel with HU probe tool")
        ttk.Label(main, textvariable=self.probe_text).pack(fill="x", pady=4)

        review = ttk.LabelFrame(main, text="Experimental baseline / human review", padding=8)
        review.pack(fill="x")
        ttk.Label(review, text="Lower HU").grid(row=0, column=0, sticky="w")
        self.lower_hu = tk.StringVar()
        ttk.Entry(review, textvariable=self.lower_hu, width=9).grid(row=0, column=1, padx=3)
        ttk.Label(review, text="Upper HU").grid(row=0, column=2, sticky="w")
        self.upper_hu = tk.StringVar()
        ttk.Entry(review, textvariable=self.upper_hu, width=9).grid(row=0, column=3, padx=3)
        ttk.Button(review, text="Run experimental baseline", command=self.run_baseline).grid(row=0, column=4, padx=4)
        ttk.Label(review, text="EXPERIMENTAL • not clinically validated").grid(row=0, column=5, padx=6)
        for col, action in enumerate(("SAVE_DRAFT", "BEGIN_REVIEW", "ACCEPT", "REQUEST_REVISION", "REJECT")):
            ttk.Button(review, text=action.replace("_", " "),
                       command=lambda value=action: self.review(value)).grid(row=1, column=col, pady=6, sticky="ew")
        ttk.Button(review, text="Export mask + manifest", command=self.export).grid(row=1, column=4, padx=4)
        self.review_text = tk.StringVar(value="Expert status: UNVERIFIED • Clinical status: NOT_VALIDATED")
        ttk.Label(review, textvariable=self.review_text).grid(row=2, column=0, columnspan=6, sticky="w")
        ttk.Label(review, text="Review history").grid(row=3, column=0, sticky="nw")
        self.history_list = tk.Listbox(review, height=4)
        self.history_list.grid(row=3, column=1, columnspan=5, sticky="ew", pady=4)

    def url(self, path: str) -> str:
        return self.base_url.get().rstrip("/") + "/api/v1" + path

    def request(self, path: str, *, method: str = "GET", body: bytes | None = None,
                content_type: str = "application/json"):
        target = self.url(path)
        parsed = urlsplit(target)
        if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise RuntimeError("Desktop client only connects to a loopback backend")
        request = urllib.request.Request(target, data=body, method=method,
                                         headers={"Content-Type": content_type} if body is not None else {})
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return response.read(), response.headers.get_content_type()
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"API request failed ({exc.code})") from None
        except urllib.error.URLError:
            raise RuntimeError("API is unavailable") from None

    def get_json(self, path: str) -> dict:
        data, _ = self.request(path)
        return json.loads(data.decode("utf-8"))

    def post_json(self, path: str, payload: dict, method: str = "POST") -> dict:
        data, _ = self.request(path, method=method, body=json.dumps(payload).encode("utf-8"))
        return json.loads(data.decode("utf-8"))

    def check_health(self) -> None:
        try:
            data = self.get_json("/health")
            self.status.set(f"Connected • {data['clinical_status']}")
            self.refresh_studies()
        except (RuntimeError, ValueError, KeyError):
            self.status.set("API unavailable or invalid response")

    def start_backend(self) -> None:
        try:
            launch_local_backend()
            self.status.set("Starting local API on 127.0.0.1:8000…")
            self.root.after(1000, self.check_health)
        except (OSError, ValueError):
            messagebox.showerror("Backend", "Unable to start the local API.")

    def open_web_client(self) -> None:
        parsed = urlsplit(self.base_url.get())
        if parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
            webbrowser.open(self.base_url.get().rstrip("/") + "/")
        else:
            self.status.set("Web client link is restricted to a loopback backend")

    def import_folder(self) -> None:
        folder = filedialog.askdirectory(title="Select a DICOM folder")
        if not folder:
            return
        paths = tuple(str(path) for path in Path(folder).rglob("*") if path.is_file())
        self._import_paths(paths)

    def import_files(self) -> None:
        paths = filedialog.askopenfilenames(title="Select DICOM instances",
                                            filetypes=(("All files", "*"),))
        self._import_paths(paths)

    def _import_paths(self, paths: tuple[str, ...]) -> None:
        if not paths:
            return
        try:
            data = self._stream_upload(paths)
            result = json.loads(data.decode("utf-8")); self.refresh_studies()
            messagebox.showinfo(
                "Import complete",
                f"Received {result['uploaded_file_count']} files; valid {result['valid_file_count']}; "
                f"rejected {result['rejected_file_count']}.\n"
                f"Imported {result['valid_series_count']} series.\n"
                "Patient metadata is not displayed.",
            )
        except (RuntimeError, OSError, ValueError, KeyError):
            messagebox.showerror("Import failed", "DICOM import failed validation. Review the local API response for a request ID.")

    def _stream_upload(self, paths: tuple[str, ...]) -> bytes:
        parsed = urlsplit(self.base_url.get())
        if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise RuntimeError("Desktop client only uploads to a loopback backend")
        boundary = f"----CardioFat{uuid.uuid4().hex}"
        headers = [f"--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"instance-{i}.dcm\"\r\nContent-Type: application/dicom\r\n\r\n".encode()
                   for i in range(len(paths))]
        closing = f"--{boundary}--\r\n".encode()
        total = len(closing) + sum(len(header) + Path(path).stat().st_size + 2
                                   for header, path in zip(headers, paths, strict=True))
        if total > 512 * 1024 * 1024 + 1024 * 1024:
            raise RuntimeError("Upload exceeds the configured local size limit")
        connection_type = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
        connection = connection_type(parsed.hostname, parsed.port or 80, timeout=180)
        endpoint = (parsed.path.rstrip("/") + "/api/v1/studies/import") or "/api/v1/studies/import"
        connection.putrequest("POST", endpoint)
        connection.putheader("Content-Type", f"multipart/form-data; boundary={boundary}")
        connection.putheader("Content-Length", str(total))
        connection.endheaders()
        for header, raw_path in zip(headers, paths, strict=True):
            connection.send(header)
            with Path(raw_path).open("rb") as stream:
                while chunk := stream.read(1024 * 1024):
                    connection.send(chunk)
            connection.send(b"\r\n")
        connection.send(closing)
        response = connection.getresponse()
        body = response.read()
        connection.close()
        if response.status >= 400:
            raise RuntimeError(f"DICOM import failed ({response.status})")
        return body

    def refresh_studies(self) -> None:
        self.study_tree.delete(*self.study_tree.get_children())
        try:
            studies = self.get_json("/studies")["items"]
            for index, study in enumerate(studies, 1):
                parent = self.study_tree.insert("", "end", text=f"Study {index} • {study['series_count']} series",
                                                values=("study", study["id"]), open=True)
                for series in self.get_json(f"/studies/{study['id']}/series")["items"]:
                    child = self.study_tree.insert(parent, "end",
                        text=f"CT • {series['slice_count']} slices • {'×'.join(str(v) for v in series['dimensions_xyz'])}",
                        values=("series", series["id"]))
                    del child
        except (RuntimeError, KeyError, ValueError):
            self.status.set("API unavailable or study list failed")

    def on_select_series(self, _event=None) -> None:
        selection = self.study_tree.selection()
        if not selection:
            return
        values = self.study_tree.item(selection[0], "values")
        if not values or values[0] != "series":
            return
        self.load_series(values[1])

    def load_series(self, series_id: str) -> None:
        if self.dirty:
            self.probe_text.set("Save mask edits before selecting another series")
            return
        try:
            self.get_json(f"/series/{series_id}")
            self.geometry = self.get_json(f"/series/{series_id}/geometry")
            self.series_id = series_id
            self.width, self.height, self.depth = self.geometry["dimensions_xyz"]
            self.z = 0
            self.slice_slider.configure(to=self.depth - 1); self.slice_slider.set(self.z)
            self.roi_id = None; self.segmentation_id = None
            self.roi_choice.set(""); self.seg_choice.set(""); self.roi_lookup.clear(); self.segmentation_lookup.clear()
            self.mask = np.zeros(self.width * self.height, dtype=np.uint8)
            self.dirty = False; self.undo_stack.clear(); self.redo_stack.clear()
            self.populate_series_masks()
            self.refresh_history()
            self.render()
        except (RuntimeError, KeyError, ValueError):
            messagebox.showerror("Series", "The selected series could not be loaded.")

    def on_slice(self, value: str) -> None:
        if self.series_id:
            if self.dirty:
                self.slice_slider.set(self.z)
                self.probe_text.set("Save mask edits before changing slices")
                return
            self.z = int(float(value)); self.load_active_mask(); self.render()

    def navigate_slice(self, index: int) -> str:
        if self.series_id and not self.dirty:
            self.slice_slider.set(max(0, min(self.depth - 1, index)))
        elif self.dirty:
            self.probe_text.set("Save mask edits before changing slices")
        return "break"

    def on_wheel(self, event) -> str:
        if event.state & 0x0004:
            current = float(self.zoom.get().rstrip("%"))
            factor = 1.12 if event.delta > 0 else 1 / 1.12
            self.zoom.set(f"{max(50, min(500, current * factor)):.1f}%")
            self.render()
            return "break"
        return self.navigate_slice(self.z + (1 if event.delta > 0 else -1))

    def start_window_drag(self, event) -> None:
        try:
            self._window_drag = (event.x, event.y, float(self.window_width.get()),
                                 float(self.window_level.get()))
        except ValueError:
            self.probe_text.set("Window parameters must be numeric")

    def drag_window(self, event) -> None:
        start = getattr(self, "_window_drag", None)
        if start is None or not self.series_id:
            return
        self.window_width.set(str(max(1, min(10000, start[2] + 4 * (event.x - start[0])))))
        self.window_level.set(str(max(-10000, min(10000, start[3] - 4 * (event.y - start[1])))))
        self.render()

    def reset_view(self) -> None:
        self.zoom.set("100%")
        self.canvas.xview_moveto(0); self.canvas.yview_moveto(0)
        self.render()

    def active_object(self) -> str | None:
        return self.roi_id if self.object_type.get() == "roi" else self.segmentation_id

    def populate_series_masks(self) -> None:
        if not self.series_id:
            return
        try:
            rois = self.get_json(f"/series/{self.series_id}/rois")["items"]
            segmentations = self.get_json(f"/series/{self.series_id}/segmentations")["items"]
            self.roi_lookup = {f"ROI rev {item['revision']} · {item['id'][:6]}": item["id"] for item in rois}
            self.segmentation_lookup = {f"Baseline rev {item['revision']} · {item['id'][:6]}": item["id"]
                                        for item in segmentations}
            self.roi_combo.configure(values=tuple(self.roi_lookup))
            self.seg_combo.configure(values=tuple(self.segmentation_lookup))
            if self.roi_lookup:
                self.roi_choice.set(next(reversed(self.roi_lookup)))
                self.roi_id = self.roi_lookup[self.roi_choice.get()]
            if self.segmentation_lookup:
                self.seg_choice.set(next(reversed(self.segmentation_lookup)))
                self.segmentation_id = self.segmentation_lookup[self.seg_choice.get()]
            self.load_active_mask()
        except (RuntimeError, KeyError, ValueError):
            self.status.set("Could not list saved ROI or baseline revisions")

    def select_roi(self, _event=None) -> None:
        if self.dirty:
            self.probe_text.set("Save mask edits before selecting another mask")
            return
        self.roi_id = self.roi_lookup.get(self.roi_choice.get())
        self.object_type.set("roi"); self.load_active_mask(); self.refresh_history(); self.render()

    def select_segmentation(self, _event=None) -> None:
        if self.dirty:
            self.probe_text.set("Save mask edits before selecting another mask")
            return
        self.segmentation_id = self.segmentation_lookup.get(self.seg_choice.get())
        self.object_type.set("segmentation"); self.load_active_mask(); self.refresh_history(); self.render()

    def load_active_mask(self) -> None:
        object_id = self.active_object()
        if not object_id:
            self.mask = np.zeros(self.width * self.height, dtype=np.uint8); return
        path = "roi" if self.object_type.get() == "roi" else "segmentations"
        try:
            data = self.get_json(f"/{path}/{object_id}/mask?slice_index={self.z}")
            packed = np.frombuffer(base64.b64decode(data["packed_bits_base64"]), dtype=np.uint8)
            self.mask = np.unpackbits(packed, bitorder="little")[:self.width * self.height].astype(np.uint8)
            self.mask_revision = data["revision"]
            self.undo_stack.clear(); self.redo_stack.clear(); self.dirty = False
        except (RuntimeError, KeyError, ValueError):
            self.mask = np.zeros(self.width * self.height, dtype=np.uint8)

    def render(self) -> None:
        if not self.series_id:
            return
        try:
            level, width = float(self.window_level.get()), float(self.window_width.get())
            if width <= 0:
                raise ValueError
            query = f"window_level={level:g}&window_width={width:g}"
            data, _ = self.request(f"/series/{self.series_id}/slices/{self.z}?{query}")
            image = Image.open(io.BytesIO(data)).convert("RGBA")
            for kind, object_id, shown in (
                ("roi", self.roi_id, self.show_roi.get()),
                ("segmentations", self.segmentation_id, self.show_segmentation.get()),
            ):
                if object_id and shown and not (self.dirty and ((kind == "roi") == (self.object_type.get() == "roi"))):
                    mask_data, _ = self.request(f"/{kind}/{object_id}/mask.png?slice_index={self.z}")
                    overlay = Image.open(io.BytesIO(mask_data)).convert("RGBA")
                    overlay.putalpha(overlay.getchannel("A").point(
                        lambda value: round(value * self.overlay_opacity.get() / 100)))
                    image = Image.alpha_composite(image, overlay)
            if (self.mask.size == self.width * self.height and self.active_object()
                    and ((self.object_type.get() == "roi" and self.show_roi.get())
                         or (self.object_type.get() == "segmentation" and self.show_segmentation.get()))):
                plane = self.mask.reshape(self.height, self.width)
                overlay_array = np.zeros((self.height, self.width, 4), dtype=np.uint8)
                alpha = round(255 * self.overlay_opacity.get() / 100)
                overlay_array[plane != 0] = (50, 150, 255, alpha) if self.object_type.get() == "roi" else (255, 60, 60, alpha)
                image = Image.alpha_composite(image, Image.fromarray(overlay_array, "RGBA"))
            self.scale = float(self.zoom.get().rstrip("%")) / 100.0
            spacing_x, spacing_y = self.geometry["spacing_xyz_mm"][:2]
            render_size = displayed_size(self.width, self.height, spacing_x, spacing_y, self.scale)
            image = image.resize(render_size, Image.Resampling.NEAREST)
            self.tk_image = ImageTk.PhotoImage(image)
            self.canvas.delete("all"); self.canvas.create_image(0, 0, image=self.tk_image, anchor="nw")
            self.canvas.configure(scrollregion=(0, 0, *render_size))
            self.status.set(f"Geometry {self.geometry['geometry_status']} • HU converted once")
        except (RuntimeError, ValueError, KeyError, OSError):
            self.status.set("Could not render slice; verify geometry and window settings")

    def voxel_point(self, event) -> tuple[int, int]:
        x_view, y_view = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        spacing_x, spacing_y = self.geometry["spacing_xyz_mm"][:2]
        return screen_to_voxel(x_view, y_view, width=self.width, height=self.height,
                               spacing_x_mm=spacing_x, spacing_y_mm=spacing_y, zoom=self.scale)

    def on_press(self, event) -> None:
        self.canvas.focus_set()
        if not self.series_id:
            return
        tool = self.tool.get()
        x, y = self.voxel_point(event)
        if tool == "pan":
            self.canvas.scan_mark(event.x, event.y); return
        if tool == "HU probe":
            try:
                value = self.get_json(f"/series/{self.series_id}/probe?x={x}&y={y}&z={self.z}")
                self.probe_text.set(f"Voxel {x}, {y}, {self.z} • HU {value['hu']:.1f} • LPS {', '.join(f'{v:.2f}' for v in value['physical_lps_mm'])} mm")
            except (RuntimeError, KeyError, ValueError):
                self.probe_text.set("HU probe unavailable for this coordinate")
            return
        if not self.active_object():
            self.probe_text.set("Create a manual ROI or baseline before editing")
            return
        if tool.startswith("polygon"):
            self.polygon.append((x, y)); return
        self._push_undo(); self.drawing = True; self.last_point = (x, y); self.paint((x, y))

    def on_drag(self, event) -> None:
        if self.tool.get() == "pan":
            self.canvas.scan_dragto(event.x, event.y, gain=1); return
        if not self.drawing:
            return
        point = self.voxel_point(event); previous = self.last_point or point
        steps = max(1, int(np.hypot(point[0] - previous[0], point[1] - previous[1]) / 2))
        for step in range(1, steps + 1):
            x = round(previous[0] + (point[0] - previous[0]) * step / steps)
            y = round(previous[1] + (point[1] - previous[1]) * step / steps)
            self.paint((x, y))
        self.last_point = point; self.dirty = True; self.render()

    def on_release(self, _event) -> None:
        self.drawing = False; self.last_point = None

    def on_double_click(self, event) -> None:
        if not self.tool.get().startswith("polygon") or len(self.polygon) < 3:
            return
        self.polygon.append(self.voxel_point(event)); self._push_undo()
        plane = Image.new("1", (self.width, self.height), 0)
        ImageDraw.Draw(plane).polygon(self.polygon, fill=1)
        values = np.asarray(plane, dtype=bool).reshape(-1)
        add = self.tool.get() == "polygon add"
        self.mask[values] = 1 if add else 0
        self.dirty = True; self.polygon.clear(); self.render()

    def paint(self, point: tuple[int, int]) -> None:
        radius = max(1, int(self.brush_size.get()) // 2)
        y, x = np.ogrid[:self.height, :self.width]
        disk = (x - point[0]) ** 2 + (y - point[1]) ** 2 <= radius ** 2
        self.mask.reshape(self.height, self.width)[disk] = 0 if self.tool.get() == "eraser" else 1
        self.dirty = True

    def _push_undo(self) -> None:
        self.undo_stack.append(self.mask.copy()); self.undo_stack = self.undo_stack[-50:]; self.redo_stack.clear()

    def undo(self) -> None:
        if self.undo_stack:
            self.redo_stack.append(self.mask.copy()); self.mask = self.undo_stack.pop(); self.dirty = True; self.render()

    def redo(self) -> None:
        if self.redo_stack:
            self.undo_stack.append(self.mask.copy()); self.mask = self.redo_stack.pop(); self.dirty = True; self.render()

    def new_roi(self) -> None:
        if not self.series_id:
            return
        try:
            result = self.post_json(f"/series/{self.series_id}/roi", {})
            self.roi_id = result["id"]; self.object_type.set("roi"); self.mask_revision = result["revision"]
            self.populate_series_masks()
            self.roi_choice.set(next(label for label, value in self.roi_lookup.items() if value == self.roi_id))
            self.load_active_mask(); self.render(); self.probe_text.set("Manual ROI draft created • protocol UNVERIFIED")
        except (RuntimeError, KeyError, ValueError):
            messagebox.showerror("ROI", "Could not create an ROI draft.")

    def save_mask(self) -> None:
        object_id = self.active_object()
        if not object_id or not self.dirty:
            self.probe_text.set("No unsaved mask edits"); return
        packed = np.packbits(self.mask.astype(np.uint8), bitorder="little").tobytes()
        body = {"expected_revision": self.mask_revision,
                "slices": [{"z_index": self.z, "packed_bits_base64": base64.b64encode(packed).decode("ascii")} ]}
        kind = "roi" if self.object_type.get() == "roi" else f"segmentations/{object_id}/mask"
        path = f"/{kind}/{object_id}" if self.object_type.get() == "roi" else f"/{kind}"
        try:
            result = self.post_json(path, body, method="PUT")
            self.mask_revision = result["revision"]; self.dirty = False; self.render()
            self.probe_text.set(f"Saved immutable revision {self.mask_revision} • draft only")
            self.refresh_history()
        except (RuntimeError, KeyError, ValueError):
            messagebox.showerror("Save failed", "Mask revision was not saved. Reload the current revision and retry.")

    def run_baseline(self) -> None:
        if not self.series_id or not self.roi_id or not self.lower_hu.get() or not self.upper_hu.get():
            self.probe_text.set("Select a series and ROI; provide both HU limits explicitly")
            return
        try:
            result = self.post_json(f"/series/{self.series_id}/segmentations", {
                "roi_id": self.roi_id, "lower_hu": float(self.lower_hu.get()),
                "upper_hu": float(self.upper_hu.get()), "postprocessing": "none", "iterations": 1,
            })
            self.segmentation_id = result["id"]; self.object_type.set("segmentation")
            self.populate_series_masks()
            self.seg_choice.set(next(label for label, value in self.segmentation_lookup.items()
                                     if value == self.segmentation_id))
            self.mask_revision = result["revision"]; self.load_active_mask(); self.render()
            self.refresh_history()
            self.probe_text.set(f"EXPERIMENTAL • {result['voxel_count']} voxels • EAT accuracy unverified")
        except (RuntimeError, ValueError, KeyError):
            messagebox.showerror("Baseline", "Baseline could not run. Confirm ROI geometry and threshold bounds.")

    def review(self, action: str) -> None:
        object_id = self.active_object()
        if not object_id:
            self.review_text.set("Select an ROI or segmentation before review")
            return
        try:
            result = self.post_json("/reviews", {"object_type": self.object_type.get(),
                                                  "object_id": object_id, "action": action})
            self.review_text.set(f"{result['workflow_status']} • Expert {result['expert_status']} • {result['clinical_status']}")
            self.refresh_history()
        except (RuntimeError, KeyError, ValueError):
            self.review_text.set("Review action failed validation")

    def refresh_history(self) -> None:
        object_id = self.active_object()
        if not object_id:
            return
        kind = "roi" if self.object_type.get() == "roi" else "segmentations"
        try:
            result = self.get_json(f"/{kind}/{object_id}/history")
            self.history_list.delete(0, "end")
            for item in result["items"]:
                self.history_list.insert("end", f"{item['action']} • {item['created_at']}")
            reviews = self.get_json(f"/series/{self.series_id}/reviews")["items"]
            current = [item for item in reviews if item["object_id"] == object_id]
            if current:
                latest = current[-1]
                self.review_text.set(f"{latest['workflow_status']} • Expert {latest['expert_status']} • {latest['clinical_status']}")
        except (RuntimeError, KeyError, ValueError):
            self.history_list.delete(0, "end")

    def clear_edit(self) -> None:
        if not self.active_object() or self.mask.size != self.width * self.height:
            return
        self._push_undo(); self.mask[:] = 0; self.dirty = True; self.render()

    def export(self) -> None:
        object_id = self.active_object()
        if not object_id:
            return
        try:
            result = self.post_json("/exports", {"object_type": self.object_type.get(),
                                                  "object_id": object_id, "include_mask": True})
            data, _ = self.request(result["download_url"].replace("/api/v1", ""))
            target = filedialog.asksaveasfilename(defaultextension=".zip", filetypes=(("ZIP", "*.zip"),))
            if target:
                Path(target).write_bytes(data)
        except (RuntimeError, OSError, ValueError, KeyError):
            messagebox.showerror("Export", "Export could not be completed.")


def main() -> None:
    root = tk.Tk()
    CardioFatDesktop(root)
    root.mainloop()


if __name__ == "__main__":
    main()
