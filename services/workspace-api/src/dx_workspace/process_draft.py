# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""20. A process drawn from a description: what the AI may propose, and how its proposal is cleaned.

The AI only drafts. Everything it names (people, units, form fields, exits) is checked against what
really exists; what cannot be kept is dropped and said in plain words, so the person reviewing the
draft on the canvas knows what to fill in. Nothing here saves or publishes a flow.
"""

from __future__ import annotations

import json
import re

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models as m
from . import schemas as s
from .automations import (
    DATA_MODELS,
    MAX_NODES,
    PROCESS_FIELDS,
    ROLE_RECIPIENTS,
    TERMINAL,
    offered,
    validate_graph,
)
from .text import fold

# Steps a drafted process may use: the ones people understand from a description.
STEP_TYPES = (
    "trigger", "approval", "consult", "if", "switch", "assign_task", "input", "request_info", "notify", "finish",
)  # fmt: skip
PEOPLE_STEPS = {"approval", "consult", "input"}
ROLES = {
    "staff": "nhân viên",
    "manager": "trưởng phòng, lãnh đạo đơn vị",
    "director": "giám đốc, ban giám đốc",
    "technical_admin": "quản trị kỹ thuật",
}
FIELD_TYPES = {"text", "textarea", "number", "date", "select", "checkbox"}
MAX_FIELDS = 30
COLUMN, ROW = 320, 160

STEP_GUIDE = """Các loại bước được dùng (type: data; các nhánh ra):
- trigger: {"event": "case.submitted", "required_documents": ["tên tài liệu phải nộp"]}; một nhánh ra (branch null). Luôn có đúng một bước này, id "trigger".
- approval (một người duyệt): {"resolver": "department_manager | role | user | users | owner", "role": "staff | manager | director | technical_admin", "role_scope": "department | organization", "user_id": "id", "user_ids": ["id"], "due_in_days": số ngày, "allow_return": true, "allow_reject": true, "instructions": "dặn người duyệt"}; nhánh "approve", "return", "reject".
- consult (nhiều người cho ý kiến cùng lúc): như approval, thường "resolver": "users" với "user_ids", "mode": "all | any"; nhánh "approve" (đồng ý), "reject" (không đồng ý).
- if (điều kiện): {"mode": "all | any", "conditions": [{"field": "form.<mã trường>", "operator": "eq | ne | gt | gte | lt | lte | contains | empty | not_empty", "value": giá trị}]}; nhánh "true", "false".
- switch (rẽ nhiều nhánh theo một trường): {"field": "form.<mã trường>", "cases": [{"label": "tên nhánh", "operator": "eq", "value": giá trị}]}; nhánh "case_1", "case_2"… theo thứ tự cases, và "default".
- assign_task (giao việc rồi chờ làm xong): {"title": "tên việc", "assignee_id": "id hoặc null", "due_in_days": số}; nhánh "completed", "cancelled".
- input (một người điền thêm thông tin): {"resolver": "owner | user | department_manager", "user_id": "id", "fields": [{"key": "ma_truong", "label": "Nhãn", "type": "text | textarea | number | date | select"}]}; nhánh "submitted".
- request_info (trả hồ sơ, yêu cầu người tạo bổ sung; kết thúc lượt này): {"message": "cần bổ sung gì"}; không có nhánh ra.
- notify (gửi thông báo): {"recipients": ["owner | department_manager | id người"], "title": "nội dung, chèn {title} là tên hồ sơ"}; một nhánh ra (branch null).
- finish (kết thúc hồ sơ): {"result": "approved | rejected", "message": "lời nhắn"}; luôn là bước cuối, không nối tiếp
  sang bước nào. Muốn báo kết quả thì đặt bước notify TRƯỚC finish.
