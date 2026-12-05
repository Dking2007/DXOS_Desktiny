# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
import json
from datetime import datetime

import duckdb
import pytest
from dx_core.main import create_app
from dx_core.models import Audit, Base, Run, Workflow
from dx_platform.auth import Actor, AuthBase
from dx_platform.config import Settings
from dx_platform.database import make_engine
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session


@pytest.fixture
def setup(tmp_path):
    engine = make_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    AuthBase.metadata.create_all(engine)
    settings = Settings(
        environment="test",
        storage_backend="local",
        storage_local_path=str(tmp_path),
        database_url="sqlite:///:memory:",
        ot_limits='{"temperature": 60}',
    )
    app = create_app(settings, engine)
    who = {"actor": Actor("alice", "workspace", {"technical_admin"}, "token")}
    app.dependency_overrides[app.state.auth.actor] = lambda: who["actor"]
    return TestClient(app), engine, settings, who, tmp_path


def make_history(client, count=3):
    for index in range(count):
        assert client.post("/core/v1/schemas", json={"name": f"s{index}", "json_schema": {"type": "object"}}).status_code == 201


def test_export_writes_parquet_with_checksums_and_lineage_and_is_incremental(setup):
    client, engine, settings, _, root = setup
    make_history(client)
    first = client.post("/core/v1/lake/exports").json()
    files = {f["dataset"]: f for f in first["files"]}
    assert files["audit_logs"]["rows"] == 3
    path = root / settings.s3_lake_bucket / files["audit_logs"]["key"]
    rows = duckdb.sql(f"SELECT action FROM read_parquet('{path}')").fetchall()
    assert sorted(r[0] for r in rows) == ["schema.created"] * 3
    import hashlib

    assert hashlib.sha256(path.read_bytes()).hexdigest() == files["audit_logs"]["sha256"]

    graph = client.get("/core/v1/lineage").json()
    assert {"from": "dataset:postgres://dx_core/audit_logs", "to": "job:lake.export.audit_logs"} in graph["edges"]
    assert {"from": "job:lake.export.audit_logs", "to": f"dataset:s3://{settings.s3_lake_bucket}/audit_logs"} in graph["edges"]
    checks = graph["runs"][0]["outputs"][0]["assertions"]
    assert all(c["success"] for c in checks) and {c["assertion"] for c in checks} == {"not_null", "unique"}

    # Only what is new since the last export: the `lake.exported` audit row and one more schema.
    make_history(client, 1)
    second = client.post("/core/v1/lake/exports").json()
    audit_file = next(f for f in second["files"] if f["dataset"] == "audit_logs")
    assert audit_file["rows"] == 2
    manifest = json.loads((root / settings.s3_lake_bucket / "_manifests/latest.json").read_text())
    assert manifest["previous_sha256"] == first["manifest_sha256"]

    summary = client.get("/core/v1/lake/summary", params={"dataset": "audit_logs", "group_by": "action"}).json()
    assert summary["rows"] == 5 and summary["files"] == 2
    assert {"value": "schema.created", "rows": 4} in summary["groups"]


def test_lake_summary_refuses_unknown_columns(setup):
    client, *_ = setup
    response = client.get("/core/v1/lake/summary", params={"dataset": "audit_logs", "group_by": "x; drop"})
    assert response.status_code == 422


def test_lake_is_for_admins_only(setup):
    client, _, _, who, _ = setup
    who["actor"] = Actor("bob", "workspace", set(), "token")
    assert client.post("/core/v1/lake/exports").status_code == 403
    assert client.get("/core/v1/lineage").status_code == 403


def test_anchor_in_the_lake_catches_a_rewritten_chain(setup):
    client, engine, settings, _, root = setup
    make_history(client)
    client.post("/core/v1/lake/exports")
    assert client.get("/core/v1/audit-logs/verify").json()["anchor"]["ok"] is True
    from dx_core.audit_chain import GENESIS, entry_digest

    with Session(engine) as db:  # rewrite a row and recompute every hash: the chain alone looks valid
        rows = list(db.scalars(select(Audit).where(Audit.application == "workspace").order_by(Audit.seq)))
        rows[0].action = "forged"
        prev = GENESIS
        for row in rows:
            row.prev_hash = prev
            row.entry_hash = prev = entry_digest(row, prev)
        db.commit()
    result = client.get("/core/v1/audit-logs/verify").json()
    assert result["broken"] is None and result["anchor"]["ok"] is False and result["ok"] is False

    # The next export copies the forged head too, so "latest" agrees again; the earlier manifest still does not.
    client.post("/core/v1/lake/exports")
    latest = root / settings.s3_lake_bucket / "_manifests/latest.json"
    assert json.loads(latest.read_text())["audit_heads"]["workspace"]["entry_hash"] == prev
    result = client.get("/core/v1/audit-logs/verify").json()
    assert result["broken"] is None and result["anchor"]["ok"] is False and result["anchor"]["checked"] == 2


