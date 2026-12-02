# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Sửa dòng đầu các lệnh mà pip cài vào $PREFIX/bin (uvicorn, alembic…): pip ghi đường dẫn .venv của thư mục mã nguồn,
nên xóa mã nguồn thì lệnh hỏng. Đổi sang Python gốc của .venv. `make install` gọi script này.

    .venv/bin/python scripts/fix_launchers.py /opt/desktiny/bin
"""

from __future__ import annotations

import sys
from pathlib import Path


def fix(folder: Path, venv_python: str, base_python: str) -> list[str]:
    fixed = []
    for path in sorted(p for p in folder.iterdir() if p.is_file() and not p.is_symlink()):
        first, newline, rest = path.read_bytes().partition(b"\n")
        if first.startswith(b"#!" + str(Path(venv_python).parent).encode() + b"/python"):
            path.write_bytes(f"#!{base_python}".encode() + newline + rest)
            fixed.append(path.name)
    return fixed


if __name__ == "__main__":
    names = fix(Path(sys.argv[1]), sys.executable, sys._base_executable)
    print(f"Đã đổi Python của {len(names)} lệnh: {', '.join(names)}")
