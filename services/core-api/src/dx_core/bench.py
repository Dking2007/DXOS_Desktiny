# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Đo một truy vấn phân tích trên PostgreSQL (CSDL giao dịch) và trên Parquet đọc bằng DuckDB (hồ dữ liệu).

Cùng một bộ dữ liệu tổng hợp, cấu trúc như bảng nhật ký (`id`, `application`, `action`, `actor`, `created_at`), cùng
câu truy vấn: đếm theo hành động và tháng, và đếm một hành động trong một năm. PostgreSQL đọc một bảng tạm (TEMP
TABLE, tự xóa khi hết phiên; không chạm bảng thật), DuckDB đọc một tệp Parquet trong thư mục tạm. Mỗi truy vấn chạy
`repeat` lần, lấy trung vị; lần đầu không bỏ, nên đây là số đo "nguội vừa" chứ không phải tối ưu nhất của mỗi bên.

    python -m dx_core.demo bench                 # 1 000 000 dòng
    python -m dx_core.demo bench --rows 5000000

Con số phụ thuộc máy; ý nghĩa là thứ tự độ lớn: truy vấn quét cả bảng để tổng hợp hợp với kho cột hơn kho dòng, và
chạy trên hồ dữ liệu thì không lấy tài nguyên của CSDL đang phục vụ người dùng.
"""

from __future__ import annotations

import os
import statistics
import tempfile
import time

from sqlalchemy import text
from sqlalchemy.orm import Session

ACTIONS = ["case.created", "case.submitted", "case.decision", "file.uploaded", "record.updated", "workflow.started",
           "human_task.completed", "ot.threshold_exceeded"]  # fmt: skip
QUERIES = {
    "đếm theo hành động và tháng": (
        "SELECT action, CAST(date_trunc('month', created_at) AS DATE) AS thang, count(*) FROM {t} GROUP BY 1, 2 ORDER BY 1, 2"
    ),
    "đếm một hành động trong một năm": (
        "SELECT count(*) FROM {t} WHERE action = 'case.decision' "
        "AND created_at >= TIMESTAMP '2025-01-01' AND created_at < TIMESTAMP '2026-01-01'"
    ),
}
# Cùng một công thức sinh dòng cho hai bên, viết theo cú pháp của từng bên: dòng thứ i giống hệt nhau ở hai nơi.
_LIST = ", ".join(f"'{a}'" for a in ACTIONS)
PG_ROW = (
    f"i AS id, 'app-' || (i % 5) AS application, (ARRAY[{_LIST}])[(i % {len(ACTIONS)}) + 1] AS action, "
    "'user-' || (i % 997) AS actor, TIMESTAMP '2024-01-01' + make_interval(mins => (i % 1051200)::int) AS created_at"
)
DUCK_ROW = (
    f"i AS id, 'app-' || (i % 5) AS application, list_value({_LIST})[(i % {len(ACTIONS)}) + 1] AS action, "
    "'user-' || (i % 997) AS actor, TIMESTAMP '2024-01-01' + to_minutes(CAST(i % 1051200 AS BIGINT)) AS created_at"
)


def _normal(rows) -> list[tuple]:
    return sorted(tuple(str(value) for value in row) for row in rows)


def _median(run, repeat: int) -> float:
    times = []
    for _ in range(repeat):
        started = time.perf_counter()
        run()
        times.append((time.perf_counter() - started) * 1000)
    return statistics.median(times)


def run(db: Session, rows: int = 1_000_000, repeat: int = 3) -> dict:
    import duckdb

    rows = int(rows)
    started = time.perf_counter()
    db.execute(text(f"CREATE TEMP TABLE bench_nhat_ky AS SELECT {PG_ROW} FROM generate_series(1, :rows) AS i"),
               {"rows": rows})  # fmt: skip
    db.execute(text("ANALYZE bench_nhat_ky"))
    pg_load = time.perf_counter() - started
    pg_bytes = db.execute(text("SELECT pg_total_relation_size('bench_nhat_ky')")).scalar()
    results = {}
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "bench_nhat_ky.parquet")
        con = duckdb.connect()
        started = time.perf_counter()
        con.execute(f"COPY (SELECT {DUCK_ROW} FROM range(1, {rows + 1}) t(i)) TO '{path}' (FORMAT PARQUET)")
        lake_load = time.perf_counter() - started
        lake_bytes = os.path.getsize(path)
        lake = f"read_parquet('{path}')"
        for name, sql in QUERIES.items():
            pg_sql, lake_sql = sql.format(t="bench_nhat_ky"), sql.format(t=lake)
            same = _normal(db.execute(text(pg_sql)).fetchall()) == _normal(con.execute(lake_sql).fetchall())
            results[name] = {
                "postgres_ms": round(_median(lambda q=pg_sql: db.execute(text(q)).fetchall(), repeat), 1),
                "duckdb_parquet_ms": round(_median(lambda q=lake_sql: con.execute(q).fetchall(), repeat), 1),
                "same_result": same,
            }
        con.close()
    db.rollback()  # the temp table goes with the transaction's session; nothing real was touched
    return {"rows": rows, "repeat": repeat, "postgres_bytes": pg_bytes, "parquet_bytes": lake_bytes,
            "postgres_load_s": round(pg_load, 2), "parquet_write_s": round(lake_load, 2), "queries": results}  # fmt: skip