def test_the_anchor_is_the_first_version_of_each_manifest():
    import io
    from types import SimpleNamespace

    from dx_core import lake

    bodies = {("_manifests/a.json", "goc"): {"run_id": "a", "created_at": "2026-01-01"},
              ("_manifests/a.json", "gia"): {"run_id": "gia", "created_at": "2026-01-01"},
              ("_manifests/b.json", "goc"): {"run_id": "b", "created_at": "2026-01-02"}}

    class Client:
        def get_paginator(self, name):
            assert name == "list_object_versions"
            listed = [("_manifests/a.json", "gia"), ("_manifests/a.json", "goc"), ("_manifests/b.json", "goc"),
                      ("_manifests/latest.json", "x")]
            # Versions of one key may be split between pages.
            pages = [{"Versions": [{"Key": k, "VersionId": v} for k, v in part]} for part in (listed[:1], listed[1:])]
            return SimpleNamespace(paginate=lambda **_: pages)

        def get_object(self, Bucket, Key, VersionId):
            return {"Body": io.BytesIO(json.dumps(bodies[Key, VersionId]).encode())}

    settings = SimpleNamespace(storage_backend="s3", s3_lake_bucket="dx-lake")
    assert [item["run_id"] for item in lake.anchors(SimpleNamespace(client=Client()), settings)] == ["a", "b"]


def test_readings_keep_a_versioned_twin_and_an_alert_starts_the_incident_workflow(setup):
    client, engine, settings, who, _ = setup
    who["actor"] = Actor("service-account-core-example", "equipment", set(), "token", service=True)
    with Session(engine) as db:
        db.add(
            Workflow(
                application="equipment", owner="x", name="su-co", state="published",
                graph={"nodes": [{"id": "start", "type": "start"}, {"id": "end", "type": "end"}],
                       "edges": [{"from": "start", "to": "end"}]},
            )
        )
        db.commit()
    settings.ot_incident_workflow = "su-co"
    for value in (50, 55, 61, 63):
        reply = client.post("/core/v1/ot/readings", json={"device": "may-bom-1", "readings": {"temperature": value}})
        assert reply.status_code == 200, reply.text
    body = reply.json()
    assert body["status"] == "alert" and body["revision"] == 4 and body["breaches"] == ["temperature"]
    twin = client.get("/core/v1/ot/twins").json()["items"][0]
    assert twin["device"] == "may-bom-1" and twin["readings"]["temperature"] == 63
    with Session(engine) as db:
        runs = list(db.scalars(select(Run).where(Run.application == "equipment")))
        actions = [a.action for a in db.scalars(select(Audit).where(Audit.application == "equipment"))]
    assert len(runs) == 1 and runs[0].input["breaches"] == ["temperature"]  # one alert, not one per reading
    assert actions.count("ot.threshold_exceeded") == 1 and "ot.twin_created" in actions
    versions = client.get(f"/core/v1/records/{twin['record_id']}/versions").json()
    assert len(versions["items"]) == 4


def test_a_late_reading_does_not_overwrite_a_newer_state(setup):
    client, _, _, who, _ = setup
    who["actor"] = Actor("svc", "equipment", set(), "token", service=True)
    client.post("/core/v1/ot/readings", json={"device": "d1", "readings": {"temperature": 70},
                                              "observed_at": "2026-11-29T10:00:00+00:00"})
    late = client.post("/core/v1/ot/readings", json={"device": "d1", "readings": {"temperature": 20},
                                                     "observed_at": "2026-11-29T09:00:00+00:00"}).json()
    assert late["late"] is True and late["status"] == "alert"


