# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""20. AI drafts a process (and its form) from a description; everything it names is checked first."""

import json

from test_ai import API, as_, setup
from test_workspace import make_form
from test_workspace import world as world  # noqa: F401  Reuse the real two-service HTTP integration fixture.


def node(node_id, kind, label="", **data):
    return {"id": node_id, "type": kind, "label": label, "data": data}


def link(source, target, branch=None):
    return {"source": source, "target": target, "branch": branch}


def test_only_people_who_manage_processes_and_only_when_switched_on(world):  # noqa: F811
    form = make_form(world)
    body = {"description": "Trưởng phòng duyệt", "form_id": form["id"]}
    off = as_(world, "director").post(API + "/ai/processes/draft", json=body)
    assert off.status_code == 409 and off.json()["code"] == "ai_feature_disabled"
    setup(world, ["process_draft"])
    assert as_(world, "staff").post(API + "/ai/processes/draft", json=body).status_code == 403
    assert as_(world, "staff").post(API + "/ai/processes/form-draft", json={"description": "Đề nghị mua"}).status_code == 403
    missing = as_(world, "director").post(API + "/ai/processes/draft", json={**body, "form_id": "khong-co"})
    assert missing.status_code == 422 and missing.json()["code"] == "form_invalid"


def test_a_proposed_form_keeps_only_fields_the_form_designer_accepts(world):  # noqa: F811
    fake = setup(world, ["process_draft"])
    fake.answers["thiết kế biểu mẫu"] = json.dumps({
        "name": "Đề nghị mua sắm",
        "fields": [
            {"key": "Số tiền", "label": "Số tiền đề nghị", "type": "number", "required": True},
            {"key": "so_tien", "label": "Số tiền khác", "type": "number"},
            {"label": "Loại hàng", "type": "select", "options": ["Thiết bị", "Thiết bị", "Văn phòng phẩm"]},
            {"label": "Ghi chú", "type": "select"},
            {"label": "Ngày cần", "type": "datetime"},
            {"key": "x", "type": "text"},
        ],
    }, ensure_ascii=False)  # fmt: skip
    response = as_(world, "director").post(API + "/ai/processes/form-draft", json={"description": "Mua sắm theo giá trị"})
    assert response.status_code == 200, response.text
    form = response.json()
    assert form["name"] == "Đề nghị mua sắm"
    assert [(f["key"], f["type"]) for f in form["fields"]] == [
        ("so_tien", "number"), ("so_tien_2", "number"), ("loai_hang", "select"), ("ghi_chu", "text"), ("ngay_can", "text"),
    ]  # fmt: skip
    assert form["fields"][2]["options"] == ["Thiết bị", "Văn phòng phẩm"] and form["fields"][0]["required"] is True
    # What the AI proposed is accepted as is by the form designer's own endpoint.
    saved = as_(world, "director").post(API + "/forms", json={
        "name": form["name"], "fields": form["fields"],
        "approval_steps": [{"label": "Lãnh đạo phòng phê duyệt", "resolver": "department_manager"}],
    })  # fmt: skip  (what the form dialog sends)
    assert saved.status_code == 201, saved.text


