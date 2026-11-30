# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""IT/OT convergence (principle ii of the brief): device readings become digital twins in Core.

A twin is an ordinary Core record (schema `device_twin` in the OT application), so it gets what every record
gets: permissions, a version per change (the history of the device), the audit chain and the lake export.
Readings arrive over MQTT (`python -m dx_core.ot bridge`, topic `desktiny/devices/<device>/readings`) or over
HTTP (`POST /core/v1/ot/readings` with a service token). A reading above a limit turns the twin to `alert`,
writes an audit row, an outbox event and a lineage event, and starts the incident workflow if one is set.

Readings are signed at the edge. A device holds an Ed25519 private key; its public key is registered in Core
(`PUT /core/v1/ot/devices/{device}/key`, kept as a versioned record like a twin). A signed message is
`{"signed": "<JSON text of {readings, at}>", "sig": "<base64 signature>"}`, the signature covering
`<device>\n<signed text>`: the exact bytes, so no JSON canonicalisation is needed on the device, and the device
name, so a message cannot be replayed under another device's topic. Once a device has a key, every reading of it
must carry a valid signature; `OT_REQUIRE_SIGNATURE=true` also refuses devices with no key. A refused reading
changes nothing and leaves an `ot.reading_rejected` audit row. A replayed signed message is harmless: it is either
older than the twin (kept as `late`) or the same one again (ignored as a duplicate).

    python -m dx_core.ot bridge                                # subscribe and keep twins in step
    python -m dx_core.ot keygen --out k.pem                    # a key pair; prints the public key to register
    python -m dx_core.ot simulate --device may-bom-1 --key k.pem # publish a rising, signed temperature series
"""

import argparse
import base64
import json
import logging
import re
import time
import uuid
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
KEY_SCHEMA = {
    "type": "object",
    "required": ["device", "public_key"],
    "properties": {"device": {"type": "string"}, "public_key": {"type": "string"}, "revoked": {"type": "boolean"}},
}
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


def _device_ref(device: str) -> str:
    """A stable id for audit rows about a device that has neither a key nor a twin yet."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"desktiny:ot:{device}"))


def _key_record(db: Session, application: str, device: str) -> Record | None:
    resource = db.scalar(select(Resource).where(Resource.application == application, Resource.kind == f"device_key:{device}"))
    return db.scalar(select(Record).where(Record.resource_id == resource.id)) if resource else None


def public_key(db: Session, settings, device: str) -> str | None:
    record = _key_record(db, settings.ot_application, device)
    return None if record is None or record.payload.get("revoked") else record.payload["public_key"]


