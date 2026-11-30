# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Core không biết nghiệp vụ nào: chặn tên và chuỗi của Workspace lọt vào mã Core.

Core (Tầng 1) chỉ biết ứng dụng, schema, bản ghi, tệp, quy trình, nhật ký. Hồ sơ, phòng ban, phê duyệt, bài đăng…
là khái niệm của Workspace (Tầng 2) hay của gói nghiệp vụ. Script đọc mã Core bằng `tokenize`, xét mọi tên (biến,
hàm, lớp, thuộc tính) và mọi chuỗi dạng định danh ("cases", "/departments/{id}"); bỏ qua chú thích và câu văn.

    python scripts/check_core_vocabulary.py          # 0 nếu sạch, 1 kèm danh sách chỗ vi phạm
"""

import io
import re
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = [ROOT / "services/core-api/src", ROOT / "packages/platform-kit/src"]
# Bảng riêng của Workspace (services/workspace-api/.../models.py) mang nghĩa nghiệp vụ, cùng các từ tiếng Việt
# tương ứng. Bảng dùng chung tên với Core (audit_logs, outbox_events…) hay tên chung (users, roles, tasks) không có ở đây.
TERMS = [
    "cases", "case_id", "case_submission", "approval", "approval_task", "department", "organization", "delegation",
    "drive_file", "business_package", "installed_pack", "pack_template", "form_template", "process_scenario",
    "field_evidence", "ho_so", "ho-so", "phe_duyet", "phe-duyet", "phong_ban", "phong-ban", "cong_van", "cong-van",
]  # "case", "post", "folder" quá chung (case_sensitive, HTTP POST, thư mục tạm) nên chỉ cấm dạng cụ thể
WORD = re.compile(r"[a-z]+(?:[_-][a-z]+)*")
IDENT_STRING = re.compile(r"^[A-Za-z0-9_./{}:-]+$")  # chuỗi giống tên/đường dẫn, không phải câu văn


def _forms(term: str) -> set[str]:
    return {term} if term.endswith(("s", "_id")) else {term, term + "s"}


FORBIDDEN = set().union(*(_forms(t) for t in TERMS))


def _hits(text: str) -> list[str]:
    """Từ cấm xuất hiện như một đoạn của tên snake_case/kebab-case (`case_id`, `list_cases`, `/cases/{id}`)."""
    found = []
    for word in WORD.findall(text.lower()):
        parts = re.split(r"[_-]", word)
        for start in range(len(parts)):
            for end in range(start + 1, len(parts) + 1):
                for sep in ("_", "-"):
                    if sep.join(parts[start:end]) in FORBIDDEN:
                        found.append(sep.join(parts[start:end]))
                        break
    return found


def scan(path: Path) -> list[tuple[int, str, str]]:
    problems = []
    source = path.read_text(encoding="utf-8")
    previous = None
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        kind, text, (line, _), _, _ = token
        if kind == tokenize.NAME:
            problems += [(line, text, hit) for hit in _hits(text)]
        elif kind == tokenize.STRING:
            body = re.sub(r"^[rbuf]*('''|\"\"\"|'|\")", "", text, flags=re.I)[:-1].strip("'\"")
            docstring = previous in (None, tokenize.INDENT, tokenize.NEWLINE, tokenize.NL)
            if not docstring and IDENT_STRING.match(body):
                problems += [(line, text, hit) for hit in _hits(body)]
        if kind not in (tokenize.COMMENT, tokenize.NL):
            previous = kind
    return problems


def main(roots: list[Path] = CORE) -> int:
    bad = []
    for root in roots:
        for path in sorted(root.rglob("*.py")):
            if "dx_workspace" in path.read_text(encoding="utf-8"):
                bad.append(f"{path.relative_to(ROOT)}: Core không được nhắc tới dx_workspace")
            bad += [f"{path.relative_to(ROOT)}:{line}: {text} chứa “{hit}”" for line, text, hit in scan(path)]
    if bad:
        print("Từ của nghiệp vụ lọt vào Core:\n  " + "\n  ".join(bad))
        return 1
    print(f"Core sạch: không tên hay chuỗi nào thuộc nghiệp vụ ({len(FORBIDDEN)} dạng từ đã kiểm).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
