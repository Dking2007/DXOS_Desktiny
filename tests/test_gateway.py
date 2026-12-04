# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Cổng chỉ mở đúng những đường API không dùng phiên đăng nhập.

Gọi từng đường khi chưa đăng nhập, kể cả đường không nằm trong OpenAPI (tệp trang của plugin đóng gói). Đường nào API tự
đòi đăng nhập thì cổng phải kiểm trước; đường nào không đòi thì cổng phải cho qua. Thêm một đường công khai mà quên sửa infra/gateway/nginx.conf, hay mở nhầm một đường, đều làm
test này đỏ.
"""

import re
import sys
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from dx_platform.database import make_engine
from fastapi.routing import APIRoute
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
    made = APIRoute.__init__

    def listed(self, *args, **options):  # paths left out of the published contract are still served
        made(self, *args, **{**options, "include_in_schema": True})

    monkeypatch.setattr(APIRoute, "__init__", listed)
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
    assert service == "core" or public.match("/workspace/v1/plugin-files/vn.vi-du/0123456789abcdef/ui/trang.html")
    assert public.match(f"/{service}/v1/openapi.json") and public.match(f"/{service}/v1/docs")


@pytest.mark.parametrize("service", ["core", "workspace"])
def test_every_other_api_path_is_asked_about_and_fails_closed(service):
    block = re.search(rf"location /{service}/v1/ \{{(.*?)\n        \}}", CONF, re.S).group(1)
    assert f"auth_request /_gate/{service};" in block
    assert "error_page 500 =502 @gate_down;" in block
    gate = re.search(rf"location = /_gate/{service} \{{(.*?)\n        \}}", CONF, re.S).group(1)
    assert "internal;" in gate and f"proxy_pass ${service}/internal/gate;" in gate
    # Set by the gateway, so a caller cannot pretend to be a preflight.
    assert CONF.count("proxy_set_header X-Original-Method $request_method;") == 4
