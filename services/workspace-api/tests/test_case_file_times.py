# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""A dossier's files say when and by whom they were attached (#164)."""

from datetime import UTC, datetime, timedelta

from dx_workspace import models as m
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session
from test_task_files import act, upload
from test_workspace import make_case, make_form
from test_workspace import world as world  # Reuse the real two-service HTTP integration fixture.

API = "/workspace/v1"


def files_of(env, case_id):
    detail = act(env, "staff").get(f"{API}/cases/{case_id}")
    assert detail.status_code == 200, detail.text
    return detail.json(), {f["name"]: f for f in detail.json()["files"]}


def test_attached_files_carry_time_and_person_and_changes_are_logged(world):  # noqa: F811
    engine, users = world[2], world[7]
    first = upload(world, "staff", "to-trinh.txt")
    form = make_form(world)
    case = make_case(world, form, files=[first["id"]])

    detail, files = files_of(world, case["id"])
    assert files["to-trinh.txt"]["added_known"] is True
    assert files["to-trinh.txt"]["added_by"] == users["staff"]
    assert files["to-trinh.txt"]["added_by_name"]
    created_time = files["to-trinh.txt"]["added_at"]

    # Pretend the first file was attached an hour ago, then attach a second one now.
    with Session(engine) as db:
        db.execute(update(m.CaseFile).values(added_at=datetime.now(UTC) - timedelta(hours=1)))
        db.commit()
    second = upload(world, "staff", "bao-gia.txt")
    patched = act(world, "staff").patch(
        f"{API}/cases/{case['id']}",
        json={"expected_revision": detail["revision"], "file_ids": [first["id"], second["id"]]},
    )
    assert patched.status_code == 200, patched.text
    detail, files = files_of(world, case["id"])
    assert files["bao-gia.txt"]["added_at"] > files["to-trinh.txt"]["added_at"]
    assert files["to-trinh.txt"]["added_at"] != created_time  # kept its own (earlier) time, not reset

    # Removing a file drops its time; the log names what was added and removed.
    removed = act(world, "staff").patch(
        f"{API}/cases/{case['id']}",
        json={"expected_revision": detail["revision"], "file_ids": [second["id"]]},
    )
    assert removed.status_code == 200, removed.text
    with Session(engine) as db:
        assert [row.file_id for row in db.scalars(select(m.CaseFile).where(m.CaseFile.case_id == case["id"]))] == [
            second["id"]
        ]
        logs = [
            row.detail
            for row in db.scalars(
                select(m.Audit).where(m.Audit.resource_id == case["id"], m.Audit.action == "case.updated")
            )
        ]
    assert {"id": second["id"], "name": "bao-gia.txt"} in [f for d in logs for f in d.get("files_added", [])]
    assert {"id": first["id"], "name": "to-trinh.txt"} in [f for d in logs for f in d.get("files_removed", [])]


def test_files_attached_before_times_were_recorded_keep_the_dossier_time(world):  # noqa: F811
    engine = world[2]
    old = upload(world, "staff", "cu.txt")
    form = make_form(world)
    case = make_case(world, form, files=[old["id"]])
    with Session(engine) as db:  # a dossier from before this table existed has no rows
        db.execute(delete(m.CaseFile))
        db.commit()

    detail, files = files_of(world, case["id"])
    assert files["cu.txt"]["added_known"] is False
    assert files["cu.txt"]["added_at"] == detail["created_at"]

    # The next change records the old file with the dossier's time, and only the new one with now.
    new = upload(world, "staff", "moi.txt")
    patched = act(world, "staff").patch(
        f"{API}/cases/{case['id']}",
        json={"expected_revision": detail["revision"], "file_ids": [old["id"], new["id"]]},
    )
    assert patched.status_code == 200, patched.text
    detail, files = files_of(world, case["id"])
    assert files["cu.txt"]["added_known"] is True
    assert files["cu.txt"]["added_at"] == detail["created_at"]
    assert files["moi.txt"]["added_known"] is True
    assert files["moi.txt"]["added_at"] > detail["created_at"]
