# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Who may use a plugin: roles and departments chosen by an administrator (#166)."""

from dx_workspace import models as m
from sqlalchemy.orm import Session
from test_plugins import API, MANIFEST, as_, frame_token, plugin_get, upload
from test_plugins import plugin as plugin  # noqa: F401  # the approved example plugin
from test_workspace import make_case, make_form
from test_workspace import world as world  # Reuse the real two-service HTTP integration fixture.


def department_of(env, who):
    with Session(env[2]) as db:
        return db.get(m.User, env[7][who]).department_id


def set_access(env, revision, **access):
    response = as_(env, "director").put(
        f"{API}/plugins/{MANIFEST['id']}/access", json={"expected_revision": revision, **access}
    )
    return response


def slot_ids(env, who):
    return [item["plugin_id"] for item in as_(env, who).get(API + "/plugin-slots?slot=case.side").json()["items"]]


def test_everyone_uses_a_plugin_until_an_administrator_limits_it(world, plugin):  # noqa: F811
    _, _, approved = plugin
    assert approved["granted"]["access"] == {"roles": [], "departments": []}
    assert MANIFEST["id"] in slot_ids(world, "staff") and MANIFEST["id"] in slot_ids(world, "outsider")

    # Only managers of the administration department: staff and the other department lose it.
    limited = set_access(world, approved["revision"], roles=["manager", "director"],
                         departments=[department_of(world, "manager")])  # fmt: skip
    assert limited.status_code == 200, limited.text
    assert limited.json()["granted"]["access"]["roles"] == ["director", "manager"]
    assert MANIFEST["id"] in slot_ids(world, "manager")
    assert MANIFEST["id"] not in slot_ids(world, "staff")  # right department, wrong role
    assert MANIFEST["id"] not in slot_ids(world, "outsider")
    form = make_form(world)
    case = make_case(world, form, key="case-access")
    denied = as_(world, "staff").post(
        API + "/plugin-sessions", json={"plugin_id": MANIFEST["id"], "slot": "case.side", "case_id": case["id"]}
    )
    assert denied.status_code == 403 and denied.json()["code"] == "plugin_not_for_user"

    # Emptying the lists gives it back to everyone.
    opened = set_access(world, limited.json()["revision"], roles=[], departments=[])
    assert opened.status_code == 200 and MANIFEST["id"] in slot_ids(world, "staff")


def test_a_person_taken_out_loses_an_open_frame_at_once(world, plugin):  # noqa: F811
    _, _, approved = plugin
    form = make_form(world)
    case = make_case(world, form, key="case-frame-access")
    frame = frame_token(world, "staff", MANIFEST["id"], case_id=case["id"])
    assert plugin_get(world, frame, f"/cases/{case['id']}").status_code == 200
    assert set_access(world, approved["revision"], roles=["director"]).status_code == 200
    assert plugin_get(world, frame, f"/cases/{case['id']}").status_code in {401, 403}


def test_access_survives_an_upgrade_and_bad_choices_are_refused(world, plugin):  # noqa: F811
    _, _, approved = plugin
    bad = set_access(world, approved["revision"], departments=["khong-co"])
    assert bad.status_code == 422
    assert set_access(world, approved["revision"], roles=["superuser"]).status_code == 422
    assert as_(world, "staff").put(f"{API}/plugins/{MANIFEST['id']}/access",
                                   json={"expected_revision": approved["revision"], "roles": []}).status_code == 403  # fmt: skip
    kept = set_access(world, approved["revision"], roles=["manager"])
    assert kept.status_code == 200
    upgraded = upload(as_(world, "director"), "/plugins", {**MANIFEST, "version": "1.0.1"})
    assert upgraded.status_code == 201, upgraded.text
    assert upgraded.json()["granted"]["access"]["roles"] == ["manager"]
    with Session(world[2]) as db:
        assert db.query(m.Audit).filter(m.Audit.action == "plugin.access_changed").count() == 1