def test_a_draft_names_only_what_exists_and_says_what_it_dropped(world):  # noqa: F811
    fake = setup(world, ["process_draft"])
    form = make_form(world)
    users = world[7]
    fake.answers["thiết kế quy trình"] = json.dumps({
        "name": "Công tác",
        "graph": {
            "nodes": [
                node("tp", "approval", "Trưởng phòng duyệt", resolver="department_manager", due_in_days=2),
                node("lon", "if", "Kinh phí lớn", conditions=[
                    {"field": "form.amount", "operator": "gte", "value": 5000000},
                    {"field": "form.so_tien", "operator": "gte", "value": 1},
                ]),
                node("kt", "consult", "Kế toán cho ý kiến", resolver="users", user_ids=[users["manager"], "nguoi-bia"]),
                node("gd", "approval", "Giám đốc duyệt", resolver="user", user_id="khong-ton-tai", allow_return="có"),
                node("goi", "http_request", "Gọi kế toán"),
                node("bao", "notify", "Báo người nộp", recipients=["owner", "ai-do"], title="Đã duyệt {title}"),
                node("xong", "finish", "Xong", result="approved"),
            ],
            "edges": [
                link("tp", "lon", "approve"), link("lon", "kt", "true"), link("lon", "bao", "false"),
                link("kt", "gd", "approve"), link("gd", "bao", "approve"), link("gd", "goi", "approve"),
                link("kt", "bao", "maybe"), link("tp", "lon", "approve"), link("bao", "xong"), link("xong", "bao"),
            ],
        },
        "understood": ["Trưởng phòng duyệt trước"],
        "questions": ["Kế toán là ai?"],
    }, ensure_ascii=False)  # fmt: skip
    response = as_(world, "director").post(
        API + "/ai/processes/draft", json={"description": "Trưởng phòng duyệt, kinh phí lớn thì kế toán và giám đốc", "form_id": form["id"]}
    )
    assert response.status_code == 200, response.text
    draft = response.json()
    nodes = {n["id"]: n for n in draft["graph"]["nodes"]}
    # A trigger for this form is added; the step type a draft may not use is dropped.
    assert nodes["trigger"]["data"]["form_id"] == form["id"] and nodes["trigger"]["data"]["event"] == "case.submitted"
    assert "goi" not in nodes
    # People and fields that do not exist are not kept.
    assert nodes["kt"]["data"]["user_ids"] == [users["manager"]]
    assert nodes["gd"]["data"]["user_id"] is None and nodes["gd"]["data"]["allow_return"] is True
    assert [c["field"] for c in nodes["lon"]["data"]["conditions"]] == ["form.amount"]
    assert nodes["bao"]["data"]["recipients"] == ["owner"]
    edges = {(e["source"], e["branch"], e["target"]) for e in draft["graph"]["edges"]}
    assert ("trigger", None, "tp") in edges and ("kt", "maybe", "bao") not in edges
    # Nothing follows the end of the process: the AI tends to notify after it.
    assert ("bao", None, "xong") in edges and ("xong", None, "bao") not in edges
    assert len(draft["graph"]["edges"]) == len(edges) == 7
    # Laid out left to right from the trigger.
    assert nodes["trigger"]["position"]["x"] < nodes["tp"]["position"]["x"] < nodes["lon"]["position"]["x"]
    notes = " ".join(draft["questions"])
    assert draft["questions"][0] == "Kế toán là ai?" and draft["understood"] == ["Trưởng phòng duyệt trước"]
    for said in ("Gọi kế toán", "so_tien", "Giám đốc duyệt", "Báo người nộp", "maybe", "allow_return", "sau “Xong”"):
        assert said in notes, said
    # The canvas shows what is still to fill in; once it is, the draft saves like any flow.
    assert any(e["node_id"] == "gd" for e in draft["errors"])
    nodes["gd"]["data"]["user_id"] = users["director"]
    saved = as_(world, "director").post(API + "/automations", json={"name": draft["name"], "graph": draft["graph"]})
    assert saved.status_code == 201, saved.text
    assert saved.json()["kind"] == "process" and saved.json()["enabled"] is False


