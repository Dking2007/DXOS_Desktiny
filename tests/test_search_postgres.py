# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""GET /search on a real PostgreSQL: same answers as the plain scan, same permissions, and an index that is used.

Opt-in like test_postgres.py: DX_TEST_POSTGRES_URL points to a disposable database whose name contains "test".
"""

import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import pytest
from dx_platform.auth import Actor
from dx_platform.database import make_engine
from dx_workspace import models as m
from dx_workspace.config import Settings
from dx_workspace.main import create_app
from dx_workspace.search_index import folded, folded_labels, narrow
from dx_workspace.seed import seed
from dx_workspace.text import fold, matches
from fastapi.testclient import TestClient
from sqlalchemy import delete, event, insert, select, text, update
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

URL = os.environ.get("DX_TEST_POSTGRES_URL", "")
pytestmark = pytest.mark.skipif(
    not URL, reason="Set DX_TEST_POSTGRES_URL to a disposable PostgreSQL database"
)
SERVICE = Path(__file__).resolve().parents[1] / "services/workspace-api"
KEY = "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="
INDEXES = {index.name for index in m.SEARCH_INDEXES}


def alembic(url, *command):
    done = subprocess.run([sys.executable, "-m", "alembic", *command], cwd=SERVICE,
                          env={**os.environ, "DATABASE_URL": url}, capture_output=True, text=True)  # fmt: skip
    assert done.returncode == 0, done.stderr[-2000:]


@contextmanager
def temporary_database(template="template1"):
    if not URL.startswith("postgresql") or "test" not in URL.rsplit("/", 1)[-1].lower():
        pytest.fail("DX_TEST_POSTGRES_URL must point to an explicitly named test database")
    name = f"dx_test_search_{uuid4().hex[:12]}"
    admin = make_engine(URL).execution_options(isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}" TEMPLATE "{template}"'))
    try:
        yield make_url(URL).set(database=name).render_as_string(hide_password=False)
    finally:
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


@pytest.fixture(scope="module")
def migrated():
    """A database the migrations built, copied for each test."""
    with temporary_database() as url:
        alembic(url, "upgrade", "head")
        yield make_url(url).database


def indexes(engine):
    with engine.connect() as connection:
        found = set(connection.scalars(text("SELECT indexname FROM pg_indexes WHERE schemaname = 'public'")))
    return found & INDEXES


class Office:
    """Two departments; `an` and `binh` are staff in different ones, `lan` is the director."""

    def __init__(self, engine):
        self.engine = engine
        self.settings = Settings(database_url=str(engine.url), credential_encryption_key=KEY, environment="test")
        self.app = create_app(self.settings, engine)
        self.actor = None
        self.app.dependency_overrides[self.app.state.auth.actor] = lambda: self.actor
        self.client = TestClient(self.app)
        people = [("an", "staff", "administration"), ("binh", "staff", "engineering"), ("lan", "director", None)]
        seed(engine, {"users": [{"subject": who, "display_name": who, "role": role, "department": unit}
                                for who, role, unit in people]})  # fmt: skip
        with Session(engine) as db:
            rows = {person.subject: person for person in db.scalars(select(m.User))}
            self.people = {name: person.id for name, person in rows.items()}
            self.units = {name: person.department_id for name, person in rows.items()}
            form = m.Form(name="Mẫu", owner_id=self.people["lan"], core_schema_id=str(uuid4()), fields=[],
                          approval_steps=[])  # fmt: skip
            db.add(form)
            db.flush()
            self.form = form.id
            db.commit()

    def search(self, who, q, application="workspace", **params):
        self.actor = Actor(who, application, {"staff"}, who)
        return self.client.get("/workspace/v1/search", params={"q": q, **params})

    def titles(self, who, q, kind):
        response = self.search(who, q, types=kind, limit=50)
        assert response.status_code == 200, response.text
        group = response.json()["groups"][kind]
        assert group["total"] == len(group["items"])
        return {item["id"] for item in group["items"]}

    def row(self, kind, owner, words, number=None):
        """One row of `kind` only `owner` (and whoever runs the unit) may see, saying `words`."""
        me, unit = self.people[owner], self.units[owner]
        with Session(self.engine) as db:
            if kind == "task":
                value = m.Task(title="Việc", description=words, creator_id=me, department_id=unit, status="assigned")
            elif kind == "case":
                value = m.Case(number=number or 1, title=words, form_id=self.form, owner_id=me, department_id=unit,
                               payload_record_id=str(uuid4()))  # fmt: skip
            elif kind == "file":
                value = m.DriveFile(name="tep.pdf", labels=["Mật", words], owner_id=me, core_file_id=str(uuid4()),
                                    resource_id=str(uuid4()), mime="application/pdf", size=1)  # fmt: skip
            elif kind == "post":
                value = m.Post(author_id=me, body=words, audience="department", department_id=unit)
            else:
                talk = m.Conversation(kind="group", title="Nhóm", created_by=me, last_seq=1)
                db.add(talk)
                db.flush()
                db.add(m.ConversationMember(conversation_id=talk.id, user_id=me))
                value = m.Message(conversation_id=talk.id, seq=1, sender_id=me, client_message_id="1", body=words)
            db.add(value)
            db.commit()
            return value.id


TEXT_COLUMN = {"task": (m.Task, "description"), "case": (m.Case, "title"), "file": (m.DriveFile, "name"),
               "post": (m.Post, "body"), "message": (m.Message, "body")}  # fmt: skip


@pytest.fixture
def office(migrated):
    with temporary_database(migrated) as url:
        engine = make_engine(url)
        yield Office(engine)
        engine.dispose()


@pytest.mark.parametrize("kind", list(TEXT_COLUMN))
def test_every_kind_is_found_without_accents_kept_current_and_shown_only_to_who_may_see_it(office, kind):
    mine = office.row(kind, "an", "Báo cáo ĐỊNH KỲ quý IV", number=41)
    theirs = office.row(kind, "binh", "Báo cáo định kỳ của đơn vị khác", number=42)
    for q in ("báo cáo", "BAO CAO", "bao c", "dinh ky", "Định Kỳ", "o cáo đ"):
        assert office.titles("an", q, kind) == {mine}, q
        assert office.titles("binh", q, kind) == {theirs}, q
    assert office.titles("an", "đơn vị khác", kind) == set()
    # An actor of another application, or someone Workspace does not know, gets nothing at all.
    assert office.search("an", "báo cáo", application="equipment").status_code == 403
    assert office.search("nguoi-la", "báo cáo").status_code == 403

    # Bulk statements skip the ORM: the index must follow the row, not the code that wrote it.
    model, column = TEXT_COLUMN[kind]
    with Session(office.engine) as db:
        db.execute(update(model).where(model.id == mine).values({column: "Tờ trình nâng cấp máy chủ"}))
        db.commit()
    assert office.titles("an", "to trinh", kind) == {mine}
    if kind != "file":  # a file keeps its label, which is searched too
        assert office.titles("an", "bao cao", kind) == set()
    with Session(office.engine) as db:
        db.execute(delete(model).where(model.id == mine))
        db.commit()
    assert office.titles("an", "to trinh", kind) == set()


def test_queries_that_are_empty_too_long_or_full_of_wildcards(office):
    plain = office.row("post", "an", "Giảm 50% chi phí, thư mục a_b, C:\\tam")
    office.row("post", "an", "Giảm 500 chi phí, thư mục axb")
    assert office.search("an", "a").status_code == 422
    assert office.search("an", "a" * 201).status_code == 422
    assert office.search("an", "x" * 200).json()["total"] == 0
    for q in ("   ", "\u0301\u0301", "ab\x00"):
        response = office.search("an", q)
        assert response.status_code == 200 and response.json()["total"] == 0
        assert set(response.json()["groups"]) == set(TEXT_COLUMN)
    for q in ("50%", "a_b", ":\\t"):
        assert office.titles("an", q, "post") == {plain}, q
    assert office.titles("an", "' OR 1=1 --", "post") == set()
    for q in ("²²", "9" * 60, "HS-000041"):
        assert office.search("an", q, types="case").status_code == 200
    number = office.row("case", "an", "Không liên quan", number=41)
    assert office.titles("an", "HS-000041", "case") == {number}


def test_limit_cuts_the_list_not_the_count_and_newest_comes_first(office):
    with Session(office.engine) as db:
        for n in range(12):
            db.add(m.Post(author_id=office.people["an"], body=f"Thông báo {n}", audience="organization",
                          created_at=m.utcnow().replace(year=2020 + n)))  # fmt: skip
        db.commit()
    group = office.search("binh", "thong bao", limit=5).json()["groups"]["post"]
    assert group["total"] == 12 and [item["snippet"] for item in group["items"]] == [
        f"Thông báo {n}" for n in (11, 10, 9, 8, 7)
    ]
    assert office.search("binh", "thong bao", limit=51).status_code == 422


def test_the_database_folds_text_the_way_the_code_does(office):
    words = [
        "Ủy ban nhân dân xã Đông Hải", "ĐƯỜNG Nguyễn Thị Minh Khai", "đặc biệt — “khẩn”", "e\u0301 tổ hợp rời",
        "CÔNG VĂN 12/QĐ-UBND", "naïve Ångström ÇA", "表 ưu đãi 🙂", "", "ỲỴỶỸ ƠƯ ẰẮẲẴẶ", "tab\tvà\nxuống dòng",
    ]  # fmt: skip
    with Session(office.engine) as db:
        for value in words:
            assert db.scalar(select(folded(text(":v").bindparams(v=value)))) == fold(value), value
        labels = m.DriveFile(name="a", labels=["Mật", 'có "nháy"'], owner_id=office.people["an"], mime="x", size=1,
                             core_file_id=str(uuid4()), resource_id=str(uuid4()))  # fmt: skip
        db.add(labels)
        db.flush()
        assert db.scalar(select(folded_labels(m.DriveFile.labels))) == 'mat co "nhay"'


def test_the_index_gives_the_rows_a_full_scan_gives_and_the_planner_uses_it(office):
    """On 20 000 messages: no row is lost, and `EXPLAIN` of the endpoint's own statement shows the trigram index."""
    parts = ["báo cáo", "kế hoạch", "đề nghị", "biên bản", "nghiệm thu", "thanh toán", "công tác", "tuyển dụng"]
    with Session(office.engine) as db:
        talk = m.Conversation(kind="group", title="Nhóm", created_by=office.people["an"])
        db.add(talk)
        db.flush()
        db.add(m.ConversationMember(conversation_id=talk.id, user_id=office.people["an"]))
        db.execute(insert(m.Message), [
            {"conversation_id": talk.id, "seq": n + 1, "sender_id": office.people["an"], "client_message_id": str(n),
             "body": f"{parts[n % 8]} {parts[n // 8 % 8]} số {n}" + (" Quyết toán Đợt" if n % 1000 == 0 else "")}
            for n in range(20_000)
        ])  # fmt: skip
        db.commit()
        db.execute(text("ANALYZE messages"))
        bodies = dict(db.execute(select(m.Message.id, m.Message.body)).all())
        for q in ("quyet toan dot", "Biên bản nghiệm", "số 1999", "ng", "không có đâu"):
            condition = narrow(db, q, folded(m.Message.body))
            found = set(db.scalars(select(m.Message.id).where(m.Message.deleted_at.is_(None), condition)))
            wanted = {key for key, body in bodies.items() if matches(q, body)}
            # Two letters are too few for a trigram: every row comes back and the endpoint does the matching.
            assert found == (wanted if len(q) > 2 else set(bodies)), q

    sent = []
    event.listen(office.engine, "before_cursor_execute", lambda *args: sent.append((args[2], args[3])))
    assert office.search("an", "quyết toán đợt", types="message", limit=50).json()["total"] == 20
    statement, parameters = next(item for item in sent if "dx_search_fold" in item[0])
    assert office.search("binh", "quyết toán đợt", types="message").json()["total"] == 0
    with office.engine.connect() as connection:
        plan = "\n".join(connection.exec_driver_sql("EXPLAIN " + statement, parameters).scalars())
    assert "ix_messages_search" in plan, plan


def test_an_existing_install_upgrades_with_its_rows_and_can_step_back(office):
    engine, database = office.engine, office.engine.url.render_as_string(hide_password=False)
    alembic(database, "downgrade", "workspace_0028")
    assert indexes(engine) == set()
    old = office.row("post", "an", "Bài viết có từ trước khi nâng cấp")
    alembic(database, "upgrade", "head")
    assert indexes(engine) == INDEXES
    assert office.titles("an", "bai viet", "post") == {old}
    alembic(database, "downgrade", "workspace_0028")
    with Session(engine) as db:
        assert db.get(m.Post, old).body.startswith("Bài viết")
        assert not db.scalar(text("SELECT count(*) FROM pg_proc WHERE proname LIKE 'dx_search_%'"))