def test_only_the_device_application_can_write_readings(setup):
    client, _, _, who, _ = setup
    who["actor"] = Actor("staff", "equipment", set(), "token")
    assert client.post("/core/v1/ot/readings", json={"device": "d1", "readings": {"t": 1}}).status_code == 403
    who["actor"] = Actor("svc", "workspace", set(), "token", service=True)
    assert client.post("/core/v1/ot/readings", json={"device": "d1", "readings": {"t": 1}}).status_code == 403
    who["actor"] = Actor("svc", "equipment", set(), "token", service=True)
    assert client.post("/core/v1/ot/readings", json={"device": "Bad Id", "readings": {"t": 1}}).status_code == 422


def test_a_reading_sent_again_by_the_broker_changes_nothing(setup):
    """#52: MQTT QoS 1 may deliver the same message twice; the twin must not gain a version for it."""
    from dx_core.models import RecordVersion

    client, engine, _, who, _ = setup
    who["actor"] = Actor("svc", "equipment", set(), "token", service=True)
    reading = {"device": "d1", "readings": {"temperature": 70, "vibration": 2}, "observed_at": "2026-11-29T10:00:00+00:00"}
    first = client.post("/core/v1/ot/readings", json=reading).json()
    again = client.post("/core/v1/ot/readings", json=reading).json()
    assert again["duplicate"] is True and again["revision"] == first["revision"] == 1
    assert again["status"] == "alert" and again["record_id"] == first["record_id"]
    with Session(engine) as db:
        versions = db.scalars(select(RecordVersion).where(RecordVersion.record_id == first["record_id"])).all()
        alerts = db.scalars(select(Audit).where(Audit.action == "ot.threshold_exceeded")).all()
    assert len(versions) == 1 and len(alerts) == 1
    # Same moment but a different value is a correction, not a repeat: it is recorded.
    changed = client.post("/core/v1/ot/readings", json={**reading, "readings": {"temperature": 71}}).json()
    assert changed.get("duplicate") is not True and changed["revision"] == 2


def _device_key():
    import base64

    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.generate()
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return key, base64.b64encode(raw).decode()


def test_a_device_with_a_key_must_sign_its_readings(setup):
    """Ký Ed25519 tại thiết bị: có khóa thì số đo phải có chữ ký đúng; sai, thiếu, hay mượn chữ ký thiết bị khác
    đều bị từ chối, không đổi bản sao số, và để lại dòng nhật ký ot.reading_rejected."""
    from dx_core import ot

    client, engine, _, who, _ = setup
    key, public = _device_key()
    who["actor"] = Actor("svc", "equipment", set(), "token", service=True)
    assert client.put("/core/v1/ot/devices/d1/key", json={"public_key": public}).status_code == 403  # admin only
    who["actor"] = Actor("admin", "equipment", {"technical_admin"}, "token")
    assert client.put("/core/v1/ot/devices/d1/key", json={"public_key": "A" * 44}).status_code == 422
    assert client.put("/core/v1/ot/devices/d1/key", json={"public_key": public}).json()["revision"] == 1

    who["actor"] = Actor("svc", "equipment", set(), "token", service=True)
    good = ot.sign(key, "d1", {"temperature": 70}, "2026-11-29T10:00:00+00:00")
    reply = client.post("/core/v1/ot/readings", json={"device": "d1", **good})
    assert reply.status_code == 200 and reply.json()["status"] == "alert", reply.text

    tampered = {**good, "signed": good["signed"].replace("70", "20")}
    other, _ = _device_key()
    forged = ot.sign(other, "d1", {"temperature": 20}, "2026-11-29T11:00:00+00:00")
    moved = ot.sign(key, "d2", {"temperature": 20}, "2026-11-29T11:00:00+00:00")  # signed for d2, sent as d1
    cases = [({"readings": {"temperature": 20}}, "signature_missing"), (tampered, "signature_invalid"),
             (forged, "signature_invalid"), (moved, "signature_invalid")]
    for body, code in cases:
        reply = client.post("/core/v1/ot/readings", json={"device": "d1", **body})
        assert reply.status_code == 401 and reply.json()["code"] == code, reply.text
    twin = client.get("/core/v1/ot/twins").json()["items"]
    assert [(t["device"], t["readings"]["temperature"], t["revision"]) for t in twin] == [("d1", 70.0, 1)]
    with Session(engine) as db:
        rejected = [a.detail["reason"] for a in db.scalars(select(Audit).where(Audit.action == "ot.reading_rejected"))]
    assert sorted(rejected) == sorted(code for _, code in cases)

    # Thu hồi: không còn số đo nào của d1 được nhận cho tới khi đăng ký khóa mới.
    who["actor"] = Actor("admin", "equipment", {"technical_admin"}, "token")
    assert client.delete("/core/v1/ot/devices/d1/key").json() == {"device": "d1", "revoked": True, "revision": 2}
    who["actor"] = Actor("svc", "equipment", set(), "token", service=True)
    later = ot.sign(key, "d1", {"temperature": 30}, "2026-11-29T12:00:00+00:00")
    assert client.post("/core/v1/ot/readings", json={"device": "d1", **later}).json()["code"] == "device_unknown"


