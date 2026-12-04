# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Cổng chỉ mở đúng những đường API không dùng phiên đăng nhập.

Gọi từng đường trong OpenAPI khi chưa đăng nhập. Đường nào API tự đòi đăng nhập thì cổng phải kiểm trước; đường nào không
đòi thì cổng phải cho qua. Thêm một đường công khai mà quên sửa infra/gateway/nginx.conf, hay mở nhầm một đường, đều làm
test này đỏ.
"""

import re
import sys
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from dx_platform.database import make_engine
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
CONF = (ROOT / "infra/gateway/nginx.conf").read_text(encoding="utf-8")


# The gateway chooses by path, not by method: reading the appearance is public (the sign-in page needs it), changing it
# is refused by the API itself.
CHECKED_BY_THE_API = {("PUT", "/workspace/v1/appearance")}


def public_paths(service: str) -> re.Pattern:
    found = re.findall(rf"location ~ (\^/{service}/v1/\S+\$) \{{(.*?)\n        \}}", CONF, re.S)
    assert len(found) == 1 and "auth_request" not in found[0][1]
    return re.compile(found[0][0])


def make_app(service: str, monkeypatch, tmp_path):
    monkeypatch.setenv("CREDENTIAL_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    monkeypatch.setenv("STORAGE_LOCAL_PATH", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    package = "dx_core" if service == "core" else "dx_workspace"
    source = str(ROOT / f"services/{service}-api/src")
    if source not in sys.path:
        sys.path.insert(0, source)
    module = __import__(f"{package}.main", fromlist=["create_app"])
    return module.create_app(engine=make_engine("sqlite:///:memory:"))


@pytest.mark.parametrize("service", ["core", "workspace"])
def test_gateway_opens_exactly_the_paths_without_a_session(service, monkeypatch, tmp_path):
    app = make_app(service, monkeypatch, tmp_path)
    public = public_paths(service)
    client = TestClient(app, raise_server_exceptions=False, follow_redirects=False)
    checked = 0
    for template, methods in app.openapi()["paths"].items():
        if not template.startswith(f"/{service}/v1/"):
            continue  # /health/* has no route at the gateway
        path = re.sub(r"\{[^}]+\}", "x", template)
        for method in methods:
            response = client.request(method.upper(), path)
            if (method.upper(), template) in CHECKED_BY_THE_API:
                assert response.status_code == 401
                continue
            asks = response.headers.get("content-type", "").startswith("application/json") and (
                response.json().get("code") == "authentication_required"
            )
            assert asks != bool(public.match(path)), f"{method.upper()} {template} → {response.status_code}"
            checked += 1
    assert checked > 40
    assert public.match(f"/{service}/v1/openapi.json") and public.match(f"/{service}/v1/docs")


def test_routes_left_out_of_openapi_are_opened_too(monkeypatch, tmp_path):
    """A packaged plugin's files have no schema entry; its sandboxed page has no origin, so no cookie goes with them."""
    hidden = sum(p.read_text(encoding="utf-8").count("include_in_schema=False")
                 for p in ROOT.glob("services/*-api/src/**/*.py"))  # fmt: skip
    assert hidden == 1, "a new route hidden from OpenAPI: decide whether the gateway opens it, then test it here"
    app = make_app("workspace", monkeypatch, tmp_path)
    response = TestClient(app, raise_server_exceptions=False).get("/workspace/v1/plugin-files/x/x/ui/a.js")
    assert response.status_code != 401  # the API serves it without a session (no tables here, hence no 404)
    assert public_paths("workspace").match("/workspace/v1/plugin-files/x/x/ui/a.js")


@pytest.mark.parametrize("service", ["core", "workspace"])
def test_every_other_api_path_is_asked_about_and_fails_closed(service):
    block = re.search(rf"location /{service}/v1/ \{{(.*?)\n        \}}", CONF, re.S).group(1)
    assert f"auth_request /_gate/{service};" in block
    assert "error_page 500 =502 @gate_down;" in block
    gate = re.search(rf"location = /_gate/{service} \{{(.*?)\n        \}}", CONF, re.S).group(1)
    assert "internal;" in gate and f"proxy_pass ${service}/internal/gate;" in gate
    # Set by the gateway, so a caller cannot pretend to be a preflight.
    assert CONF.count("proxy_set_header X-Original-Method $request_method;") == 4
