"""SQLite metadata and local image-file persistence for a single-user backend."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from collections import OrderedDict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import SimpleITK as sitk


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _id() -> str:
    return uuid.uuid4().hex


class Repository:
    """Persist derived volumes, immutable mask revisions, reviews, and exports."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self.db_path = self.root / "cardiofat.sqlite3"
        self.image_dir = self.root / "images"
        self.export_dir = self.root / "exports"
        self._image_cache: OrderedDict[str, sitk.Image] = OrderedDict()
        self._image_cache_limit = 2
        self._image_cache_lock = threading.RLock()
        self.image_dir.mkdir(parents=True, exist_ok=True)
        self.export_dir.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript(
                """
                PRAGMA journal_mode = WAL;
                CREATE TABLE IF NOT EXISTS studies (
                    id TEXT PRIMARY KEY, created_at TEXT NOT NULL, series_count INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS series (
                    id TEXT PRIMARY KEY, study_id TEXT NOT NULL REFERENCES studies(id),
                    volume_file TEXT NOT NULL, metadata_json TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS roi_objects (
                    id TEXT PRIMARY KEY, series_id TEXT NOT NULL REFERENCES series(id),
                    protocol_id TEXT, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS roi_revisions (
                    id TEXT PRIMARY KEY, roi_id TEXT NOT NULL REFERENCES roi_objects(id),
                    revision INTEGER NOT NULL, mask_file TEXT NOT NULL, metadata_json TEXT NOT NULL,
                    parent_id TEXT, created_at TEXT NOT NULL, UNIQUE(roi_id, revision)
                );
                CREATE TABLE IF NOT EXISTS segmentation_objects (
                    id TEXT PRIMARY KEY, series_id TEXT NOT NULL REFERENCES series(id),
                    roi_id TEXT NOT NULL REFERENCES roi_objects(id), config_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS segmentation_revisions (
                    id TEXT PRIMARY KEY, segmentation_id TEXT NOT NULL REFERENCES segmentation_objects(id),
                    revision INTEGER NOT NULL, mask_file TEXT NOT NULL, metadata_json TEXT NOT NULL,
                    parent_id TEXT, original INTEGER NOT NULL, created_at TEXT NOT NULL,
                    UNIQUE(segmentation_id, revision)
                );
                CREATE TABLE IF NOT EXISTS ai_inferences (
                    id TEXT PRIMARY KEY, series_id TEXT NOT NULL REFERENCES series(id),
                    model_id TEXT NOT NULL, device TEXT NOT NULL, status TEXT NOT NULL,
                    configuration_json TEXT NOT NULL, metadata_json TEXT NOT NULL,
                    mask_file TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reviews (
                    id TEXT PRIMARY KEY, series_id TEXT NOT NULL REFERENCES series(id),
                    object_type TEXT NOT NULL, object_id TEXT NOT NULL, action TEXT NOT NULL,
                    workflow_status TEXT NOT NULL, expert_status TEXT NOT NULL,
                    revision_id TEXT, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit (
                    id TEXT PRIMARY KEY, series_id TEXT NOT NULL REFERENCES series(id),
                    object_type TEXT NOT NULL, object_id TEXT NOT NULL, action TEXT NOT NULL,
                    revision_id TEXT, previous_revision_id TEXT, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS exports (
                    id TEXT PRIMARY KEY, object_type TEXT NOT NULL, object_id TEXT NOT NULL,
                    archive_file TEXT NOT NULL, metadata_json TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workbench_results (
                    id TEXT PRIMARY KEY, series_id TEXT NOT NULL REFERENCES series(id),
                    root_id TEXT NOT NULL, parent_id TEXT UNIQUE, revision INTEGER NOT NULL,
                    preview_nonce TEXT NOT NULL UNIQUE, mask_file TEXT NOT NULL,
                    report_json TEXT NOT NULL, created_at TEXT NOT NULL,
                    UNIQUE(root_id, revision)
                );
                """
            )
            audit_columns = {row["name"] for row in db.execute("PRAGMA table_info(audit)")}
            if "previous_revision_id" not in audit_columns:
                db.execute("ALTER TABLE audit ADD COLUMN previous_revision_id TEXT")

    def _file(self, relative: str) -> Path:
        candidate = (self.root / relative).resolve()
        if not candidate.is_relative_to(self.root):
            raise ValueError("Stored file reference is outside the configured storage root")
        return candidate

    def write_image(self, image: sitk.Image, *, prefix: str = "volume") -> str:
        relative = f"images/{prefix}-{_id()}.mha"
        sitk.WriteImage(image, str(self._file(relative)), useCompression=True)
        return relative

    def read_image(self, relative: str) -> sitk.Image:
        path = self._file(relative)
        key = str(path)
        with self._image_cache_lock:
            if key in self._image_cache:
                image = self._image_cache.pop(key)
                self._image_cache[key] = image
                return image
            image = sitk.ReadImage(str(path))
            self._image_cache[key] = image
            while len(self._image_cache) > self._image_cache_limit:
                self._image_cache.popitem(last=False)
            return image

    def add_study(self, study_id: str | None = None) -> str:
        study_id = study_id or _id()
        if not study_id.isalnum():
            raise ValueError("Internal study identifier is invalid")
        self._file(f"studies/{study_id}/.workspace").parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("INSERT INTO studies(id, created_at) VALUES (?, ?)", (study_id, _now()))
        return study_id

    def add_series(self, study_id: str, image: sitk.Image, metadata: dict[str, Any]) -> str:
        if not study_id.isalnum():
            raise ValueError("Internal study identifier is invalid")
        series_id = _id()
        relative = f"studies/{study_id}/series/{series_id}.mha"
        destination = self._file(relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        sitk.WriteImage(image, str(destination), useCompression=True)
        with self._connect() as db:
            db.execute("INSERT INTO series VALUES (?, ?, ?, ?, ?)",
                       (series_id, study_id, relative, json.dumps(metadata), _now()))
            db.execute("UPDATE studies SET series_count = series_count + 1 WHERE id = ?", (study_id,))
        return series_id

    @staticmethod
    def _row(row: sqlite3.Row | None) -> dict[str, Any] | None:
        return dict(row) if row else None

    def list_studies(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            return [dict(row) for row in db.execute(
                "SELECT id, created_at, series_count FROM studies ORDER BY created_at DESC")]

    def get_study(self, study_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT id, created_at, series_count FROM studies WHERE id=?", (study_id,)).fetchone()
            return self._row(row)

    def list_series(self, study_id: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT id, study_id, metadata_json, created_at FROM series"
        args: tuple[Any, ...] = ()
        if study_id:
            query += " WHERE study_id=?"
            args = (study_id,)
        query += " ORDER BY created_at, id"
        with self._connect() as db:
            rows = db.execute(query, args).fetchall()
        return [self._public_series(row) for row in rows]

    @staticmethod
    def _public_series(row: sqlite3.Row) -> dict[str, Any]:
        return {"id": row["id"], "study_id": row["study_id"],
                **json.loads(row["metadata_json"]), "created_at": row["created_at"]}

    def get_series(self, series_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM series WHERE id=?", (series_id,)).fetchone()
        if not row:
            return None
        return {**self._public_series(row), "volume_file": row["volume_file"]}

    def _add_audit(self, db: sqlite3.Connection, series_id: str, object_type: str,
                   object_id: str, action: str, revision_id: str | None,
                   previous_revision_id: str | None = None) -> None:
        db.execute("INSERT INTO audit(id, series_id, object_type, object_id, action, revision_id, "
                   "previous_revision_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (_id(), series_id, object_type, object_id, action, revision_id,
                    previous_revision_id, _now()))

    def create_roi(self, series_id: str, mask: sitk.Image, protocol_id: str | None) -> dict[str, Any]:
        roi_id, revision_id = _id(), _id()
        mask_file = self.write_image(mask, prefix="roi")
        now = _now()
        metadata = {"source": "MANUAL", "creation_method": "human-review", "protocol_id": protocol_id,
                    "review_status": "PENDING_REVIEW", "protocol_status": "UNVERIFIED", "draft": True}
        with self._connect() as db:
            db.execute("INSERT INTO roi_objects VALUES (?, ?, ?, ?)", (roi_id, series_id, protocol_id, now))
            db.execute("INSERT INTO roi_revisions VALUES (?, ?, 1, ?, ?, NULL, ?)",
                       (revision_id, roi_id, mask_file, json.dumps(metadata), now))
            self._add_audit(db, series_id, "roi", roi_id, "CREATE_DRAFT", revision_id)
        return {"id": roi_id, "revision_id": revision_id, "revision": 1,
                "workflow_status": "DRAFT", "expert_status": "UNVERIFIED"}

    def get_roi(self, roi_id: str, *, revision: int | None = None) -> dict[str, Any] | None:
        with self._connect() as db:
            obj = db.execute("SELECT * FROM roi_objects WHERE id=?", (roi_id,)).fetchone()
            if not obj:
                return None
            if revision is None:
                row = db.execute("SELECT * FROM roi_revisions WHERE roi_id=? ORDER BY revision DESC LIMIT 1",
                                 (roi_id,)).fetchone()
            else:
                row = db.execute("SELECT * FROM roi_revisions WHERE roi_id=? AND revision=?",
                                 (roi_id, revision)).fetchone()
        return ({"id": roi_id, "series_id": obj["series_id"], "protocol_id": obj["protocol_id"],
                 "revision": row["revision"], "revision_id": row["id"],
                 "metadata": json.loads(row["metadata_json"]), "mask_file": row["mask_file"],
                 "created_at": row["created_at"]} if row else None)

    def list_rois(self, series_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT id FROM roi_objects WHERE series_id=? ORDER BY created_at",
                              (series_id,)).fetchall()
        return [record for row in rows if (record := self.get_roi(row["id"])) is not None]

    def add_roi_revision(self, roi_id: str, mask: sitk.Image, expected_revision: int,
                         metadata: dict[str, Any]) -> dict[str, Any]:
        current = self.get_roi(roi_id)
        if not current:
            raise KeyError("ROI not found")
        if current["revision"] != expected_revision:
            raise RuntimeError("Revision conflict")
        revision_id, next_revision, now = _id(), expected_revision + 1, _now()
        mask_file = self.write_image(mask, prefix="roi")
        with self._connect() as db:
            db.execute("INSERT INTO roi_revisions VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (revision_id, roi_id, next_revision, mask_file, json.dumps(metadata),
                        current["revision_id"], now))
            self._add_audit(db, current["series_id"], "roi", roi_id, "SAVE_REVISION",
                            revision_id, current["revision_id"])
        return {"id": roi_id, "revision_id": revision_id, "revision": next_revision,
                "workflow_status": "DRAFT", "expert_status": "UNVERIFIED"}

    def create_segmentation(self, series_id: str, roi_id: str, mask: sitk.Image,
                            config: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
        segmentation_id, revision_id, now = _id(), _id(), _now()
        mask_file = self.write_image(mask, prefix="segmentation")
        metadata = {**result, "is_original": True, "review_status": "EXPERIMENTAL"}
        with self._connect() as db:
            db.execute("INSERT INTO segmentation_objects VALUES (?, ?, ?, ?, ?)",
                       (segmentation_id, series_id, roi_id, json.dumps(config), now))
            db.execute("INSERT INTO segmentation_revisions VALUES (?, ?, 1, ?, ?, NULL, 1, ?)",
                       (revision_id, segmentation_id, mask_file, json.dumps(metadata), now))
            self._add_audit(db, series_id, "segmentation", segmentation_id, "CREATE_BASELINE", revision_id)
        return {"id": segmentation_id, "revision_id": revision_id, "revision": 1,
                "review_status": "EXPERIMENTAL", **result}

    def get_segmentation(self, segmentation_id: str, *, revision: int | None = None) -> dict[str, Any] | None:
        with self._connect() as db:
            obj = db.execute("SELECT * FROM segmentation_objects WHERE id=?", (segmentation_id,)).fetchone()
            if not obj:
                return None
            if revision is None:
                row = db.execute("SELECT * FROM segmentation_revisions WHERE segmentation_id=? ORDER BY revision DESC LIMIT 1",
                                 (segmentation_id,)).fetchone()
            else:
                row = db.execute("SELECT * FROM segmentation_revisions WHERE segmentation_id=? AND revision=?",
                                 (segmentation_id, revision)).fetchone()
        return ({"id": segmentation_id, "series_id": obj["series_id"], "roi_id": obj["roi_id"],
                 "config": json.loads(obj["config_json"]), "revision": row["revision"],
                 "revision_id": row["id"], "metadata": json.loads(row["metadata_json"]),
                 "mask_file": row["mask_file"], "is_original": bool(row["original"]),
                 "created_at": row["created_at"]} if row else None)

    def list_segmentations(self, series_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT id FROM segmentation_objects WHERE series_id=? ORDER BY created_at",
                              (series_id,)).fetchall()
        return [record for row in rows if (record := self.get_segmentation(row["id"])) is not None]

    def create_ai_inference(self, series_id: str, model_id: str, device: str,
                            configuration: dict[str, Any]) -> dict[str, Any]:
        inference_id, now = _id(), _now()
        metadata = {"inference_status": "PENDING", "review_status": "PENDING_REVIEW",
                    "expert_status": "UNVERIFIED", "clinical_status": "NOT_VALIDATED"}
        from cardiofat.inference.progress import progress_record

        metadata["progress"] = progress_record("QUEUED")
        with self._connect() as db:
            db.execute("INSERT INTO ai_inferences VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)",
                       (inference_id, series_id, model_id, device, "PENDING",
                        json.dumps(configuration), json.dumps(metadata), now, now))
        return {"id": inference_id, "series_id": series_id, "model_id": model_id,
                "device": device, "status": "PENDING", "metadata": metadata,
                "created_at": now, "updated_at": now}

    def update_ai_inference(self, inference_id: str, status: str, metadata: dict[str, Any],
                            mask: sitk.Image | None = None) -> dict[str, Any] | None:
        if status not in {"RUNNING", "COMPLETED", "FAILED"}:
            raise ValueError("Invalid inference status transition")
        current = self.get_ai_inference(inference_id)
        if not current or current["status"] not in {"PENDING", "RUNNING"}:
            return None
        mask_file = current.get("mask_file")
        if mask is not None:
            if current["status"] != "RUNNING" or status != "COMPLETED" or mask_file:
                raise ValueError("Inference mask can only be stored once on completion")
            relative = f"ai-inferences/{inference_id}/mask.mha"
            destination = self._file(relative)
            destination.parent.mkdir(parents=True, exist_ok=False)
            sitk.WriteImage(mask, str(destination), useCompression=True)
            mask_file = relative
        now = _now()
        merged = {**current["metadata"], **metadata, "inference_status": status,
                  "clinical_status": "NOT_VALIDATED"}
        with self._connect() as db:
            db.execute("UPDATE ai_inferences SET status=?, metadata_json=?, mask_file=?, updated_at=? WHERE id=?",
                       (status, json.dumps(merged), mask_file, now, inference_id))
        return self.get_ai_inference(inference_id)

    def get_ai_inference(self, inference_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM ai_inferences WHERE id=?", (inference_id,)).fetchone()
        if not row:
            return None
        return {"id": row["id"], "series_id": row["series_id"], "model_id": row["model_id"],
                "device": row["device"], "status": row["status"],
                "configuration": json.loads(row["configuration_json"]),
                "metadata": json.loads(row["metadata_json"]), "mask_file": row["mask_file"],
                "created_at": row["created_at"], "updated_at": row["updated_at"]}

    def list_ai_inferences(self, series_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT id FROM ai_inferences WHERE series_id=? ORDER BY created_at", (series_id,))
            ids = [row["id"] for row in rows]
        return [record for item in ids if (record := self.get_ai_inference(item)) is not None]

    def add_segmentation_revision(self, segmentation_id: str, mask: sitk.Image,
                                  expected_revision: int, metadata: dict[str, Any]) -> dict[str, Any]:
        current = self.get_segmentation(segmentation_id)
        if not current:
            raise KeyError("Segmentation not found")
        if current["revision"] != expected_revision:
            raise RuntimeError("Revision conflict")
        revision_id, next_revision, now = _id(), expected_revision + 1, _now()
        mask_file = self.write_image(mask, prefix="segmentation-edit")
        metadata = {**metadata, "is_original": False, "review_status": "PENDING_REVIEW"}
        with self._connect() as db:
            db.execute("INSERT INTO segmentation_revisions VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
                       (revision_id, segmentation_id, next_revision, mask_file, json.dumps(metadata),
                        current["revision_id"], now))
            self._add_audit(db, current["series_id"], "segmentation", segmentation_id,
                            "SAVE_EDITED_REVISION", revision_id, current["revision_id"])
        return {"id": segmentation_id, "revision_id": revision_id, "revision": next_revision,
                "is_original": False, **metadata}

    def add_review(self, series_id: str, object_type: str, object_id: str, action: str,
                   revision_id: str | None) -> dict[str, Any]:
        workflow = {"BEGIN_REVIEW": "IN_REVIEW", "ACCEPT": "ACCEPTED_FOR_WORKFLOW",
                    "REJECT": "REJECTED", "REQUEST_REVISION": "REVISION_REQUESTED",
                    "SAVE_DRAFT": "DRAFT"}[action]
        review_id, now = _id(), _now()
        with self._connect() as db:
            db.execute("INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?, 'UNVERIFIED', ?, ?)",
                       (review_id, series_id, object_type, object_id, action, workflow, revision_id, now))
            self._add_audit(db, series_id, object_type, object_id, action, revision_id)
        return {"id": review_id, "series_id": series_id, "object_type": object_type,
                "object_id": object_id, "action": action, "workflow_status": workflow,
                "expert_status": "UNVERIFIED", "clinical_status": "NOT_VALIDATED",
                "revision_id": revision_id, "created_at": now}

    def get_workflow_status(self, object_type: str, object_id: str) -> str:
        with self._connect() as db:
            row = db.execute("SELECT workflow_status FROM reviews WHERE object_type=? AND object_id=? "
                             "ORDER BY created_at DESC, id DESC LIMIT 1", (object_type, object_id)).fetchone()
        return str(row["workflow_status"]) if row else "DRAFT"

    def get_review(self, review_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM reviews WHERE id=?", (review_id,)).fetchone()
        result = self._row(row)
        if result:
            result["clinical_status"] = "NOT_VALIDATED"
        return result

    def list_reviews(self, series_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM reviews WHERE series_id=? ORDER BY created_at", (series_id,))
        result = [dict(row) for row in rows]
        for item in result:
            item["clinical_status"] = "NOT_VALIDATED"
        return result

    def list_object_reviews(self, series_id: str, object_type: str, object_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM reviews WHERE series_id=? AND object_type=? AND object_id=? "
                              "ORDER BY created_at", (series_id, object_type, object_id)).fetchall()
        result = [dict(row) for row in rows]
        for item in result:
            item["clinical_status"] = "NOT_VALIDATED"
        return result

    def list_audit(self, series_id: str, object_type: str, object_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT action, revision_id, previous_revision_id, created_at FROM audit "
                              "WHERE series_id=? AND object_type=? AND object_id=? ORDER BY created_at",
                              (series_id, object_type, object_id))
            return [dict(row) for row in rows]

    def add_export(self, export_id: str, object_type: str, object_id: str,
                   archive_file: str, metadata: dict[str, Any]) -> None:
        with self._connect() as db:
            db.execute("INSERT INTO exports VALUES (?, ?, ?, ?, ?, ?)",
                       (export_id, object_type, object_id, archive_file, json.dumps(metadata), _now()))

    def get_export(self, export_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM exports WHERE id=?", (export_id,)).fetchone()
        if not row:
            return None
        return {"id": row["id"], "object_type": row["object_type"],
                "object_id": row["object_id"], "metadata": json.loads(row["metadata_json"]),
                "created_at": row["created_at"], "archive_file": row["archive_file"]}