Nhánh duyệt, trả lại, từ chối để trống thì hồ sơ kết thúc đúng như tên nhánh. Lãnh đạo đơn vị của người tạo hồ sơ là "resolver": "department_manager". Người cụ thể dùng đúng id trong danh sách nhân sự; không chắc là ai thì để "resolver": "user" với "user_id": null và nêu trong "questions"."""


def compact(graph: dict) -> str:
    """The parts of a graph the AI needs to read or edit it: no positions."""
    return json.dumps(
        {
            "nodes": [
                {"id": n["id"], "type": n["type"], "label": n.get("label", ""), "data": n.get("data") or {}}
                for n in graph.get("nodes", [])
            ],
            "edges": [
                {"source": e["source"], "target": e["target"], "branch": e.get("branch")}
                for e in graph.get("edges", [])
            ],
        },
        ensure_ascii=False,
    )


def slug(text: str, fallback: str) -> str:
    """A form field key from its label: "Số tiền đề nghị" becomes "so_tien_de_nghi"."""
    key = re.sub(r"[^a-z0-9]+", "_", fold(text)).strip("_")[:40].strip("_")
    if key and key[0].isdigit():
        key = "f_" + key
    return key or fallback


def lines(value, limit: int = 12) -> list[str]:
    return [str(item).strip()[:300] for item in (value if isinstance(value, list) else []) if str(item).strip()][
        :limit
    ]


def clean_form(raw) -> dict:
    """The form the AI proposes, reduced to fields the form designer accepts."""
    raw = raw if isinstance(raw, dict) else {}
    fields, keys = [], set()
    for index, item in enumerate(raw.get("fields") if isinstance(raw.get("fields"), list) else []):
        if not isinstance(item, dict) or not str(item.get("label") or "").strip():
            continue
        label = str(item["label"]).strip()[:200]
        key = slug(str(item.get("key") or label), f"truong_{index + 1}")
        while key in keys:
            key = f"{key[:36]}_{len(keys) + 1}"
        kind = item.get("type") if item.get("type") in FIELD_TYPES else "text"
        options = list(dict.fromkeys(str(o).strip()[:200] for o in item.get("options") or [] if str(o).strip()))
        if kind == "select" and not options:
            kind = "text"
        try:
            field = s.FormField(
                key=key, label=label, type=kind, required=bool(item.get("required")),
                options=options[:100] if kind == "select" else [],
            )  # fmt: skip
        except ValidationError:
            continue
        keys.add(key)
        fields.append(field.model_dump(mode="json", exclude_none=True))
        if len(fields) == MAX_FIELDS:
            break
    return {
        "name": str(raw.get("name") or "").strip()[:200] or "Biểu mẫu mới",
        "description": str(raw.get("description") or "").strip()[:2000],
        "fields": fields,
        "understood": lines(raw.get("understood")),
    }


class Cleaner:
    """Turns the AI's proposed graph into one the editor can load, noting everything it had to change."""

    def __init__(self, db: Session, form: m.Form):
        self.form = form
        self.users = set(db.scalars(select(m.User.id).where(m.User.active.is_(True))))
        self.departments = set(db.scalars(select(m.Department.id)))
        self.form_keys = {field["key"] for field in form.fields or []}
        self.notes: list[str] = []
        self.outputs: set[str] = set()

    def note(self, text: str):
        if text not in self.notes:
            self.notes.append(text)

    def readable(self, field: str) -> bool:
        """A field a condition may read: the form's own, the dossier's, or an earlier step's result."""
        head, _, rest = str(field).partition(".")
        if head == "form":
            return rest in self.form_keys
        return (not rest and head in PROCESS_FIELDS) or (bool(rest) and head in self.outputs)

    def people(self, data: dict, label: str):
        if data.get("user_id") and data["user_id"] not in self.users:
            self.note(f"Bước “{label}”: không tìm thấy người được nêu, chọn lại người xử lý.")
            data["user_id"] = None
        if data.get("user_ids"):
            kept = [uid for uid in data["user_ids"] if uid in self.users]
            if len(kept) < len(data["user_ids"]):
                self.note(f"Bước “{label}”: bỏ người không có trong danh sách nhân sự, kiểm tra lại người được hỏi.")
            data["user_ids"] = kept
        if data.get("department_id") and data["department_id"] not in self.departments:
            self.note(f"Bước “{label}”: không tìm thấy đơn vị được nêu, đang để đơn vị của hồ sơ.")
            data["department_id"] = None
        if data.get("form_field") and data["form_field"] not in self.form_keys:
            self.note(f"Bước “{label}”: biểu mẫu không có trường “{data['form_field']}” để lấy người xử lý.")
            data["form_field"] = None
        if data.get("resolver") == "user" and not data.get("user_id"):
            self.note(f"Bước “{label}”: chưa rõ ai xử lý, chọn người trên canvas.")

    def references(self, kind: str, data: dict, label: str):
        if kind in PEOPLE_STEPS:
            self.people(data, label)
        if kind == "assign_task":
            if data.get("assignee_id") and data["assignee_id"] not in self.users:
                self.note(f"Bước “{label}”: không tìm thấy người được giao việc, chọn lại.")
                data["assignee_id"] = None
            if data.get("department_id") and data["department_id"] not in self.departments:
                data["department_id"] = None
        if kind == "notify":
            wanted = [r for r in data.get("recipients") or [] if isinstance(r, str)]
            data["recipients"] = [r for r in wanted if r in ROLE_RECIPIENTS or r in self.users]
            if len(data["recipients"]) < len(wanted):
                self.note(f"Bước “{label}”: bỏ người nhận không xác định được.")
        if kind == "if":
            conditions = [c for c in data.get("conditions") or [] if isinstance(c, dict)]
            data["conditions"] = [c for c in conditions if self.readable(c.get("field", ""))]
            for gone in conditions:
                if gone not in data["conditions"]:
                    self.note(
                        f"Bước “{label}”: biểu mẫu không có trường “{str(gone.get('field', '')).removeprefix('form.')}”"
                        " cho điều kiện; thêm trường vào biểu mẫu hoặc sửa điều kiện."
                    )
        if kind == "switch" and data.get("field") and not self.readable(data["field"]):
            self.note(f"Bước “{label}”: biểu mẫu không có trường “{str(data['field']).removeprefix('form.')}” để rẽ nhánh.")
            data["field"] = ""

    def settle(self, kind: str, data: dict, label: str) -> dict:
        """The step's data as its model accepts it; keys the model refuses are dropped, said once."""
        model = DATA_MODELS[kind]
        for _ in range(3):
            try:
                return model.model_validate(data).model_dump(mode="json")
            except ValidationError as exc:
                bad = {str(error["loc"][0]) for error in exc.errors() if error.get("loc")}
                if not bad or not bad & set(data):
                    break
                data = {key: value for key, value in data.items() if key not in bad}
                self.note(f"Bước “{label}”: bỏ cấu hình không hợp lệ ({', '.join(sorted(bad))}), kiểm tra lại.")
        self.note(f"Bước “{label}”: cấu hình không dùng được, đang để mặc định.")
        return model().model_dump(mode="json")

    def graph(self, raw) -> dict:
        raw = raw if isinstance(raw, dict) else {}
        items = [n for n in raw.get("nodes") or [] if isinstance(n, dict)]
        ids: dict[str, str] = {}
        nodes: list[dict] = []
        trigger_id = None
        for item in items:
            kind, label = str(item.get("type") or ""), str(item.get("label") or "").strip()[:120]
            if kind not in STEP_TYPES:
                self.note(f"Bỏ bước “{label or kind}”: loại bước này chưa dùng được khi dựng bằng AI.")
                continue
            if kind == "trigger" and trigger_id:
                continue
            if len(nodes) == MAX_NODES:
                self.note(f"Quy trình dài quá {MAX_NODES} bước, phần sau đã bị bỏ.")
                break
            base = re.sub(r"[^A-Za-z0-9_-]+", "_", str(item.get("id") or kind))[:36].strip("_") or kind
            node_id, count = base, 1
            while node_id in ids.values():
                count += 1
                node_id = f"{base}_{count}"
            ids[str(item.get("id") or "")] = node_id
            if kind == "trigger":
                trigger_id = node_id
            self.outputs.add(re.sub(r"[^a-z0-9_]", "_", node_id.lower()))  # as automations.output_key names it
            nodes.append({"id": node_id, "type": kind, "label": label, "data": item.get("data")})
        if not trigger_id:
            trigger_id = "trigger" if "trigger" not in ids.values() else "trigger_start"
            nodes.insert(0, {"id": trigger_id, "type": "trigger", "label": "", "data": {}})
        for node in nodes:
            data = dict(node["data"]) if isinstance(node["data"], dict) else {}
            if node["type"] == "trigger":
                documents = [str(d).strip()[:200] for d in data.get("required_documents") or [] if str(d).strip()]
                data = {"event": "case.submitted", "form_id": self.form.id, "required_documents": documents[:20]}
            else:
                self.references(node["type"], data, node["label"] or node["id"])
            node["data"] = self.settle(node["type"], data, node["label"] or node["id"])
        by_id = {node["id"]: node for node in nodes}
        edges, seen = [], set()
        for item in raw.get("edges") or []:
            if not isinstance(item, dict):
                continue
            source, target = ids.get(str(item.get("source"))), ids.get(str(item.get("target")))
            if not source or not target or source == target or target == trigger_id:
                continue
            node = by_id[source]
            if node["type"] in TERMINAL:
                self.note(
                    f"Bỏ đường nối sau “{node['label'] or source}”: bước này kết thúc quy trình. "
                    f"Nối “{by_id[target]['label'] or target}” vào trước nó nếu vẫn cần."
                )
                continue
            exits = offered(node["type"], node["data"])
            branch = item.get("branch") or None
            if exits and branch not in exits:
                self.note(f"Bỏ một đường nối từ “{node['label'] or source}”: nhánh “{branch}” không có ở bước này.")
                continue
            if not exits:
                branch = None
            if (source, branch, target) in seen:
                continue
            seen.add((source, branch, target))
            edges.append({"id": f"{source}-{branch or 'next'}-{target}"[:90], "source": source, "target": target, "branch": branch})
        if not any(edge["source"] == trigger_id for edge in edges):
            first = next(
                (n["id"] for n in nodes if n["id"] != trigger_id and not any(e["target"] == n["id"] for e in edges)),
                None,
            )
            if first:
                edges.insert(0, {"id": f"{trigger_id}-next-{first}", "source": trigger_id, "target": first, "branch": None})
        self.split_rejections(nodes, edges)
        for node in nodes:
            node["position"] = {"x": 0, "y": 0}
        place(nodes, edges, trigger_id)
        return {"nodes": nodes, "edges": edges}

    def split_rejections(self, nodes: list[dict], edges: list[dict]):
        """A "reject" branch that runs into an "approved" ending would close the dossier as approved. AI drafts do this
        when both branches share one "notify, then finish" tail: give the rejection its own copy of that tail."""
        by_id = {node["id"]: node for node in nodes}
        copies: dict[str, str] = {}
        for edge in list(edges):
            if edge["branch"] != "reject":
                continue
            chain, current = [], edge["target"]
            while by_id[current]["type"] == "notify" and current not in chain:
                following = [e for e in edges if e["source"] == current]
                if len(following) != 1:
                    break
                chain.append(current)
                current = following[0]["target"]
            end = by_id[current]
            if end["type"] != "finish" or end["data"].get("result") != "approved":
                continue
            chain.append(current)
            if edge["target"] not in copies:
                if len(nodes) + len(chain) > MAX_NODES:
                    self.note(f"Nhánh từ chối dẫn tới “{end['label'] or end['id']}”, bước kết thúc là Đã duyệt: tách riêng.")
                    continue
                previous = None
                for node_id in chain:
                    original, new_id = by_id[node_id], f"{node_id}_tu_choi"
                    while new_id in by_id:
                        new_id += "_"
                    copy = {**original, "id": new_id, "data": dict(original["data"])}
                    if original["type"] == "finish":
                        copy["label"], copy["data"]["result"], copy["data"]["message"] = "Kết thúc (từ chối)", "rejected", ""
                    nodes.append(copy)
                    by_id[new_id] = copy
                    if previous:
                        edges.append({"id": f"{previous}-next-{new_id}"[:90], "source": previous, "target": new_id, "branch": None})
                    else:
                        copies[edge["target"]] = new_id
                    previous = new_id
                self.note(
                    f"Nhánh từ chối dẫn tới “{end['label'] or end['id']}” (kết thúc Đã duyệt): đã tách thành bước "
                    "“Kết thúc (từ chối)” riêng."
                )
            edge["target"] = copies[edge["target"]]
            edge["id"] = f"{edge['source']}-reject-{edge['target']}"[:90]


