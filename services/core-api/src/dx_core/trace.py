# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Trace one report figure back to its source data (principle iii of the brief, carried to the screen).

The figure is "threshold incidents handled": incident workflow runs started by a device reading above its limit
(`ot.py`) that ended `succeeded`. For each of them this module answers, from data Core already keeps:

- which device and which reading opened it: the twin's version at the moment of the breach, who wrote it (the MQTT
  bridge or a service over HTTP) and the MQTT topic it came from;
- which lake export carried the run and that twin version to Parquet, and whether the row is really in the file:
  the file is read back with DuckDB and its SHA-256 compared with the one recorded at export;
- what the data-quality checks of that export said: rows, empty cells, duplicate ids.

Nothing here writes. A run not exported yet (still open, or closed after the last export) says so instead of
guessing a file.
"""

import hashlib
import os
import tempfile
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import ot
from .lake import _utc
from .models import LineageEvent, Record, RecordVersion, Resource, Run, Workflow

HANDLED = "succeeded"
CLOSED = ("succeeded", "failed", "cancelled")
# Columns whose emptiness would make a row useless for tracing; their null counts are reported as "missing".
KEY_COLUMNS = {"workflow_runs": ("id", "external_key", "state"), "record_versions": ("id", "record_id", "revision")}


class _Lake:
    """Reads lake files once per request and answers "is this id in that file"."""

    def __init__(self, store, bucket: str):
        self.store, self.bucket, self.files = store, bucket, {}

    def _load(self, key: str) -> dict:
        if key not in self.files:
            try:
                data = self.store.get(key, bucket=self.bucket)
            except Exception:  # deleted or unreachable: reported, not raised
                self.files[key] = {"data": None, "sha256": None}
            else:
                self.files[key] = {"data": data, "sha256": hashlib.sha256(data).hexdigest()}
        return self.files[key]

    def contains(self, key: str, row_id: str) -> tuple[bool | None, str | None]:
        """(whether the row is in the file, the file's SHA-256 as read now). The first is None when the file is gone
        or no longer readable as Parquet; the second is None when it is gone."""
        import duckdb

        loaded = self._load(key)
        if loaded["data"] is None:
            return None, None
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "part.parquet")
            with open(path, "wb") as handle:
                handle.write(loaded["data"])
            con = duckdb.connect()
            try:
                found = con.execute(f"SELECT count(*) FROM read_parquet('{path}') WHERE id = ?", [row_id]).fetchone()[0]
            except duckdb.Error:  # not a readable Parquet file any more: the checksum says what happened
                return None, loaded["sha256"]
            finally:
                con.close()
        return found > 0, loaded["sha256"]


def _exports(db: Session, dataset: str) -> list[LineageEvent]:
    return list(
        db.scalars(
            select(LineageEvent)
            .where(LineageEvent.job == f"lake.export.{dataset}", LineageEvent.event_type == "COMPLETE")
            .order_by(LineageEvent.created_at, LineageEvent.id)
        )
    )


def _quality(dataset: str, output: dict) -> dict:
    facets = output.get("facets") or {}
    metrics = facets.get("dataQualityMetrics") or {}
    columns = metrics.get("columnMetrics") or {}
    rows = metrics.get("rowCount")
    distinct_ids = (columns.get("id") or {}).get("distinctCount")
    return {
        "rows": rows,
        "missing": {name: (columns.get(name) or {}).get("nullCount", 0) for name in KEY_COLUMNS[dataset]},
        "duplicate_ids": (rows - distinct_ids) if rows is not None and distinct_ids is not None else None,
        "assertions": (facets.get("dataQualityAssertions") or {}).get("assertions", []),
        "freshness": facets.get("desktiny_freshness"),
    }


def _locate(exports: list[LineageEvent], lake: _Lake, dataset: str, row_id: str, stamp: datetime) -> dict | None:
    """The export that carried this row: the first one whose watermark reached the row's stamp and that wrote the
    row's month, confirmed by reading the file. A row committed late can land in a later export; those are tried
    next (a handful at most)."""
    month = stamp.strftime("%Y-%m")
    tried = 0
    for event in exports:
        mark = (event.facets or {}).get("desktiny_watermark")
        if not mark or datetime.fromisoformat(mark) < stamp:
            continue
        for output in event.outputs or []:
            if f"/month={month}/" not in output["name"]:
                continue
            tried += 1
            found, sha_now = lake.contains(output["name"], row_id)
            recorded = ((output.get("facets") or {}).get("desktiny_checksum") or {}).get("sha256")
            if found or found is None or tried >= 5:
                return {
                    "export_run_id": event.run_id,
                    "exported_at": _utc(event.created_at).isoformat(),
                    "file": f"{output['namespace']}/{output['name']}",
                    "key": output["name"],
                    "found_in_file": found,
                    "sha256_recorded": recorded,
                    "sha256_matches": None if sha_now is None else sha_now == recorded,
                    "quality": _quality(dataset, output),
                }
    return None


def incidents(db: Session, store, settings, days: int = 90) -> dict:
    application, name = settings.ot_application, settings.ot_incident_workflow
    since = datetime.now(UTC) - timedelta(days=days)
    workflow_ids = list(
        db.scalars(select(Workflow.id).where(Workflow.application == application, Workflow.name == name))
    ) if name else []
    runs = list(
        db.scalars(
            select(Run)
            .where(Run.application == application, Run.external_key.like("ot:%"), Run.created_at >= since)
            .where(Run.workflow_id.in_(workflow_ids) if workflow_ids else Run.external_key.like("ot:%"))
            .order_by(Run.created_at.desc())
        )
    )
    lake = _Lake(store, settings.s3_lake_bucket)
    run_exports, version_exports = _exports(db, "workflow_runs"), _exports(db, "record_versions")
    items = []
    for run in runs:
        _, device, revision = run.external_key.split(":", 2)
        kind = f"device_twin:{device}"
        twin = db.scalar(
            select(Record)
            .join(Resource, Resource.id == Record.resource_id)
            .where(Resource.application == application, Resource.kind == kind)
        )
        version = (
            db.scalar(
                select(RecordVersion).where(
                    RecordVersion.record_id == twin.id, RecordVersion.revision == int(revision)
                )
            )
            if twin and revision.isdigit()
            else None
        )
        closed = run.state in CLOSED
        source = None
        if version is not None:
            payload = version.payload or {}
            source = {
                "record_id": twin.id,
                "revision": version.revision,
                "version_id": version.id,
                "observed_at": payload.get("observed_at"),
                "readings": payload.get("readings", {}),
                "written_by": version.author,
                # how the reading came in, from who wrote the version: the MQTT bridge, the demo's direct call, or
                # a service over HTTP. Only the bridge read it from a broker topic.
                "via": {ot.SUBJECT: "mqtt", ot.DIRECT: "direct"}.get(version.author, "http"),
                "topic": ot.TOPIC.format(device=device) if version.author == ot.SUBJECT else None,
                "lake": _locate(version_exports, lake, "record_versions", version.id, _utc(version.created_at)),
            }
        items.append(
            {
                "run_id": run.id,
                "state": run.state,
                "handled": run.state == HANDLED,
                "opened_at": _utc(run.created_at).isoformat(),
                "closed_at": _utc(run.updated_at).isoformat() if closed else None,
                "device": device,
                "breaches": (run.input or {}).get("breaches", []),
                "readings": (run.input or {}).get("readings", {}),
                "limits": {k: v for k, v in ot.limits(settings).items() if k in (run.input or {}).get("breaches", [])},
                "source": source,
                # only closed runs are exported (lake.TERMINAL); the stamp is the closing time
                "lake": _locate(run_exports, lake, "workflow_runs", run.id, _utc(run.updated_at)) if closed else None,
            }
        )
    handled = [i for i in items if i["handled"]]
    return {
        "metric": {
            "name": "Sự cố vượt ngưỡng đã xử lý",
            "value": len(handled),
            "open": sum(i["state"] not in CLOSED for i in items),
            "not_handled": sum(i["state"] in CLOSED and not i["handled"] for i in items),
            "period_days": days,
            "workflow": name or None,
            "definition": (
                "Số lượt chạy quy trình sự cố do số đo vượt ngưỡng mở ra trong kỳ và đã kết thúc thành công. "
                "Lượt đang mở, thất bại hoặc bị hủy không tính."
            ),
        },
        "traced": {
            "with_source": sum(i["source"] is not None for i in handled),
            "in_lake": sum(bool(i["lake"] and i["lake"]["found_in_file"]) for i in handled),
        },
        "items": items,
        "as_of": datetime.now(UTC).isoformat(),
    }
