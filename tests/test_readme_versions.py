# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""The technology table in both READMEs quotes the versions in the lock files."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def locked() -> dict[str, str]:
    found = {}
    for key, item in json.loads((ROOT / "package-lock.json").read_text(encoding="utf-8"))["packages"].items():
        if key.count("node_modules/") == 1 and key.startswith("node_modules/"):
            found[key.removeprefix("node_modules/").lower()] = item.get("version")
    lock = (ROOT / "requirements.lock").read_text(encoding="utf-8")
    found.update({m[1].lower(): m[2] for m in re.finditer(r"^([\w.-]+)(?:\[[^]]*\])?==([^\s;]+)", lock, re.M)})
    return found


@pytest.mark.parametrize("readme", ["README.md", "README_EN.md"])
def test_quoted_versions_match_the_lock_files(readme):
    versions, checked, wrong = locked(), 0, []
    for line in (ROOT / readme).read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) < 8 or not re.match(r"\d+\.\d", cells[3]):
            continue
        for name, quoted in zip(cells[2].split(" · "), cells[3].split(" · "), strict=False):
            actual = versions.get(name.lower().replace(" ", "-"))
            if actual:
                checked += 1
                if actual != quoted:
                    wrong.append(f"{name}: README {quoted}, lock {actual}")
    assert not wrong
    assert checked >= 15
