# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""make install: lệnh trong $PREFIX/bin không được trỏ về .venv của thư mục mã nguồn."""

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("fix_launchers", Path(__file__).resolve().parents[1] / "scripts/fix_launchers.py")
fix_launchers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fix_launchers)


def test_only_launchers_of_the_source_venv_are_rewritten(tmp_path):
    (tmp_path / "uvicorn").write_text("#!/nguon/.venv/bin/python3.13\nimport x\n")
    (tmp_path / "desktiny-migrate").write_text("#!/bin/sh\necho /nguon/.venv/bin/python\n")
    (tmp_path / "nhi-phan").write_bytes(b"\x7fELF\x00\n\xff")
    assert fix_launchers.fix(tmp_path, "/nguon/.venv/bin/python", "/usr/bin/python3.13") == ["uvicorn"]
    assert (tmp_path / "uvicorn").read_text() == "#!/usr/bin/python3.13\nimport x\n"
    assert (tmp_path / "desktiny-migrate").read_text().startswith("#!/bin/sh\n")
    assert (tmp_path / "nhi-phan").read_bytes() == b"\x7fELF\x00\n\xff"


def test_launchers_of_a_source_folder_with_a_space_are_rewritten_too(tmp_path):
    (tmp_path / "alembic").write_text("#!/bin/sh\n'''exec' \"/ma nguon/.venv/bin/python\" \"$0\" \"$@\"\n' '''\nimport x\n")
    assert fix_launchers.fix(tmp_path, "/ma nguon/.venv/bin/python", "/usr/bin/python3.13") == ["alembic"]
    assert (tmp_path / "alembic").read_text() == (
        "#!/bin/sh\n'''exec' \"/usr/bin/python3.13\" \"$0\" \"$@\"\n' '''\nimport x\n"
    )
