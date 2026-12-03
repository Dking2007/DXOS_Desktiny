# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""One command per technical principle of the brief, run inside the Core container (`make demo-<name>`).

    python -m dx_core.demo lake      # (i)  history → Parquet in the lake, queried with DuckDB
    python -m dx_core.demo ot        # (ii) device readings over MQTT → digital twin → incident workflow
    python -m dx_core.demo lineage   # (iii) lineage graph and data-quality checks of the last runs
    python -m dx_core.demo audit     # (iv) tampering with the audit log is blocked, then detected
    python -m dx_core.demo clamav    # (iv) the EICAR test file is refused at upload, a clean file passes
    python -m dx_core.demo trace     # (iii) a report figure traced back to the reading and the lake file
    python -m dx_core.demo bench     # (i) the same analytic query on PostgreSQL and on Parquet with DuckDB

Every step prints what it checked. Nothing is left changed except the lake files, twins and lineage
events the demos are meant to create; the audit demo rolls its tampering back.
"""

import argparse
import base64
import socket
import sys
import time

from dx_platform.config import Settings
from dx_platform.database import make_engine
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from . import bench, lake, ot, trace
from .audit_chain import entry_digest, verify_chain
from .models import Audit, HumanTask, Run, Workflow
from .storage import BlobStore, scan_content
from .workflow import advance

INCIDENT = "xu-ly-su-co-thiet-bi"


def ok(message):
    print(f"  ✓ {message}")


def fail(message):
    print(f"  ✗ {message}")
    sys.exit(1)


def demo_lake(db, store, settings):
    print("(i) Vòng đời dữ liệu: đẩy lịch sử khỏi CSDL giao dịch xuống hồ dữ liệu")
    result = lake.export(db, store, settings)
    if result["run_id"]:
        for item in result["files"]:
            ok(f"{item['rows']:>5} dòng → s3://{settings.s3_lake_bucket}/{item['key']}  sha256 {item['sha256'][:12]}…")
        ok(f"manifest {result['manifest_sha256'][:12]}… nối với manifest trước, giữ đầu chuỗi nhật ký")
    lock = lake.lock_status(store, settings)
    if lock and lock["enabled"]:
        ok(f"bucket {settings.s3_lake_bucket} ghi một lần (S3 Object Lock {lock['mode']}, {lock['days']} ngày): "
           "tệp Parquet và manifest không xóa, không ghi đè được")
    else:
        last = lake.latest_manifest(store, settings.s3_lake_bucket)
        when = f" (lần xuất gần nhất {last['created_at'][:19]} UTC, core-worker tự xuất định kỳ)" if last else ""
        ok("không có dữ liệu mới từ lần xuất trước" + when + "; xuất tăng dần theo mốc thời gian")
    report = lake.summary(store, settings, "audit_logs", "action")
    ok(f"DuckDB đọc {report['files']} tệp Parquet, {report['rows']} dòng nhật ký, không truy vấn PostgreSQL")
    for row in report["by_month"]:
        print(f"      {row['month']}: {row['rows']} dòng")
    for row in report["groups"][:5]:
        print(f"      {row['value']}: {row['rows']}")


def _incident_workflow(db, settings):
    workflow = db.scalar(
        select(Workflow).where(
            Workflow.application == settings.ot_application, Workflow.name == INCIDENT, Workflow.state == "published"
        )
    )
    if workflow is None:
        workflow = Workflow(
            application=settings.ot_application,
            owner=ot.SUBJECT,
            name=INCIDENT,
            state="published",
            graph={
                "nodes": [
                    {"id": "start", "type": "start"},
                    {"id": "kiem-tra", "type": "human_task", "config": {"assigned_subject": "ky-thuat-truc"}},
                    {"id": "end", "type": "end"},
                ],
                "edges": [{"from": "start", "to": "kiem-tra"}, {"from": "kiem-tra", "to": "end"}],
            },
        )
        db.add(workflow)
        db.commit()
        ok(f"tạo quy trình sự cố “{INCIDENT}” (một bước giao kỹ thuật trực)")
    settings.ot_incident_workflow = INCIDENT


def demo_ot(db, store, settings):
    print("(ii) Hội tụ IT/OT: số đo thiết bị → bản sao số → quy trình sự cố")
    if not settings.ot_limits:
        settings.ot_limits = '{"temperature": 60}'
    ok(f"ngưỡng: {settings.ot_limits}")
    _incident_workflow(db, settings)
    device = f"may-bom-{int(time.time()) % 10000}"
    if settings.mqtt_host and _reachable(settings.mqtt_host, settings.mqtt_port):
        key = _device_key(db, settings, device)
        ok(f"gửi qua MQTT {settings.mqtt_host}:{settings.mqtt_port}, topic {ot.TOPIC.format(device=device)}")
        ot.simulate(settings.mqtt_host, settings.mqtt_port, device, 6, 50.0, 3.0, 0.5, key)
        time.sleep(2)  # the bridge applies the last messages
        _forgeries(db, settings, device, key)
    else:
        ok("broker MQTT chưa chạy (profile ot): gọi thẳng bước nhận số đo, cùng mã với cầu MQTT")
        for index in range(6):  # written under its own name, so tracing never passes it off as MQTT
            ot.ingest(db, settings, device, {"temperature": 50.0 + 3 * index, "vibration": 2.0}, subject=ot.DIRECT)
    db.expire_all()
    twin = next((t for t in ot.twins(db, settings) if t["device"] == device), None)
    if twin is None:
        fail("không thấy bản sao số; cầu MQTT có đang chạy? (docker compose --profile ot up -d)")
    ok(f"bản sao số {device}: {twin['readings']} → trạng thái {twin['status']}, {twin['revision']} phiên bản")
    run = db.scalar(select(Run).where(Run.external_key.like(f"ot:{device}:%")))
    if twin["status"] != "alert" or run is None:
        fail("chưa thấy cảnh báo hoặc quy trình sự cố")
    ok(f"vượt ngưỡng {twin['breaches']} → mở quy trình sự cố, lượt chạy {run.id[:8]}… trạng thái {run.state}")


def _device_key(db, settings, device):
    """The device's key pair, made here for the demo; a real device makes it itself and keeps the private half."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.generate()
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    ot.register_key(db, settings, device, base64.b64encode(raw).decode(), "technical-admin")
    ok(f"đăng ký khóa công khai Ed25519 của {device}; mỗi số đo được ký tại thiết bị")
    return key


