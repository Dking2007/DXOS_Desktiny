# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""COPYRIGHT.md quotes the versions the repository really runs: images in compose and the Dockerfiles, libraries in
the lock files, and the project's own packages. Upgrading a component without updating the table fails here."""

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "COPYRIGHT.md"

# Display name in the table → image repository in compose.yaml.
IMAGES = {
    "postgresql": "postgres",
    "keycloak": "quay.io/keycloak/keycloak",
    "nginx": "nginx",
    "rustfs": "rustfs/rustfs",
    "valkey": "valkey/valkey",
    "alpine linux": "alpine",
    "onlyoffice docs": "onlyoffice/documentserver",
    "eclipse mosquitto": "eclipse-mosquitto",
    "clamav": "clamav/clamav",
}
DOCKERFILES = {"python": "infra/compose/api.Dockerfile", "node.js": "infra/compose/web.Dockerfile"}
# Display name → package name in a lock file, where they differ.
ALIASES = {
    "pdf.js": "pdfjs-dist",
    "lucide": "lucide-vue-next",
    "lobehub icons": "@lobehub/icons-static-svg",
    "vue flow": "@vue-flow/core",
    "tanstack vue query": "@tanstack/vue-query",
    "be vietnam pro": "@fontsource/be-vietnam-pro",
    "source sans 3": "@fontsource/source-sans-3",
    "playwright": "@playwright/test",
}
OWN = {
    "dx-core": "services/core-api/pyproject.toml",
    "dx-workspace": "services/workspace-api/pyproject.toml",
    "dx-platform-kit": "packages/platform-kit/pyproject.toml",
    "dx-flowkit": "packages/flowkit/pyproject.toml",
    "dx-piivn": "packages/pii-vn/pyproject.toml",
    "desktiny-plugin": "packages/desktiny-plugin/pyproject.toml",
    "@dx/workspace-web": "apps/workspace-web/package.json",
    "@dx/core-admin": "apps/core-admin/package.json",
    "@dx/web-shared": "apps/shared/package.json",
}


def rows() -> list[tuple[str, str]]:
    """(name, version) of every component row: five cells, a version cell, a name without markup."""
    found = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 5 or cells[0] in {"Thành phần", ""} or set(cells[0]) <= {"-"}:
            continue
        name = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cells[0]).strip("` ").lower()
        found.append((name, cells[1]))
    return found


def locked() -> dict[str, str]:
    found = {}
    for key, item in json.loads((ROOT / "package-lock.json").read_text(encoding="utf-8"))["packages"].items():
        if key.count("node_modules/") == 1 and key.startswith("node_modules/"):
            found[key.removeprefix("node_modules/").lower()] = item.get("version")
    lock = (ROOT / "requirements.lock").read_text(encoding="utf-8")
    found.update({m[1].lower(): m[2] for m in re.finditer(r"^([\w.-]+)(?:\[[^]]*\])?==([^\s;]+)", lock, re.M)})
    return found


def images() -> dict[str, str]:
    compose = (ROOT / "infra/compose/compose.yaml").read_text(encoding="utf-8")
    tags = dict(re.findall(r"^\s*image:\s*([^:\s]+):([^@\s]+)", compose, re.M))
    for name, path in DOCKERFILES.items():
        match = re.search(r"^FROM\s+[^:\s]+:([^@\s]+)", (ROOT / path).read_text(encoding="utf-8"), re.M)
        tags[name] = match[1]
    return tags


def own(path: str) -> str:
    file = ROOT / path
    if file.suffix == ".json":
        return json.loads(file.read_text(encoding="utf-8"))["version"]
    return tomllib.loads(file.read_text(encoding="utf-8"))["project"]["version"]


def test_quoted_versions_match_what_the_repository_runs():
    versions, tags, checked, wrong = locked(), images(), 0, []
    for name, quoted in rows():
        if name in IMAGES or name in DOCKERFILES:
            tag = tags.get(IMAGES.get(name, name), "")
            actual = re.match(r"[\d.]+\d", tag)[0] if re.match(r"[\d.]+\d", tag) else tag
        elif name in OWN:
            actual = own(OWN[name])
        else:
            actual = versions.get(ALIASES.get(name, name.replace(" ", "-")))
        if actual is None:
            continue
        checked += 1
        if actual != quoted:
            wrong.append(f"{name}: COPYRIGHT.md {quoted}, thực tế {actual}")
    assert not wrong, "\n".join(wrong)
    assert checked >= 55


def test_every_compose_image_is_listed():
    listed = {IMAGES[name] for name, _ in rows() if name in IMAGES}
    compose = (ROOT / "infra/compose/compose.yaml").read_text(encoding="utf-8")
    used = set(re.findall(r"^\s*image:\s*([^:\s]+):", compose, re.M))
    assert not used - listed, f"Image chưa có trong COPYRIGHT.md: {sorted(used - listed)}"
