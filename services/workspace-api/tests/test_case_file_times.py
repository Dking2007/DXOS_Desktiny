# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""A dossier's files say when and by whom they were attached (#164)."""

from datetime import UTC, datetime, timedelta

from dx_workspace import models as m
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session
from test_task_files import act, upload
from test_workspace import drain, make_case, make_form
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
    assert files["cu.txt"]["added_known"] is False  # written down with the dossier's time, still not a real one
    assert files["cu.txt"]["added_at"] == detail["created_at"]
    assert files["moi.txt"]["added_known"] is True
    assert files["moi.txt"]["added_at"] > detail["created_at"]


def test_files_can_be_added_while_the_dossier_is_with_the_approvers(world):  # noqa: F811
    engine, users = world[2], world[7]
    form = make_form(world, two_steps=True)
    case = make_case(world, form, files=[upload(world, "staff", "to-trinh-2.txt")["id"]])
    staff = act(world, "staff")
    assert (
        staff.post(
            f"{API}/cases/{case['id']}/submit", json={"expected_revision": 1}, headers={"Idempotency-Key": "s-164"}
        ).status_code
        == 202
    )
    drain(world)

    # The owner adds a file after submitting: no edit mode needed, the status stays as it was.
    extra = upload(world, "staff", "bo-sung.txt")
    added = staff.post(f"{API}/cases/{case['id']}/files", json={"file_ids": [extra["id"]]})
    assert added.status_code == 200, added.text
    assert extra["id"] in added.json()["file_ids"]
    detail, files = files_of(world, case["id"])
    assert detail["status"] == case_status(world, case["id"]) != "draft"
    assert files["bo-sung.txt"]["added_by"] == users["staff"] and files["bo-sung.txt"]["added_known"] is True
    # It says where the dossier stood: waiting on the first step, after the first submission.
    assert files["bo-sung.txt"]["added_status"] == "processing"
    assert files["bo-sung.txt"]["added_round"] == 1
    assert files["bo-sung.txt"]["added_step"]

    # The approver on the current step adds one too; the owner is told, and adding it again changes nothing.
    note = upload(world, "manager", "y-kien.txt")
    manager = act(world, "manager")
    assert manager.post(f"{API}/cases/{case['id']}/files", json={"file_ids": [note["id"]]}).status_code == 200
    again = manager.post(f"{API}/cases/{case['id']}/files", json={"file_ids": [note["id"]]})
    assert again.status_code == 200 and again.json()["file_ids"].count(note["id"]) == 1
    _, files = files_of(world, case["id"])
    assert files["y-kien.txt"]["added_by"] == users["manager"]
    assert files["y-kien.txt"]["added_step"] == files["bo-sung.txt"]["added_step"]  # the manager's own step
    assert files["to-trinh-2.txt"]["added_status"] == "draft" and files["to-trinh-2.txt"]["added_round"] == 0
    with Session(engine) as db:
        told = db.scalars(select(m.Notification).where(m.Notification.user_id == users["staff"])).all()
        assert any("gắn thêm 1 tài liệu" in n.title for n in told)
        assert db.scalar(select(m.Audit).where(m.Audit.action == "case.files_added", m.Audit.actor_id == users["manager"]))

    # Someone outside the dossier cannot, and nobody can once it is settled.
    stray = upload(world, "outsider", "la.txt")
    assert act(world, "outsider").post(f"{API}/cases/{case['id']}/files", json={"file_ids": [stray["id"]]}).status_code == 404
    with Session(engine) as db:
        db.execute(update(m.Case).where(m.Case.id == case["id"]).values(status="approved"))
        db.commit()
    late = upload(world, "staff", "muon.txt")
    closed = staff.post(f"{API}/cases/{case['id']}/files", json={"file_ids": [late["id"]]})
    assert closed.status_code == 409 and closed.json()["code"] == "case_closed"


def test_a_reader_who_is_not_on_the_dossier_cannot_add_files(world):  # noqa: F811
    actors, current = world[5], world[6]
    form = make_form(world)
    case = make_case(world, form)
    mine = upload(world, "manager", "khong-lien-quan.txt")
    # The manager reads the department's dossiers but has no step on this one.
    current[0] = actors["manager"]
    seen = world[0].get(f"{API}/cases/{case['id']}")
    response = world[0].post(f"{API}/cases/{case['id']}/files", json={"file_ids": [mine["id"]]})
    assert seen.status_code == 200
    assert response.status_code == 403 and response.json()["code"] == "case_attach_denied"


def case_status(env, case_id):
    return act(env, "staff").get(f"{API}/cases/{case_id}").json()["status"]
