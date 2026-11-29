# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""IT/OT convergence (principle ii of the brief): device readings become digital twins in Core.

A twin is an ordinary Core record (schema `device_twin` in the OT application), so it gets what every record
gets: permissions, a version per change (the history of the device), the audit chain and the lake export.
Readings arrive over MQTT (`python -m dx_core.ot bridge`, topic `desktiny/devices/<device>/readings`) or over
HTTP (`POST /core/v1/ot/readings` with a service token). A reading above a limit turns the twin to `alert`,
writes an audit row, an outbox event and a lineage event, and starts the incident workflow if one is set.

    python -m dx_core.ot bridge                    # subscribe and keep twins in step
    python -m dx_core.ot simulate --device may-bom-1 # publish a rising temperature series
"""

import argparse
import json
import logging
import re
import time
from datetime import UTC, datetime

from dx_platform.database import uid, utcnow
from dx_platform.errors import AppError
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .audit_chain import append
from .models import Audit, LineageEvent, Outbox, Record, RecordVersion, Resource, Run, Schema, Workflow
from .workflow import advance

logger = logging.getLogger("dx.core.ot")
SUBJECT = "service:ot-bridge"
DIRECT = "service:ot-demo-direct"  # the demo without a broker: same ingest code, called directly
TOPIC = "desktiny/devices/{device}/readings"
DEVICE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,59}$")
TWIN_SCHEMA = {
    "type": "object",
    "required": ["device", "readings", "status", "observed_at"],
    "properties": {
        "device": {"type": "string"},
        "readings": {"type": "object", "additionalProperties": {"type": "number"}},
        "status": {"type": "string", "enum": ["ok", "alert"]},
        "breaches": {"type": "array", "items": {"type": "string"}},
        "observed_at": {"type": "string"},
        "late": {"type": "boolean"},
    },
}


def limits(settings) -> dict[str, float]:
    if not settings.ot_limits:
        return {}
    return {str(k): float(v) for k, v in json.loads(settings.ot_limits).items()}


def _serialize(db: Session, key: str):
    """Queue writers of the same key until the transaction ends. `FOR UPDATE` cannot lock a row that does not
    exist yet, so a device's first two readings would both create a twin; this lock covers that case.
    SQLite has one writer at a time anyway."""
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": key})


def _schema(db: Session, application: str) -> Schema:
    _serialize(db, f"{application}:schema:device_twin")
    schema = db.scalar(
        select(Schema).where(
            Schema.application == application, Schema.name == "device_twin", Schema.state == "published"
        )
    )
    if schema is None:
        schema = Schema(
            application=application, owner=SUBJECT, name="device_twin", state="published", json_schema=TWIN_SCHEMA
        )
        db.add(schema)
        db.flush()
    return schema


def _audit(db, application, action, resource_id, detail, subject=SUBJECT):
    append(
        db,
        Audit(
            application=application, actor=subject, action=action, resource_id=resource_id,
            detail=detail, created_at=utcnow(),
        ),
    )


def _incident(db: Session, settings, application: str, payload: dict, twin: Record) -> str | None:
    if not settings.ot_incident_workflow:
        return None
    workflow = db.scalar(
        select(Workflow)
        .where(
            Workflow.application == application,
            Workflow.name == settings.ot_incident_workflow,
            Workflow.state == "published",
        )
        .order_by(Workflow.version.desc())
        .limit(1)
    )
    if workflow is None:
        logger.warning("incident_workflow_missing name=%s", settings.ot_incident_workflow)
        return None
    run = Run(
        application=application,
        owner=SUBJECT,
        workflow_id=workflow.id,
        external_key=f"ot:{payload['device']}:{twin.revision}",
        input={"device": payload["device"], "readings": payload["readings"], "breaches": payload["breaches"]},
    )
    db.add(run)
    db.flush()
    advance(db, run.id)
    _audit(db, application, "workflow.started", run.id, {"reason": "ot.alert", "device": payload["device"]})
    return run.id


def ingest(
    db: Session, settings, device: str, readings: dict, observed_at: datetime | None = None, subject: str = SUBJECT
) -> dict:
    """Apply one reading to the device's twin, written as `subject` (the bridge or the calling service). Commits."""
    if not DEVICE.match(device):
        raise AppError(422, "invalid_device", "Mã thiết bị chỉ gồm chữ thường, số, '-', '_' (tối đa 60 ký tự).")
    if not readings or not all(isinstance(v, int | float) and not isinstance(v, bool) for v in readings.values()):
        raise AppError(422, "invalid_readings", "Số đo phải là một hoặc nhiều giá trị số.")
    application = settings.ot_application
    observed_at = observed_at or utcnow()
    if observed_at.tzinfo is None:  # a device clock without zone is taken as UTC
        observed_at = observed_at.replace(tzinfo=UTC)
    observed_at = observed_at.astimezone(UTC)
    kind = f"device_twin:{device}"
    _serialize(db, f"{application}:{kind}")
    resource = db.scalar(
        select(Resource).where(Resource.application == application, Resource.kind == kind).with_for_update()
    )
    twin = db.scalar(select(Record).where(Record.resource_id == resource.id)) if resource else None
    previous = twin.payload if twin else {}
    late = bool(previous) and observed_at.isoformat() < previous.get("observed_at", "")
    if late:  # an older reading never overwrites a newer state; it is recorded as a quality flag only
        _audit(db, application, "ot.reading_late", twin.id, {"device": device, "observed_at": observed_at.isoformat()}, subject)
        db.commit()
        return {"device": device, "status": previous["status"], "late": True, "revision": twin.revision}
    repeat = (
        bool(previous)
        and observed_at.isoformat() == previous.get("observed_at")
        and all(previous.get("readings", {}).get(k) == float(v) for k, v in readings.items())
    )
    if repeat:  # the broker delivered the same message again (MQTT QoS 1): nothing new, nothing written
        db.commit()
        return {"device": device, "status": previous["status"], "breaches": previous.get("breaches", []),
                "revision": twin.revision, "record_id": twin.id, "incident_run_id": None, "duplicate": True}
    merged = {**previous.get("readings", {}), **{k: float(v) for k, v in readings.items()}}
    caps = limits(settings)
    breaches = sorted(k for k, v in merged.items() if k in caps and v > caps[k])
    payload = {
        "device": device,
        "readings": merged,
        "status": "alert" if breaches else "ok",
        "breaches": breaches,
        "observed_at": observed_at.isoformat(),
        "late": False,
    }
    schema = _schema(db, application)
    if twin is None:
        resource = Resource(application=application, owner=subject, kind=kind)
        db.add(resource)
        db.flush()
        twin = Record(resource_id=resource.id, schema_id=schema.id, payload=payload, revision=1)
        db.add(twin)
        db.flush()
        _audit(db, application, "ot.twin_created", twin.id, {"device": device}, subject)
        db.add(
            LineageEvent(
                application=application, job="ot.ingest", run_id=uid(), event_type="COMPLETE",
                inputs=[{"namespace": "mqtt", "name": TOPIC.format(device=device)}],
                outputs=[{"namespace": "postgres://dx_core", "name": f"records/{kind}"}],
                facets={"device": device}, created_at=utcnow(),
            )
        )
    else:
        twin.payload, twin.revision = payload, twin.revision + 1
    db.add(RecordVersion(record_id=twin.id, revision=twin.revision, payload=payload, author=subject))
    run_id = None
    if payload["status"] == "alert" and previous.get("status") != "alert":
        detail = {"device": device, "breaches": breaches, "readings": {k: merged[k] for k in breaches}}
        _audit(db, application, "ot.threshold_exceeded", twin.id, detail, subject)
        db.add(Outbox(application=application, event_type="ot.threshold_exceeded", aggregate_id=twin.id, data=detail))
        run_id = _incident(db, settings, application, payload, twin)
    elif payload["status"] == "ok" and previous.get("status") == "alert":
        _audit(db, application, "ot.recovered", twin.id, {"device": device}, subject)
    db.commit()
    return {"device": device, "status": payload["status"], "breaches": breaches, "revision": twin.revision,
            "record_id": twin.id, "incident_run_id": run_id}