def place(nodes: list[dict], edges: list[dict], start: str):
    """Columns by distance from the trigger, rows centred within each column; unreachable steps last."""
    depth = {start: 0}
    queue = [start]
    while queue:
        current = queue.pop(0)
        for edge in edges:
            if edge["source"] == current and edge["target"] not in depth:
                depth[edge["target"]] = depth[current] + 1
                queue.append(edge["target"])
    last = max(depth.values(), default=0) + 1
    columns: dict[int, list[dict]] = {}
    for node in nodes:
        columns.setdefault(depth.get(node["id"], last), []).append(node)
    for column, members in columns.items():
        for row, node in enumerate(members):
            node["position"] = {"x": column * COLUMN, "y": (row - (len(members) - 1) / 2) * ROW}


def draft(db: Session, settings, raw, form: m.Form) -> dict:
    """The cleaned graph, what was changed on the way, and the problems still left for the canvas."""
    cleaner = Cleaner(db, form)
    graph = cleaner.graph(raw.get("graph") if isinstance(raw, dict) else None)
    raw = raw if isinstance(raw, dict) else {}
    return {
        "name": str(raw.get("name") or "").strip()[:200] or f"Quy trình {form.name}"[:200],
        "graph": graph,
        "understood": lines(raw.get("understood")),
        "questions": lines(raw.get("questions")) + cleaner.notes,
        "errors": validate_graph(db, settings, graph, "process"),
    }
