# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Sửa dòng đầu các lệnh mà pip cài vào $PREFIX/bin (uvicorn, alembic…): pip ghi đường dẫn .venv của thư mục mã nguồn,
nên xóa mã nguồn thì lệnh hỏng. Đổi sang Python gốc của .venv. `make install` gọi script này.

    .venv/bin/python scripts/fix_launchers.py /opt/desktiny/bin
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path


def fix(folder: Path, venv_python: str, base_python: str) -> list[str]:
    # pip writes `#!<python>`, or, when that path has a space or is too long for a shebang, a /bin/sh line that
    # runs `'''exec' "<python>" "$0" "$@"` on the next one.
    # os.path, not Path: the launchers hold POSIX paths, and Path would turn `/` into `\` on Windows.
    source = re.escape(os.path.dirname(venv_python).encode()) + rb"/python[0-9.]*"
    plain = re.compile(rb"#!" + source + rb"(?=[ \r\n])")
    wrapped = re.compile(rb"(#!/bin/sh\r?\n'''exec' )\"?" + source + rb"\"?(?= )")
    base = base_python.encode()
    fixed = []
    for path in sorted(p for p in folder.iterdir() if p.is_file() and not p.is_symlink()):
        body = path.read_bytes()
        new = body
        if plain.match(body):
            new = plain.sub(lambda _: b"#!" + base, body, count=1)
        elif wrapped.match(body):
            new = wrapped.sub(lambda found: found[1] + b'"' + base + b'"', body, count=1)
        if new != body:
            path.write_bytes(new)
            fixed.append(path.name)
    return fixed


if __name__ == "__main__":
    names = fix(Path(sys.argv[1]), sys.executable, sys._base_executable)
    print(f"Đã đổi Python của {len(names)} lệnh: {', '.join(names)}")