def register_key(db: Session, settings, device: str, key: str | None, subject: str) -> dict:
    """Register, rotate (`key` set) or revoke (`key` None) a device's public key. Commits."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    if not DEVICE.match(device):
        raise AppError(422, "invalid_device", "Mã thiết bị chỉ gồm chữ thường, số, '-', '_' (tối đa 60 ký tự).")
    if key is not None:
        try:
            Ed25519PublicKey.from_public_bytes(base64.b64decode(key, validate=True))
        except ValueError as exc:
            raise AppError(422, "invalid_key", "Khóa công khai phải là 32 byte Ed25519, mã hóa base64.") from exc
    application = settings.ot_application
    kind = f"device_key:{device}"
    _serialize(db, f"{application}:{kind}")
    payload = {"device": device, "public_key": key or "", "revoked": key is None}
    record = _key_record(db, application, device)
    if record is None:
        if key is None:
            raise AppError(404, "key_not_found", "Thiết bị chưa có khóa.")
        _serialize(db, f"{application}:schema:device_key")
        schema = db.scalar(select(Schema).where(Schema.application == application, Schema.name == "device_key"))
        if schema is None:
            schema = Schema(application=application, owner=subject, name="device_key", state="published",
                            json_schema=KEY_SCHEMA)
            db.add(schema)
            db.flush()
        resource = Resource(application=application, owner=subject, kind=kind)
        db.add(resource)
        db.flush()
        record = Record(resource_id=resource.id, schema_id=schema.id, payload=payload, revision=1)
        db.add(record)
        db.flush()
    else:
        record.payload, record.revision = payload, record.revision + 1
    db.add(RecordVersion(record_id=record.id, revision=record.revision, payload=payload, author=subject))
    action = "ot.key_revoked" if key is None else "ot.key_registered"
    _audit(db, application, action, record.id, {"device": device, "revision": record.revision}, subject)
    db.commit()
    return {"device": device, "revoked": key is None, "revision": record.revision}


def sign(private_key, device: str, readings: dict, at: str) -> dict:
    """The message a device publishes (see the module docstring)."""
    signed = json.dumps({"readings": readings, "at": at}, ensure_ascii=False)
    sig = private_key.sign(f"{device}\n{signed}".encode())
    return {"signed": signed, "sig": base64.b64encode(sig).decode()}


def open_message(db: Session, settings, device: str, body: dict, subject: str = SUBJECT) -> tuple[dict, datetime | None]:
    """Check a message's signature against the device's key and return its readings and time.

    Raises AppError (and writes `ot.reading_rejected`) when the device has a key and the message is unsigned or
    the signature does not match, or when signatures are required and the device has no key."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    key = public_key(db, settings, device)
    reason = None
    if "signed" in body or "sig" in body:
        if key is None:
            reason = "device_unknown"
        else:
            try:
                Ed25519PublicKey.from_public_bytes(base64.b64decode(key)).verify(
                    base64.b64decode(str(body.get("sig", "")), validate=True), f"{device}\n{body.get('signed', '')}".encode()
                )
                body = json.loads(body["signed"])
            except (InvalidSignature, ValueError, TypeError):
                reason = "signature_invalid"
    elif key is not None:
        reason = "signature_missing"
    elif settings.ot_require_signature:
        reason = "device_unknown"
    if reason:
        record = _key_record(db, settings.ot_application, device)
        _audit(db, settings.ot_application, "ot.reading_rejected", record.id if record else _device_ref(device),
               {"device": device, "reason": reason}, subject)
        db.commit()
        messages = {
            "signature_missing": "Thiết bị đã đăng ký khóa: số đo phải có chữ ký.",
            "signature_invalid": "Chữ ký số đo không khớp khóa của thiết bị.",
            "device_unknown": "Thiết bị chưa đăng ký khóa ký số đo.",
        }
        raise AppError(401, reason, messages[reason])
    readings = body.get("readings", body)
    at = body.get("at")
    return {k: v for k, v in readings.items() if k not in ("at", "signed", "sig")}, datetime.fromisoformat(at) if at else None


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
            with Session(engine) as db:
                readings, at = open_message(db, settings, device, json.loads(msg.payload))
                result = ingest(db, settings, device, readings, at)
            logger.info("reading device=%s status=%s", device, result["status"])
        except AppError as exc:
            logger.warning("reading_rejected device=%s reason=%s", device, exc.code)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            logger.warning("reading_rejected device=%s reason=%s", device, type(exc).__name__)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="desktiny-ot-bridge")
    client.on_connect, client.on_message = on_connect, on_message
    client.connect(settings.mqtt_host, settings.mqtt_port)
    client.loop_forever(retry_first_connection=True)


def load_key(path: str):
    from cryptography.hazmat.primitives.serialization import load_pem_private_key

    with open(path, "rb") as handle:
        return load_pem_private_key(handle.read(), password=None)


def keygen(path: str) -> str:
    """Write a new Ed25519 private key (PEM, readable by the owner only) and return its public key in base64."""
    import os

    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(pem)
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode()


def publish(host: str, port: int, device: str, bodies: list[dict], delay: float = 0.0):  # pragma: no cover
    import paho.mqtt.client as mqtt

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"sim-{device}-{uuid.uuid4().hex[:6]}")
    client.connect(host, port)
    client.loop_start()
    for body in bodies:
        client.publish(TOPIC.format(device=device), json.dumps(body), qos=1).wait_for_publish()
        time.sleep(delay)
    client.loop_stop()
    client.disconnect()


def simulate(host: str, port: int, device: str, count: int, start: float, step: float, delay: float,
             key=None):  # pragma: no cover
    bodies = []
    for index in range(count):
        value = round(start + step * index, 1)
        readings, at = {"temperature": value, "vibration": 2.0}, datetime.now(UTC).isoformat()
        bodies.append(sign(key, device, readings, at) if key else {"readings": readings, "at": at})
        print(f"  gửi {device}: nhiệt độ {value} °C" + (", có chữ ký" if key else ""))
        time.sleep(0.001)  # distinct timestamps
    publish(host, port, device, bodies, delay)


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
    sim.add_argument("--key", help="khóa riêng Ed25519 (PEM) để ký từng số đo")
    gen = sub.add_parser("keygen", help="tạo cặp khóa Ed25519 cho một thiết bị")
    gen.add_argument("--out", required=True, help="tệp khóa riêng (PEM) sẽ ghi, giữ trên thiết bị")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    if args.command == "bridge":
        bridge()
    elif args.command == "keygen":
        print(f"Khóa riêng: {args.out}\nKhóa công khai (đăng ký vào Core): {keygen(args.out)}")
    else:
        key = load_key(args.key) if args.key else None
        simulate(args.host, args.port, args.device, args.count, args.start, args.step, args.delay, key)


if __name__ == "__main__":
    main()