def _forgeries(db, settings, device, key):
    """Three messages an attacker on the network could send: none may change the twin."""
    from datetime import UTC, datetime

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    db.expire_all()
    before = next(t for t in ot.twins(db, settings) if t["device"] == device)["revision"]
    at = datetime.now(UTC).isoformat()
    genuine = ot.sign(key, device, {"temperature": 20.0}, at)
    attempts = [
        ("không chữ ký", {"readings": {"temperature": 20.0}, "at": at}),
        ("sửa số đo sau khi ký", {**genuine, "signed": genuine["signed"].replace("20.0", "21.0")}),
        ("ký bằng khóa khác", ot.sign(Ed25519PrivateKey.generate(), device, {"temperature": 20.0}, at)),
    ]
    ot.publish(settings.mqtt_host, settings.mqtt_port, device, [body for _, body in attempts])
    time.sleep(2)
    db.expire_all()
    after = next(t for t in ot.twins(db, settings) if t["device"] == device)["revision"]
    rejected = db.scalars(
        select(Audit).where(Audit.application == settings.ot_application, Audit.action == "ot.reading_rejected")
        .order_by(Audit.created_at.desc()).limit(3)
    ).all()
    reasons = sorted(a.detail.get("reason") for a in rejected if a.detail.get("device") == device)
    if after != before or len(reasons) != 3:
        fail(f"số đo giả mạo lọt qua hoặc không được ghi nhật ký (phiên bản {before}→{after}, từ chối {reasons})")
    ok(f"3 số đo giả mạo qua broker ({', '.join(n for n, _ in attempts)}) bị cầu MQTT từ chối, "
       f"bản sao số giữ nguyên, nhật ký ot.reading_rejected: {', '.join(reasons)}")


