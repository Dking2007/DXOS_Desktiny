# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Documents judges read stay true to the repository: every relative link opens a file that exists, and every
`make` command they quote is a real target. A renamed file or a removed target fails here, not in front of a judge."""

import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DOCS = sorted(
    [ROOT / name for name in ("README.md", "README_EN.md", "BUILD.md", "SECURITY.md", "SELF_REVIEW.md", "CONTRIBUTING.md", "COPYRIGHT.md")]
    + list((ROOT / "docs").glob("*.md"))
)
LINK = re.compile(r"\]\(([^)\s]+)\)")
MAKE = re.compile(r"`make ([a-z][a-z0-9-]*[a-z0-9])(?![-*\w])")  # `make demo-*` names a family, not a target


def targets() -> set[str]:
    text = (ROOT / "Makefile").read_text(encoding="utf-8")
    found = set()
    for line in text.splitlines():
        match = re.match(r"^([a-z][a-z0-9 -]*):(?!=)", line)
        if match:
            found.update(match.group(1).split())
    return found


def test_relative_links_open_existing_files():
    broken = []
    for doc in (d for d in DOCS if d.exists()):
        for target in LINK.findall(doc.read_text(encoding="utf-8")):
            if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                continue
            path = unquote(target.split("#")[0])
            if path and not (doc.parent / path).exists():
                broken.append(f"{doc.relative_to(ROOT)} → {target}")
    assert not broken, "\n".join(broken)


def test_quoted_make_commands_exist():
    known, missing = targets(), []
    for doc in (d for d in DOCS if d.exists()):
        for name in MAKE.findall(doc.read_text(encoding="utf-8")):
            if name not in known:
                missing.append(f"{doc.relative_to(ROOT)}: make {name}")
    assert not missing, "\n".join(sorted(set(missing)))