def test_a_rejection_never_ends_on_the_approved_ending(world):  # noqa: F811
    """Gemini drafted this one-stop flow: both branches share "notify, then finish (approved)"."""
    fake = setup(world, ["process_draft"])
    form = make_form(world)
    fake.answers["thiết kế quy trình"] = json.dumps({"graph": {
        "nodes": [
            node("kt", "approval", "Tư pháp kiểm tra", resolver="user", user_id=world[7]["manager"]),
            node("bao", "notify", "Thông báo kết quả", recipients=["owner"], title="Kết quả {title}"),
            node("xong", "finish", "Hoàn tất", result="approved", message="Hồ sơ đã được duyệt"),
        ],
        "edges": [link("kt", "bao", "approve"), link("kt", "bao", "reject"), link("bao", "xong")],
    }}, ensure_ascii=False)  # fmt: skip
    response = as_(world, "director").post(
        API + "/ai/processes/draft", json={"description": "Kiểm tra, duyệt hay từ chối đều báo người dân", "form_id": form["id"]}
    )
    assert response.status_code == 200, response.text
    draft = response.json()
    nodes = {n["id"]: n for n in draft["graph"]["nodes"]}
    edges = {(e["source"], e["branch"], e["target"]) for e in draft["graph"]["edges"]}
    assert {("kt", "approve", "bao"), ("bao", None, "xong")} <= edges
    assert {("kt", "reject", "bao_tu_choi"), ("bao_tu_choi", None, "xong_tu_choi")} <= edges
    assert ("kt", "reject", "bao") not in edges
    assert nodes["bao_tu_choi"]["data"]["recipients"] == ["owner"]
    assert nodes["xong_tu_choi"]["data"]["result"] == "rejected" and nodes["xong_tu_choi"]["label"] == "Kết thúc (từ chối)"
    assert nodes["xong"]["data"]["result"] == "approved"
    assert any("Kết thúc (từ chối)" in q for q in draft["questions"])
    assert draft["errors"] == []
    # The dry run agrees: rejected stays rejected, and the person is still told.
    for decision, outcome in (("reject", "rejected"), ("approve", "approved")):
        run = as_(world, "director").post(
            API + "/automations/test",
            json={"graph": draft["graph"], "data": {"decisions": {"kt": decision}}},
        )
        assert run.status_code == 200, run.text
        assert run.json()["outcome"] == outcome, run.json()
        assert any(step["type"] == "notify" for step in run.json()["steps"])


def test_changing_the_canvas_by_words_sends_the_current_flow(world):  # noqa: F811
    fake = setup(world, ["process_draft"])
    form = make_form(world)
    current = {
        "nodes": [
            {**node("trigger", "trigger", event="case.submitted", form_id=form["id"]), "position": {"x": 0, "y": 0}},
            {**node("tp", "approval", "Trưởng phòng duyệt"), "position": {"x": 320, "y": 0}},
        ],
        "edges": [{"id": "e1", **link("trigger", "tp")}],
    }
    fake.answers["thiết kế quy trình"] = json.dumps({"graph": {
        "nodes": [current["nodes"][0], current["nodes"][1], node("hc", "approval", "Hành chính duyệt")],
        "edges": [link("trigger", "tp"), link("tp", "hc", "approve")],
    }}, ensure_ascii=False)  # fmt: skip
    response = as_(world, "director").post(
        API + "/ai/processes/draft",
        json={"description": "thêm bước hành chính duyệt sau trưởng phòng", "form_id": form["id"], "graph": current},
    )
    assert response.status_code == 200, response.text
    prompt = fake.calls[-1]["messages"][-1]["content"]
    assert "Đây là quy trình đang có" in prompt and '"id": "tp"' in prompt
    assert [n["id"] for n in response.json()["graph"]["nodes"]] == ["trigger", "tp", "hc"]
    assert response.json()["name"] == "Quy trình Đề nghị công tác"


def test_a_draft_with_no_steps_is_refused(world):  # noqa: F811
    fake = setup(world, ["process_draft"])
    form = make_form(world)
    fake.answers["thiết kế quy trình"] = '{"graph": {"nodes": [{"id": "x", "type": "webhook"}], "edges": []}}'
    response = as_(world, "director").post(API + "/ai/processes/draft", json={"description": "abc", "form_id": form["id"]})
    assert response.status_code == 502 and response.json()["code"] == "ai_bad_json"
