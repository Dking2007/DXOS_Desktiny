# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Mọi biến người vận hành đặt được trong compose.yaml đều có trong .env.example, kèm giá trị mẫu hoặc dòng chú thích."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_compose_variable_is_documented_in_env_example():
    compose = (ROOT / "infra/compose/compose.yaml").read_text(encoding="utf-8")
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    # `${PLUGIN_…}` inside the gateway template comment is nginx's own filter, not a variable.
    names = {name for name in re.findall(r"\$\{([A-Z][A-Z0-9_]*[A-Z0-9])[:?}-]", compose)}
    missing = sorted(name for name in names if not re.search(rf"^#?\s*{name}=", example, re.M))
    assert not missing, f".env.example thiếu: {', '.join(missing)}"
