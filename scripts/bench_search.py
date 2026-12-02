# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Đo GET /workspace/v1/search có và không có chỉ mục trigram, cùng mã, cùng dữ liệu tổng hợp, trên PostgreSQL thật.

    DX_TEST_POSTGRES_URL=postgresql+psycopg://…/dx_test python scripts/bench_search.py [--messages 50000]

Tạo một cơ sở dữ liệu tạm, chạy migration, nạp dữ liệu, đo trung vị 5 lần mỗi từ khóa, kiểm hai cách ra cùng số kết quả rồi
xóa cơ sở dữ liệu. Đo cả lời gọi API (SQL, lọc quyền, dựng kết quả), không qua mạng và gateway.
"""

import argparse
import statistics
import sys
import time
from pathlib import Path

from sqlalchemy import insert, text, true
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
import test_search_postgres as t  # noqa: E402
from dx_workspace import discovery  # noqa: E402
from dx_workspace import models as m  # noqa: E402

WORDS = ["báo cáo", "kế hoạch", "đề nghị", "biên bản", "nghiệm thu", "thanh toán", "công tác", "tuyển dụng"]
QUERIES = ["quyết toán đợt", "không có đâu", "số 1999", "báo cáo", "ng"]


def body(n: int) -> str:
    rare = " quyết toán đợt" if n % 1000 == 0 else ""
    return f"{WORDS[n % 8]} {WORDS[n // 8 % 8]} số {n} gửi các phòng ban liên quan xem xét{rare}"


def fill(office, messages: int):
    me, unit = office.people["an"], office.units["an"]
    with Session(office.engine) as db:
        talk = m.Conversation(kind="group", title="Nhóm", created_by=me)
        db.add(talk)
        db.flush()
        db.add(m.ConversationMember(conversation_id=talk.id, user_id=me))
        db.execute(insert(m.Message), [
            {"conversation_id": talk.id, "seq": n + 1, "sender_id": me, "client_message_id": str(n), "body": body(n)}
            for n in range(messages)
        ])  # fmt: skip
        db.execute(insert(m.Task), [
            {"title": body(n), "description": body(n + 3), "creator_id": me, "department_id": unit,
             "status": "assigned"} for n in range(messages // 5)
        ])  # fmt: skip
        db.execute(insert(m.Case), [
            {"number": n + 1, "title": body(n), "form_id": office.form, "owner_id": me, "department_id": unit,
             "payload_record_id": str(n)} for n in range(messages // 5)
        ])  # fmt: skip
        db.commit()
        db.execute(text("ANALYZE"))
        size = db.scalar(text("SELECT pg_size_pretty(sum(pg_relation_size(i.name::regclass))) FROM "
                              "unnest(CAST(:names AS text[])) AS i(name)"), {"names": sorted(t.INDEXES)})  # fmt: skip
    print(f"{messages} tin nhắn, {messages // 5} công việc, {messages // 5} hồ sơ; năm chỉ mục chiếm {size}")


def measure(office, q: str) -> tuple[float, int]:
    times = []
    for _ in range(5):
        start = time.perf_counter()
        response = office.search("an", q)
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), response.json()["total"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--messages", type=int, default=50_000)
    args = parser.parse_args()
    if not t.URL:
        parser.error("Đặt DX_TEST_POSTGRES_URL tới một cơ sở dữ liệu thử.")
    with t.temporary_database() as url:
        t.alembic(url, "upgrade", "head")
        engine = t.make_engine(url)
        office = t.Office(engine)
        fill(office, args.messages)
        with_index = {q: measure(office, q) for q in QUERIES}
        discovery.narrow = discovery.narrow_messages = lambda *_: true()
        without = {q: measure(office, q) for q in QUERIES}
        engine.dispose()
    for q in QUERIES:
        (before, count), (after, same) = without[q], with_index[q]
        print(f"“{q}”: {count} kết quả; không chỉ mục {before:.0f} ms, có chỉ mục {after:.0f} ms")
        assert count == same, "hai cách phải ra cùng số kết quả"
    return 0


if __name__ == "__main__":
    sys.exit(main())