def _reachable(host, port):
    try:
        socket.create_connection((host, port), timeout=2).close()
        return True
    except OSError:
        return False


def demo_clamav(db, store, settings):
    print("(iv) Kiểm dịch mã độc ở cửa vào: mọi tệp tải lên qua ClamAV trước khi lưu")
    if not settings.clamav_host:
        fail("CLAMAV_HOST trống: chạy `make up-secure` (profile security) rồi thử lại")
    # The standard antivirus test string (eicar.org), harmless, recognised by every scanner. Kept in two halves
    # so that antivirus on a developer's machine does not quarantine this source file.
    eicar = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$" + b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    try:
        scan_content(eicar, settings.clamav_host, settings.clamav_port)
        fail("tệp EICAR lọt qua")
    except Exception as exc:
        code = getattr(exc, "code", type(exc).__name__)
        if code != "malware_detected":
            fail(f"ClamAV không trả lời ({code}); tệp bị từ chối theo nguyên tắc không quét được thì không nhận")
        ok("tệp thử EICAR bị từ chối (malware_detected); khi tải lên thật, Core ghi nhật ký file.malware_detected")
    scan_content("Biên bản họp giao ban.".encode(), settings.clamav_host, settings.clamav_port)
    ok("tệp sạch qua quét bình thường")


def demo_lineage(db, store, settings):
    print("(iii) Phả hệ và chất lượng dữ liệu")
    graph = lake.lineage_graph(db)
    if not graph["runs"]:
        fail("chưa có sự kiện phả hệ; chạy demo lake hoặc ot trước")
    for edge in graph["edges"]:
        print(f"      {edge['from']}  →  {edge['to']}")
    for run in graph["runs"][:6]:
        for output in run["outputs"]:
            checks = ", ".join(f"{a['assertion']}({a['column']}) {'đạt' if a['success'] else 'KHÔNG ĐẠT'}"
                               for a in output["assertions"])
            ok(f"{run['job']}: {output['name']}" + (f", {output['rows']} dòng, {checks}" if checks else ""))


