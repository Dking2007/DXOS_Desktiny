# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Opt-in tests against a dedicated empty PostgreSQL database, never a production database."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from dx_core.models import Base, Record, Resource, Schema
from dx_platform.database import make_engine
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

URL = os.environ.get("DX_TEST_POSTGRES_URL", "")
pytestmark = pytest.mark.skipif(
    not URL, reason="Set DX_TEST_POSTGRES_URL to a disposable PostgreSQL database"
)


@pytest.fixture
def pg_engine():
    if not URL.startswith("postgresql") or "test" not in URL.rsplit("/", 1)[-1].lower():
        pytest.fail("DX_TEST_POSTGRES_URL must point to an explicitly named test database")
    engine = make_engine(URL)
    # Use a transaction-local unique schema, so tests never drop existing application tables.
    from uuid import uuid4

    schema = "dx_test_" + uuid4().hex
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = engine.execution_options(schema_translate_map={None: schema})
    Base.metadata.create_all(engine)
    yield engine
    with engine.begin() as connection:
        connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    engine.dispose()


def test_postgres_compare_and_swap_one_winner(pg_engine):
    with Session(pg_engine) as db:
        schema = Schema(application="test", owner="alice", name="test", json_schema={}, state="published")
        resource = Resource(application="test", owner="alice", kind="record")
        db.add_all([schema, resource])
        db.flush()
        record = Record(resource_id=resource.id, schema_id=schema.id, payload={})
        db.add(record)
        db.commit()
        record_id = record.id

    def write(value):
        with Session(pg_engine) as db:
            changed = db.execute(
                update(Record)
                .where(Record.id == record_id, Record.revision == 1)
                .values(revision=2, payload={"value": value})
            ).rowcount
            db.commit()
            return changed

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(write, ["one", "two"])) == [0, 1]


@pytest.mark.parametrize(
    ("service", "package"), [("core-api", "dx_core"), ("workspace-api", "dx_workspace")]
)
def test_migrations_build_the_schema_the_models_describe(service, package):
    """Every test builds its tables from the models; installs build them with the migrations. On PostgreSQL the two
    must agree, or an install runs on a schema the tests never saw (an index declared only in a migration, say)."""
    import subprocess
    import sys
    from pathlib import Path
    from uuid import uuid4

    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext
    from dx_platform.auth import AuthBase
    from sqlalchemy.engine import make_url

    if not URL.startswith("postgresql") or "test" not in URL.rsplit("/", 1)[-1].lower():
        pytest.fail("DX_TEST_POSTGRES_URL must point to an explicitly named test database")
    name = f"dx_test_mig_{uuid4().hex[:12]}"
    admin = make_engine(URL).execution_options(isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    url = make_url(URL).set(database=name).render_as_string(hide_password=False)
    root = Path(__file__).resolve().parents[1]
    try:
        done = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=root / "services" / service,
                              env={**os.environ, "DATABASE_URL": url}, capture_output=True, text=True)  # fmt: skip
        assert done.returncode == 0, done.stderr[-2000:]
        models = __import__(f"{package}.models", fromlist=["Base"])
        engine = make_engine(url)
        with engine.connect() as connection:
            context = MigrationContext.configure(connection, opts={"compare_type": True})
            differences = compare_metadata(context, [models.Base.metadata, AuthBase.metadata])
        assert differences == [], differences
        # Rolled back to this code after a newer release upgraded the database: the migrate job must not stop (#168).
        with engine.begin() as connection:
            connection.execute(text("UPDATE alembic_version SET version_num = 'ban_moi_hon_9999'"))
        again = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=root / "services" / service,
                               env={**os.environ, "DATABASE_URL": url}, capture_output=True, text=True)  # fmt: skip
        assert again.returncode == 0, again.stderr[-2000:]
        assert "mới hơn bản mã này" in again.stderr
        with engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar() == "ban_moi_hon_9999"
        engine.dispose()
    finally:
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


def test_two_first_readings_at_once_make_one_device_twin(pg_engine):
    """#50: a device's first two readings arriving together must not create two twins (nor two twin schemas)."""
    import threading

    from dx_core import ot
    from dx_platform.config import Settings

    settings = Settings(environment="test")
    devices = [f"may-bom-{n}" for n in range(12)]

    def send(device, value, start):
        start.wait()
        with Session(pg_engine) as db:
            return ot.ingest(db, settings, device, {"temperature": value})

    with ThreadPoolExecutor(max_workers=2) as pool:
        for device in devices:
            start = threading.Barrier(2)
            # Which of the two wins the race is not fixed; the other one updates the twin or is recorded as late.
            list(pool.map(lambda v, d=device, s=start: send(d, v, s), [40.0, 41.0]))

    with Session(pg_engine) as db:
        twins = ot.twins(db, settings)
        schemas = db.scalars(select(Schema).where(Schema.name == "device_twin")).all()
    assert sorted(t["device"] for t in twins) == sorted(devices)
    assert len(schemas) == 1


def test_the_lake_answers_an_analytic_query_like_postgres():
    """dx_core.bench: cùng truy vấn trên bảng tạm PostgreSQL và trên Parquet cho cùng kết quả, không để lại bảng."""
    from dx_core import bench
    from sqlalchemy import inspect

    engine = make_engine(URL)
    with Session(engine) as db:
        result = bench.run(db, rows=20_000, repeat=1)
    assert result["rows"] == 20_000 and result["parquet_bytes"] < result["postgres_bytes"]
    assert all(item["same_result"] for item in result["queries"].values())
    assert "bench_nhat_ky" not in inspect(engine).get_table_names()
