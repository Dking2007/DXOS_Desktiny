# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""GET /metrics: off by default, and nothing from a request but its method, route template and status is in it."""

import re
from uuid import uuid4

import pytest
from dx_core.main import create_app as core_app
from dx_platform.config import Settings as CoreSettings
from dx_platform.metrics import BUCKETS, install_metrics
from dx_workspace.config import Settings as WorkspaceSettings
from dx_workspace.main import create_app as workspace_app
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

KEY = "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="
SERVICES = {"core": (core_app, CoreSettings, "/core/v1/records/{}"),
            "workspace": (workspace_app, WorkspaceSettings, "/workspace/v1/cases/{}")}  # fmt: skip


def client(service, enabled, tmp_path):
    build, settings, path = SERVICES[service]
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    options = {"metrics_enabled": True} if enabled else {}
    app = build(settings(_env_file=None, credential_encryption_key=KEY, environment="test", storage_backend="local",
                         storage_local_path=str(tmp_path), **options), engine)  # fmt: skip
    return TestClient(app, raise_server_exceptions=False), path, app


@pytest.mark.parametrize("service", SERVICES)
def test_metrics_do_not_exist_unless_asked_for(service, tmp_path):
    http, _, _ = client(service, False, tmp_path)
    assert http.get("/metrics").status_code == 404


@pytest.mark.parametrize("service", SERVICES)
def test_labels_hold_the_route_and_never_what_was_asked(service, tmp_path):
    http, path, app = client(service, True, tmp_path)
    private = [str(uuid4()), "nguyen-van-a", "token-bi-mat", "khong-co-duong-nay", "PHUONGTHUCLA"]
    http.get(path.format(private[0]), params={"q": private[1]}, headers={"Authorization": f"Bearer {private[2]}"})
    http.get(f"/{private[3]}/{private[0]}")
    http.request(private[4], path.format(private[0]))
    http.get("/health/live")
    response = http.get("/metrics")
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/plain; version=0.0.4")
    body = response.text
    assert not [value for value in private if value in body]
    assert 'route="unmatched",status="404"' in body and 'method="OTHER"' in body and "/health" not in body
    assert re.search(rf'method="GET",route="{re.escape(path.split("{")[0])}{{\w+}}",status="40[13]"}} 1\n', body), body
    assert {name for labels in re.findall(r"\{(.+)\} ", body) for name in re.findall(r'(\w+)="', labels)} == {
        "method", "route", "status", "le"
    }  # fmt: skip
    assert "/metrics" not in app.openapi()["paths"]


def test_counts_durations_errors_and_readiness():
    app, healthy = FastAPI(), [True]

    @app.get("/things/{key}")
    def thing(key: str):
        if key == "crash":
            raise RuntimeError("bí mật")
        if key == "missing":
            raise HTTPException(404)
        return StreamingResponse(iter([b"a", b"b"]))

    def check():
        if not healthy[0]:
            raise RuntimeError("postgresql://user:password@host")

    install_metrics(app, True, check)
    http = TestClient(app, raise_server_exceptions=False)
    for key in ("1", "2", "crash", "missing"):
        http.get(f"/things/{key}")
    body = http.get("/metrics").text
    for status, count in (("200", 2), ("404", 1), ("500", 1)):
        assert f'dx_http_requests_total{{method="GET",route="/things/{{key}}",status="{status}"}} {count}\n' in body
    buckets = re.findall(r'duration_seconds_bucket\{.*le="(.+)"\} (\d+)', body)
    assert [limit for limit, _ in buckets] == [str(limit) for limit in BUCKETS] + ["+Inf"]
    counts = [int(count) for _, count in buckets]
    assert counts == sorted(counts) and counts[-1] == 4
    assert 'duration_seconds_count{method="GET",route="/things/{key}"} 4\n' in body and "\ndx_ready 1\n" in body
    healthy[0] = False
    body = http.get("/metrics").text
    assert "\ndx_ready 0\n" in body and "password" not in body