def demo_audit(db, store, settings):
    print("(iv) Nhật ký kiểm toán không sửa được mà không bị phát hiện")
    application = db.scalar(select(Audit.application).where(Audit.seq.is_not(None)).limit(1))
    if application is None or db.bind.dialect.name != "postgresql":
        fail("cần PostgreSQL và ít nhất một dòng nhật ký")
    before = verify_chain(db, application)
    ok(f"chuỗi {application}: {before['checked']} dòng hợp lệ, đầu chuỗi seq {before['head']['seq']}")
    anchored = ((lake.latest_manifest(store, settings.s3_lake_bucket) or {}).get("audit_heads") or {}).get(application)
    # Edit the row the lake holds as head: rows written after the last export are not anchored yet.
    target = db.scalar(
        select(Audit)
        .where(Audit.application == application, Audit.seq == (anchored["seq"] if anchored else before["head"]["seq"]))
    )
    try:
        with db.begin_nested():
            db.execute(text("UPDATE audit_logs SET action = 'sua-len' WHERE id = :id"), {"id": target.id})
        fail("UPDATE không bị chặn")
    except Exception:
        ok("UPDATE trực tiếp bằng SQL bị trigger chặn (bảng chỉ cho ghi thêm)")
    db.rollback()
    # A table owner can switch the trigger off. Everything below happens in one transaction rolled back at the end.
    db.execute(text("ALTER TABLE audit_logs DISABLE TRIGGER audit_logs_no_change"))
    db.execute(text("UPDATE audit_logs SET action = 'sua-len' WHERE id = :id"), {"id": target.id})
    db.expire_all()
    broken = verify_chain(db, application)["broken"]
    ok(f"tắt trigger rồi sửa dòng seq {target.seq}: kiểm chuỗi báo {broken}")
    db.expire_all()
    rows = db.scalars(select(Audit).where(Audit.application == application, Audit.seq.is_not(None)).order_by(Audit.seq))
    prev = "0" * 64
    for row in rows:  # recompute every hash, as someone able to rewrite the whole table would
        row.prev_hash = prev
        row.entry_hash = prev = entry_digest(row, prev)
    db.flush()
    db.expire_all()
    ok(f"tính lại cả chuỗi: kiểm chuỗi trong CSDL báo ok={verify_chain(db, application)['ok']}")
    anchor = lake.check_anchor(db, store, settings, application)
    if anchor is None:
        print("      (chưa có bản xuất hồ dữ liệu nào giữ đầu chuỗi; chạy demo lake trước để thấy bước này)")
    else:
        if anchor["ok"]:
            fail("chuỗi tính lại vẫn khớp mọi đầu chuỗi trong hồ dữ liệu")
        ok(f"so với {anchor['checked']} đầu chuỗi đã chép ra hồ dữ liệu: lệch ở manifest {anchor['manifest'][:8]}…, khớp=False")
        if (lake.lock_status(store, settings) or {}).get("enabled"):
            answer = lake.try_erase_manifest(store, settings, anchor["manifest"])
            if answer != "refused":
                fail(f"xóa manifest giữ đầu chuỗi: {answer}")
            ok("kẻ có khóa kho lưu trữ thử xóa manifest giữ đầu chuỗi: bị từ chối (Object Lock), bản neo còn nguyên")
    db.rollback()
    ok(f"hoàn tác: chuỗi trở lại ok={verify_chain(db, application)['ok']}")


def _close_incident(db, settings, run_id: str, who: str = "ky-thuat-truc") -> bool:
    """The technician on duty marks the incident handled: the same change `POST /human-tasks/{id}/complete` makes
    for the run's owner, written here because the demo has no technician's session."""
    task = db.scalar(select(HumanTask).where(HumanTask.run_id == run_id, HumanTask.state == "pending"))
    if task is None:
        return False
    task.state, task.revision = "completed", task.revision + 1
    task.result = {"ket_qua": "Đã kiểm tra, hạ tải bơm, nhiệt độ về ngưỡng", "nguoi_xu_ly": who}
    db.flush()
    advance(db, run_id)
    ot._audit(db, settings.ot_application, "human_task.completed", task.id, {"run_id": run_id}, who)
    db.commit()
    return True


VIA = {"mqtt": "qua broker MQTT", "http": "qua API HTTP của dịch vụ", "direct": "giả lập, gọi thẳng (không qua broker)"}