def twins(db: Session, settings) -> list[dict]:
    rows = db.execute(
        select(Record, Resource)
        .join(Resource, Resource.id == Record.resource_id)
        .where(Resource.application == settings.ot_application, Resource.kind.like("device_twin:%"))
        .order_by(Resource.kind)
    )
    return [{"record_id": r.id, "revision": r.revision, **r.payload} for r, _ in rows]


def _parse(message: bytes) -> tuple[dict, datetime | None]:
    body = json.loads(message)
    readings = body.get("readings", body)
    at = body.get("at")
    return {k: v for k, v in readings.items() if k != "at"}, datetime.fromisoformat(at) if at else None


def bridge():  # pragma: no cover - needs a broker; ingest() is what the tests exercise
    import paho.mqtt.client as mqtt
    from dx_platform.config import Settings
    from dx_platform.database import make_engine

    settings = Settings(service_name="core")
    engine = make_engine(settings.database_url)

    def on_connect(client, *_):
        client.subscribe(TOPIC.format(device="+"), qos=1)
        logger.info("mqtt_subscribed topic=%s", TOPIC.format(device="+"))

    def on_message(_client, _userdata, msg):
        device = msg.topic.split("/")[2]
        try:
            readings, at = _parse(msg.payload)
            with Session(engine) as db:
                result = ingest(db, settings, device, readings, at)
            logger.info("reading device=%s status=%s", device, result["status"])
        except (AppError, ValueError, KeyError, TypeError) as exc:
            logger.warning("reading_rejected device=%s reason=%s", device, type(exc).__name__)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="desktiny-ot-bridge")
    client.on_connect, client.on_message = on_connect, on_message
    client.connect(settings.mqtt_host, settings.mqtt_port)
    client.loop_forever(retry_first_connection=True)


def simulate(host: str, port: int, device: str, count: int, start: float, step: float, delay: float):  # pragma: no cover
    import paho.mqtt.client as mqtt

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"sim-{device}")
    client.connect(host, port)
    client.loop_start()
    for index in range(count):
        value = round(start + step * index, 1)
        body = {"readings": {"temperature": value, "vibration": 2.0}, "at": datetime.now(UTC).isoformat()}
        client.publish(TOPIC.format(device=device), json.dumps(body), qos=1).wait_for_publish()
        print(f"  gửi {device}: nhiệt độ {value} °C")
        time.sleep(delay)
    client.loop_stop()
    client.disconnect()


def main():  # pragma: no cover
    parser = argparse.ArgumentParser(prog="python -m dx_core.ot")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("bridge", help="nhận số đo MQTT, cập nhật bản sao số")
    sim = sub.add_parser("simulate", help="giả lập một thiết bị gửi số đo")
    sim.add_argument("--host", default="mqtt")
    sim.add_argument("--port", type=int, default=1883)
    sim.add_argument("--device", default="may-bom-1")
    sim.add_argument("--count", type=int, default=8)
    sim.add_argument("--start", type=float, default=48.0)
    sim.add_argument("--step", type=float, default=3.0)
    sim.add_argument("--delay", type=float, default=1.0)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    if args.command == "bridge":
        bridge()
    else:
        simulate(args.host, args.port, args.device, args.count, args.start, args.step, args.delay)


if __name__ == "__main__":
    main()
