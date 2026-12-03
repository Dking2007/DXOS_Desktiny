# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Data lake export and lineage (principles i and iii of the brief).

History leaves PostgreSQL as Parquet files in a separate bucket, so analysis reads the lake and never the OLTP
database. Each export is incremental (a watermark per dataset), writes one file per month of data, and a
manifest listing every file with its SHA-256. Manifests are chained (each names the previous one's hash) and carry
the head of every audit hash chain, so the audit log can be checked against a copy the database admin cannot edit.

Every export also records an OpenLineage-shaped run event: the job, the table it read, the files it wrote, and
data-quality facets (row count, nulls and distinct values per column, uniqueness of `id`, freshness).
Rows are not deleted from PostgreSQL here; retention in the database stays a separate decision.
"""

import hashlib
import json
import os
import tempfile
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from dx_platform.database import uid, utcnow
from sqlalchemy import select
from sqlalchemy.orm import Session

from .audit_chain import verify_chain
from .models import Audit, LineageEvent, RecordVersion, Run

NAMESPACE = "desktiny"
SOURCE = "postgres://dx_core"
LATEST = "_manifests/latest.json"
TERMINAL = ("succeeded", "failed", "cancelled")
# Each export reads back this far before the last watermark: a row stamped at the same moment, or committed later by a
# transaction that began earlier, still lands in the lake. Rows already exported in that window are remembered by
# (id, stamp) in the lineage event, so reading back never exports them twice.
OVERLAP = timedelta(minutes=5)

# dataset -> (model, watermark column, [(column, duckdb type)])
DATASETS = {
    "audit_logs": (
        Audit,
        "created_at",
        [("id", "VARCHAR"), ("application", "VARCHAR"), ("actor", "VARCHAR"), ("action", "VARCHAR"),
         ("resource_id", "VARCHAR"), ("seq", "BIGINT"), ("entry_hash", "VARCHAR"), ("detail", "JSON"),
         ("created_at", "TIMESTAMPTZ")],
    ),
    "record_versions": (
        RecordVersion,
        "created_at",
        [("id", "VARCHAR"), ("record_id", "VARCHAR"), ("revision", "BIGINT"), ("author", "VARCHAR"),
         ("payload", "JSON"), ("created_at", "TIMESTAMPTZ")],
    ),
    "workflow_runs": (
        Run,
        "updated_at",
        [("id", "VARCHAR"), ("application", "VARCHAR"), ("workflow_id", "VARCHAR"), ("external_key", "VARCHAR"),
         ("state", "VARCHAR"), ("created_at", "TIMESTAMPTZ"), ("updated_at", "TIMESTAMPTZ")],
    ),
}


def _utc(moment: datetime | None) -> datetime | None:
    if moment is not None and moment.tzinfo is None:  # SQLite drops tzinfo; values are stored as UTC
        moment = moment.replace(tzinfo=UTC)
    return moment


def _value(row, column, kind):
    value = getattr(row, column)
    if kind == "JSON":
        return json.dumps(value or {}, ensure_ascii=False, sort_keys=True)
    if kind == "TIMESTAMPTZ":
        return _utc(value)
    return value


def to_parquet(columns: list[tuple[str, str]], rows: list[tuple]) -> bytes:
    import duckdb  # imported here: only export and lake queries need it

    con = duckdb.connect()
    try:
        con.execute("CREATE TABLE t (" + ", ".join(f'"{name}" {kind}' for name, kind in columns) + ")")
        if rows:
            con.executemany(f"INSERT INTO t VALUES ({', '.join('?' * len(columns))})", rows)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "part.parquet")
            con.execute(f"COPY t TO '{path}' (FORMAT parquet, COMPRESSION zstd)")
            with open(path, "rb") as handle:
                return handle.read()
    finally:
        con.close()


def quality(columns: list[tuple[str, str]], rows: list[tuple], stamp_index: int) -> dict:
    """OpenLineage `dataQualityMetrics` and `dataQualityAssertions` facets for one output."""
    metrics = {}
    for index, (name, _) in enumerate(columns):
        values = [row[index] for row in rows]
        metrics[name] = {
            "nullCount": sum(v is None for v in values),
            "distinctCount": len({v for v in values if v is not None}),
        }
    ids = [row[0] for row in rows]
    stamps = [row[stamp_index] for row in rows if row[stamp_index] is not None]
    return {
        "dataQualityMetrics": {"rowCount": len(rows), "columnMetrics": metrics},
        "dataQualityAssertions": {
            "assertions": [
                {"assertion": "not_null", "column": "id", "success": metrics["id"]["nullCount"] == 0},
                {"assertion": "unique", "column": "id", "success": len(set(ids)) == len(ids)},
            ]
        },
        "desktiny_freshness": {
            "oldest": min(stamps).isoformat() if stamps else None,
            "newest": max(stamps).isoformat() if stamps else None,
        },
    }


def last_export(db: Session, dataset: str) -> tuple[datetime | None, dict[str, str] | None]:
    """The watermark of the last export of `dataset`, and the rows it exported near that mark: {id: stamp}.
    None instead of the rows when that export was written by a version that did not record them (before #51)."""
    events = db.scalars(
        select(LineageEvent)
        .where(LineageEvent.job == f"lake.export.{dataset}", LineageEvent.event_type == "COMPLETE")
        .order_by(LineageEvent.created_at.desc())
        .limit(1)
    )
    event = next(iter(events), None)
    facets = (event.facets or {}) if event else {}
    mark = facets.get("desktiny_watermark")
    recent = facets.get("desktiny_recent")
    return (datetime.fromisoformat(mark) if mark else None), (dict(recent) if recent is not None else None)


def latest_manifest(store, bucket: str) -> dict | None:
    try:
        return json.loads(store.get(LATEST, bucket=bucket))
    except Exception:  # no export yet, or the lake is unreachable: callers treat it as "no anchor"
        return None


def export(db: Session, store, settings, now: datetime | None = None) -> dict:
    """Push new history to the lake. Safe to repeat: nothing new means no file and no event."""
    bucket, now = settings.s3_lake_bucket, now or utcnow()
    run_id = uid()
    files, events = [], []
    for dataset, (model, mark_column, columns) in DATASETS.items():
        mark_attr = getattr(model, mark_column)

        def stamp(row, column=mark_column):
            return _utc(getattr(row, column)).isoformat()

        stmt = select(model).order_by(mark_attr, model.id)
        since, recent = last_export(db, dataset)
        if since is not None and recent is None:
            # The last export predates the overlap: it did not record what it wrote near its mark, so reading back
            # would export those rows again. Filter as it did, once; from this export on the overlap applies.
            stmt, recent = stmt.where(mark_attr > since), {}
        elif since is not None:
            stmt = stmt.where(mark_attr > since - OVERLAP)
        recent = recent or {}
        if model is Run:
            stmt = stmt.where(Run.state.in_(TERMINAL))
        # skip what the last exports already wrote; the same id with a new stamp (a run updated since) is new data
        rows = [row for row in db.scalars(stmt) if recent.get(row.id) != stamp(row)]
        if not rows:
            continue
        stamp_index = [name for name, _ in columns].index(mark_column)
        by_month = defaultdict(list)
        for row in rows:
            values = tuple(_value(row, name, kind) for name, kind in columns)
            by_month[values[stamp_index].strftime("%Y-%m")].append(values)
        outputs = []
        for month, values in sorted(by_month.items()):
            data = to_parquet(columns, values)
            key = f"{dataset}/month={month}/part-{run_id}.parquet"
            store.put(key, data, "application/vnd.apache.parquet", bucket=bucket)
            sha = hashlib.sha256(data).hexdigest()
            files.append({"dataset": dataset, "key": key, "rows": len(values), "sha256": sha})
            outputs.append(
                {
                    "namespace": f"s3://{bucket}",
                    "name": key,
                    "facets": {**quality(columns, values, stamp_index), "desktiny_checksum": {"sha256": sha}},
                }
            )
        newest = max([_utc(getattr(row, mark_column)) for row in rows] + ([since] if since else []))
        floor = newest - OVERLAP
        recent = {i: s for i, s in {**recent, **{row.id: stamp(row) for row in rows}}.items()
                  if datetime.fromisoformat(s) >= floor}
        events.append(
            LineageEvent(
                application=NAMESPACE,
                job=f"lake.export.{dataset}",
                run_id=run_id,
                event_type="COMPLETE",
                inputs=[{"namespace": SOURCE, "name": model.__tablename__}],
                outputs=outputs,
                facets={"desktiny_watermark": newest.isoformat(), "desktiny_recent": recent, "rows": len(rows)},
                created_at=now,
            )
        )
    if not files:
        return {"run_id": None, "files": [], "message": "Không có dữ liệu mới."}
    applications = db.scalars(select(Audit.application).where(Audit.seq.is_not(None)).distinct())
    previous = latest_manifest(store, bucket)
    manifest = {
        "run_id": run_id,
        "created_at": now.isoformat(),
        "previous_sha256": previous.get("sha256") if previous else None,
        "files": files,
        "audit_heads": {app: verify_chain(db, app)["head"] for app in sorted(applications)},
    }
    body = json.dumps(manifest, ensure_ascii=False, sort_keys=True).encode()
    manifest["sha256"] = hashlib.sha256(body).hexdigest()
    store.put(f"_manifests/{run_id}.json", body, "application/json", bucket=bucket)
    store.put(LATEST, json.dumps(manifest, ensure_ascii=False).encode(), "application/json", bucket=bucket)
    for event in events:
        db.add(event)
    db.commit()
    return {"run_id": run_id, "files": files, "manifest_sha256": manifest["sha256"]}


def anchors(store, settings) -> list[dict]:
    """Every manifest as first written, oldest first.

    `latest.json` is rewritten at each export, so someone holding the storage keys can put a false one there.
    Under Object Lock the first version of `<run_id>.json` can be neither changed nor removed, only covered by a
    newer version or a delete marker: read that first version, not what the key answers today.
    """
    bucket, prefix = settings.s3_lake_bucket, "_manifests/"
    if settings.storage_backend == "local":
        bodies = [store.get(key, bucket=bucket) for key in store.keys(prefix, bucket=bucket) if key != LATEST]
    else:
        first: dict[str, dict] = {}
        pages = store.client.get_paginator("list_object_versions").paginate(Bucket=bucket, Prefix=prefix)
        for page in pages:  # a key's versions come newest first, so the last one seen is the original
            for version in page.get("Versions", []):
                first[version["Key"]] = version
        first.pop(LATEST, None)
        bodies = [
            store.client.get_object(Bucket=bucket, Key=key, VersionId=version["VersionId"])["Body"].read()
            for key, version in first.items()
        ]
    return sorted((json.loads(body) for body in bodies), key=lambda manifest: manifest["created_at"])


def check_anchor(db: Session, store, settings, application: str) -> dict | None:
    """Compare the audit chain with every head copied to the lake, not only the last one.

    `verify_chain` catches a row edited with SQL; this also catches a table rewritten with every hash
    recomputed, because the copies in the lake keep the old heads. Adding a false manifest does not help: the
    earlier ones still disagree. Returns the first head that disagrees, or the newest one when all agree.
    """
    try:
        manifests = anchors(store, settings)
    except Exception:  # noqa: BLE001 - the lake is unreachable or has no bucket yet: no anchor to compare with
        return None
    heads = [(item["run_id"], item["audit_heads"][application]) for item in manifests
             if (item.get("audit_heads") or {}).get(application)]
    if not heads:
        return None
    rows = db.execute(
        select(Audit.seq, Audit.entry_hash).where(
            Audit.application == application, Audit.seq.in_({head["seq"] for _, head in heads})
        )
    )
    current = {row.seq: row.entry_hash for row in rows}
    wrong = next(((run, head) for run, head in heads if current.get(head["seq"]) != head["entry_hash"]), None)
    run_id, head = wrong or heads[-1]
    return {"manifest": run_id, "seq": head["seq"], "ok": wrong is None, "checked": len(heads)}


def lock_status(store, settings) -> dict | None:
    """The lake bucket's write-once rule (S3 Object Lock), or None when storage has none (local disk, plain S3)."""
    if settings.storage_backend == "local":
        return None
    try:
        rule = store.client.get_object_lock_configuration(Bucket=settings.s3_lake_bucket)["ObjectLockConfiguration"]
    except Exception:  # noqa: BLE001 - no lock configured, or a backend without Object Lock
        return None
    retention = rule.get("Rule", {}).get("DefaultRetention", {})
    return {"enabled": rule.get("ObjectLockEnabled") == "Enabled", "mode": retention.get("Mode"),
            "days": retention.get("Days")}


def try_erase_manifest(store, settings, run_id: str) -> str:
    """Try to delete the stored version of one manifest, as an attacker holding the storage keys would.
    Returns the storage's answer: 'refused' under Object Lock, 'deleted' otherwise (only call this in a demo)."""
    key = f"_manifests/{run_id}.json"
    versions = store.client.list_object_versions(Bucket=settings.s3_lake_bucket, Prefix=key).get("Versions", [])
    version = next((v["VersionId"] for v in versions if v["Key"] == key), None)
    try:
        store.client.delete_object(Bucket=settings.s3_lake_bucket, Key=key, **({"VersionId": version} if version else {}))
    except Exception as exc:  # noqa: BLE001 - botocore ClientError AccessDenied is the expected answer
        return "refused" if "AccessDenied" in str(exc) or "retention" in str(exc).lower() else f"error: {exc}"
    return "deleted"


def lineage_graph(db: Session, limit: int = 200) -> dict:
    events = list(db.scalars(select(LineageEvent).order_by(LineageEvent.created_at.desc()).limit(limit)))
    nodes, edges = {}, set()
    for event in events:
        job = f"job:{event.job}"
        nodes[job] = {"id": job, "kind": "job", "name": event.job}
        for side, items in (("in", event.inputs), ("out", event.outputs)):
            for item in items or []:
                # Lake files of one dataset share a node: `audit_logs/month=…/part-….parquet` → `audit_logs`
                name = item["name"].split("/month=")[0]
                node = f"dataset:{item['namespace']}/{name}"
                nodes[node] = {"id": node, "kind": "dataset", "namespace": item["namespace"], "name": name}
                edges.add((node, job) if side == "in" else (job, node))
    runs = [
        {
            "job": e.job,
            "run_id": e.run_id,
            "at": _utc(e.created_at).isoformat(),
            "event_type": e.event_type,
            "outputs": [
                {
                    "name": o["name"],
                    "rows": o.get("facets", {}).get("dataQualityMetrics", {}).get("rowCount"),
                    "assertions": o.get("facets", {}).get("dataQualityAssertions", {}).get("assertions", []),
                }
                for o in e.outputs or []
            ],
            "facets": e.facets,
        }
        for e in events
    ]
    return {
        "nodes": sorted(nodes.values(), key=lambda n: n["id"]),
        "edges": [{"from": a, "to": b} for a, b in sorted(edges)],
        "runs": runs,
    }


def summary(store, settings, dataset: str, group_by: str | None = None) -> dict:
    """Read the lake (not PostgreSQL) with DuckDB: rows per month, optionally per value of one column."""
    import duckdb

    if dataset not in DATASETS:
        raise ValueError("unknown dataset")
    columns = [name for name, _ in DATASETS[dataset][2]]
    if group_by is not None and group_by not in columns:
        raise ValueError("unknown column")
    mark = DATASETS[dataset][1]
    keys = [k for k in store.keys(f"{dataset}/", bucket=settings.s3_lake_bucket) if k.endswith(".parquet")]
    if not keys:
        return {"dataset": dataset, "files": 0, "rows": 0, "by_month": [], "groups": []}
    con = duckdb.connect()
    try:
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for index, key in enumerate(keys):
                path = os.path.join(folder, f"{index}.parquet")
                with open(path, "wb") as handle:
                    handle.write(store.get(key, bucket=settings.s3_lake_bucket))
                paths.append(path)
            source = "read_parquet([" + ", ".join(f"'{p}'" for p in paths) + "])"
            total = con.execute(f"SELECT count(*) FROM {source}").fetchone()[0]
            by_month = con.execute(
                f"SELECT strftime(\"{mark}\", '%Y-%m') AS m, count(*) FROM {source} GROUP BY m ORDER BY m"
            ).fetchall()
            groups = []
            if group_by:
                groups = con.execute(
                    f'SELECT "{group_by}", count(*) AS n FROM {source} GROUP BY 1 ORDER BY n DESC LIMIT 20'
                ).fetchall()
    finally:
        con.close()
    return {
        "dataset": dataset,
        "files": len(keys),
        "rows": total,
        "by_month": [{"month": m, "rows": n} for m, n in by_month],
        "groups": [{"value": v, "rows": n} for v, n in groups],
    }