def test_signatures_can_be_required_for_every_device(setup):
    client, _, settings, who, _ = setup
    who["actor"] = Actor("svc", "equipment", set(), "token", service=True)
    assert client.post("/core/v1/ot/readings", json={"device": "d9", "readings": {"t": 1}}).status_code == 200
    settings.ot_require_signature = True
    reply = client.post("/core/v1/ot/readings", json={"device": "d9", "readings": {"t": 2}})
    assert reply.status_code == 401 and reply.json()["code"] == "device_unknown"


def test_keygen_writes_a_private_key_only_its_owner_can_read(tmp_path):
    import base64
    import os

    from dx_core import ot

    path = tmp_path / "k.pem"
    public = ot.keygen(str(path))
    assert len(base64.b64decode(public)) == 32
    if os.name == "posix":  # Windows has no owner-only file mode; the key is used on Linux
        assert oct(os.stat(path).st_mode & 0o777) == "0o600"
    message = ot.sign(ot.load_key(str(path)), "d1", {"t": 1}, "2026-11-29T10:00:00+00:00")
    assert json.loads(message["signed"]) == {"readings": {"t": 1}, "at": "2026-11-29T10:00:00+00:00"}


def test_rows_at_or_before_the_watermark_are_not_lost(setup):
    """#51: an export must not skip (a) a row stamped exactly at the last watermark, or (b) a row committed after the
    export but stamped earlier (its transaction began before). Nothing may be exported twice either."""
    from datetime import timedelta

    from dx_core.audit_chain import append

    client, engine, settings, _, root = setup
    make_history(client, 2)
    first = client.post("/core/v1/lake/exports").json()
    mark = datetime.fromisoformat(
        next(e for e in client.get("/core/v1/lineage").json()["runs"] if e["job"] == "lake.export.audit_logs")
        ["facets"]["desktiny_watermark"]
    )

    def late_row(action, created_at):
        with Session(engine) as db:
            append(db, Audit(application="workspace", actor="bob", action=action, resource_id="r", detail={},
                             created_at=created_at))
            db.commit()

    late_row("same-moment", mark)                          # (a)
    late_row("began-earlier", mark - timedelta(seconds=40))  # (b)
    second = client.post("/core/v1/lake/exports").json()
    assert second["run_id"] and first["run_id"]

    paths = [root / settings.s3_lake_bucket / k for k in
             sorted(f["key"] for e in (first, second) for f in e["files"] if f["dataset"] == "audit_logs")]
    rows = duckdb.sql("SELECT id, action FROM read_parquet([" + ", ".join(f"'{p}'" for p in paths) + "])").fetchall()
    actions = [a for _, a in rows]
    assert "same-moment" in actions and "began-earlier" in actions
    assert len({i for i, _ in rows}) == len(rows)  # no row exported twice


def test_first_export_after_upgrading_does_not_repeat_rows(setup):
    """An export written before #51 has no record of the rows near its mark; the first export after upgrading must
    not read back over them (that would export them twice)."""
    from dx_core.models import LineageEvent

    client, engine, settings, _, root = setup
    make_history(client, 3)
    client.post("/core/v1/lake/exports")
    with Session(engine) as db:  # make the last export look like one written by v0.5.1
        for event in db.scalars(select(LineageEvent)):
            event.facets = {k: v for k, v in event.facets.items() if k != "desktiny_recent"}
        db.commit()
    make_history(client, 1)
    client.post("/core/v1/lake/exports")
    paths = [str(p) for p in (root / settings.s3_lake_bucket / "audit_logs").rglob("*.parquet")]
    n, distinct = duckdb.sql("SELECT count(*), count(DISTINCT id) FROM read_parquet([" + ", ".join(f"'{p}'" for p in paths) + "])").fetchone()
    assert n == distinct == 5  # 3 schemas + lake.exported + 1 schema, each once