def demo_trace(db, store, settings):
    print("(iii) Truy ngược chỉ số “Sự cố vượt ngưỡng đã xử lý” về dữ liệu nguồn")
    demo_ot(db, store, settings)
    db.expire_all()
    run = db.scalar(
        select(Run).where(Run.external_key.like("ot:%"), Run.state != "succeeded").order_by(Run.created_at.desc()).limit(1)
    )
    if run is not None and _close_incident(db, settings, run.id):
        db.expire_all()
        ok(f"kỹ thuật trực xử lý xong sự cố {run.id[:8]}… → {db.get(Run, run.id).state}")
    result = lake.export(db, store, settings)
    ok(f"xuất hồ dữ liệu: {len(result['files'])} tệp mới" if result["run_id"] else "xuất hồ dữ liệu: không có dòng mới")
    report = trace.incidents(db, store, settings, 365)
    metric = report["metric"]
    ok(f"chỉ số “{metric['name']}” = {metric['value']} (đang mở {metric['open']}); "
       f"truy được nguồn {report['traced']['with_source']}/{metric['value']}, "
       f"có trong hồ dữ liệu {report['traced']['in_lake']}/{metric['value']}")
    item = next((i for i in report["items"] if i["handled"]), None)
    if item is None:
        fail("chưa có sự cố nào đã xử lý")
    source = item["source"] or {}
    print(f"      sự cố {item['run_id'][:8]}…  thiết bị {item['device']}  vượt {item['breaches']}  ngưỡng {item['limits']}")
    print(f"      ← số đo {source.get('readings')} lúc {source.get('observed_at')} {VIA.get(source.get('via'), '?')}"
          + (f", topic {source.get('topic')}" if source.get("via") == "mqtt" else ""))
    print(f"      ← bản sao số {str(source.get('record_id'))[:8]}… phiên bản {source.get('revision')}")
    for title, place in (("lượt chạy", item["lake"]), ("phiên bản bản sao số", source.get("lake"))):
        if not place:
            print(f"      → {title}: chưa có trong hồ dữ liệu")
            continue
        q = place["quality"]
        print(f"      → {title} trong {place['file']}")
        ok(f"đọc lại bằng DuckDB: {'có dòng này' if place['found_in_file'] else 'KHÔNG thấy'}; "
           f"SHA-256 {'khớp' if place['sha256_matches'] else 'KHÔNG khớp'}; lượt xuất {q['rows']} dòng, "
           f"thiếu {sum(q['missing'].values())} ô khóa, trùng {q['duplicate_ids']} id")
    ok("cùng chuỗi này xem trên giao diện: /console/ › Phả hệ & chất lượng (tài khoản technical-admin)")


def demo_bench(db, store, settings, rows: int = 1_000_000):
    print(f"(i) Cùng một truy vấn phân tích trên CSDL giao dịch và trên hồ dữ liệu ({rows:,} dòng tổng hợp)".replace(",", "."))
    if db.bind.dialect.name != "postgresql":
        fail("cần PostgreSQL")
    result = bench.run(db, rows)
    mb = lambda n: f"{n / 1_000_000:.1f} MB".replace(".", ",")  # noqa: E731
    ok(f"PostgreSQL (bảng tạm, không chạm bảng thật): {mb(result['postgres_bytes'])}, nạp {result['postgres_load_s']} s")
    ok(f"Parquet (tệp tạm, DuckDB): {mb(result['parquet_bytes'])}, ghi {result['parquet_write_s']} s")
    for name, item in result["queries"].items():
        if not item["same_result"]:
            fail(f"{name}: hai bên ra kết quả khác nhau")
        ratio = item["postgres_ms"] / max(item["duckdb_parquet_ms"], 0.1)
        ok(f"{name}: PostgreSQL {item['postgres_ms']} ms, DuckDB trên Parquet {item['duckdb_parquet_ms']} ms "
           f"(nhanh hơn {ratio:.0f} lần), cùng kết quả")
    print(f"      trung vị {result['repeat']} lần chạy; số đo phụ thuộc máy, ý nghĩa ở thứ tự độ lớn")


DEMOS = {
    "lake": demo_lake,
    "ot": demo_ot,
    "lineage": demo_lineage,
    "audit": demo_audit,
    "clamav": demo_clamav,
    "trace": demo_trace,
    "bench": demo_bench,
}


def main():
    parser = argparse.ArgumentParser(prog="python -m dx_core.demo")
    parser.add_argument("name", choices=sorted(DEMOS))
    parser.add_argument("--rows", type=int, default=1_000_000, help="số dòng tổng hợp cho bench")
    args = parser.parse_args()
    settings = Settings(service_name="core")
    with Session(make_engine(settings.database_url)) as db:
        extra = {"rows": args.rows} if args.name == "bench" else {}
        DEMOS[args.name](db, BlobStore(settings), settings, **extra)


if __name__ == "__main__":
    main()