def test_an_incident_figure_traces_back_to_the_reading_and_the_lake_file(setup):
    """The report figure "incidents handled" opens onto each incident: the reading that caused it, the twin version
    it came from, the Parquet file that holds it (read back and checksummed) and that export's quality checks."""
    client, engine, settings, who, root = setup
    with Session(engine) as db:
        db.add(
            Workflow(
                application="equipment", owner="x", name="su-co", state="published",
                graph={"nodes": [{"id": "start", "type": "start"}, {"id": "end", "type": "end"}],
                       "edges": [{"from": "start", "to": "end"}]},
            )
        )
        db.commit()
    settings.ot_incident_workflow = "su-co"
    who["actor"] = Actor("service-account-core-example", "equipment", set(), "token", service=True)
    for value in (50, 62):  # the second reading crosses 60 and opens one incident (ends at once: start → end)
        assert client.post("/core/v1/ot/readings", json={"device": "may-bom-7", "readings": {"temperature": value}}).status_code == 200
    who["actor"] = Actor("alice", "workspace", {"technical_admin"}, "token")

    before = client.get("/core/v1/lineage/incidents").json()
    assert before["metric"]["value"] == 1 and before["metric"]["open"] == 0
    (item,) = before["items"]
    assert item["device"] == "may-bom-7" and item["breaches"] == ["temperature"] and item["limits"] == {"temperature": 60.0}
    source = item["source"]
    assert source["revision"] == 2 and source["readings"]["temperature"] == 62 and source["via"] == "http"
    assert source["topic"] is None  # came over HTTP from a service: no broker topic is claimed
    assert item["lake"] is None and source["lake"] is None  # nothing exported yet: said, not guessed

    client.post("/core/v1/lake/exports")
    after = client.get("/core/v1/lineage/incidents").json()
    (item,) = after["items"]
    for place in (item["lake"], item["source"]["lake"]):
        assert place["found_in_file"] is True and place["sha256_matches"] is True
        assert place["quality"]["duplicate_ids"] == 0 and all(a["success"] for a in place["quality"]["assertions"])
    assert item["lake"]["key"].startswith("workflow_runs/month=")
    assert after["traced"] == {"with_source": 1, "in_lake": 1}

    # A file changed after export no longer matches the checksum the export recorded.
    path = root / settings.s3_lake_bucket / item["lake"]["key"]
    path.write_bytes(path.read_bytes() + b"x")
    changed = client.get("/core/v1/lineage/incidents").json()["items"][0]["lake"]
    assert changed["sha256_matches"] is False and changed["found_in_file"] is None

    who["actor"] = Actor("bob", "workspace", set(), "token")
    assert client.get("/core/v1/lineage/incidents").status_code == 403


def test_the_lake_reports_its_write_once_rule_and_a_refused_erase():
    from types import SimpleNamespace

    from dx_core import lake

    class Client:
        def get_object_lock_configuration(self, Bucket):
            return {"ObjectLockConfiguration": {"ObjectLockEnabled": "Enabled",
                                                "Rule": {"DefaultRetention": {"Mode": "COMPLIANCE", "Days": 365}}}}

        def list_object_versions(self, Bucket, Prefix):
            return {"Versions": [{"Key": Prefix, "VersionId": "v1"}]}

        def delete_object(self, **kwargs):
            assert kwargs["VersionId"] == "v1"
            raise RuntimeError("An error occurred (AccessDenied): Object is under COMPLIANCE retention")

    settings = SimpleNamespace(storage_backend="s3", s3_lake_bucket="dx-lake")
    store = SimpleNamespace(client=Client())
    assert lake.lock_status(store, settings) == {"enabled": True, "mode": "COMPLIANCE", "days": 365}
    assert lake.try_erase_manifest(store, settings, "run1") == "refused"
    assert lake.lock_status(store, SimpleNamespace(storage_backend="local")) is None
