# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Request metrics in the Prometheus text format, off unless METRICS_ENABLED=true.

Labels are the method, the route template (`/workspace/v1/cases/{case_id}`, never the address asked for) and the
status, so no id, name or query reaches them and their number is bounded by the code. Counters live in this process:
with several uvicorn workers each would answer for itself, and the Compose file runs one.
"""

from __future__ import annotations

from collections import Counter
from threading import Lock
from time import perf_counter

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
METHODS = {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}
SKIPPED = {"/metrics", "/health/live", "/health/ready"}  # probes every few seconds would drown real traffic


def escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


class Metrics:
    def __init__(self):
        self.lock = Lock()
        self.requests: Counter = Counter()  # (method, route, status)
        self.buckets: Counter = Counter()  # (method, route, index of the first bucket that holds it)
        self.seconds: Counter = Counter()  # (method, route)

    def observe(self, method: str, route: str, status: int, seconds: float):
        bucket = next((i for i, limit in enumerate(BUCKETS) if seconds <= limit), len(BUCKETS))
        with self.lock:
            self.requests[method, route, status] += 1
            self.buckets[method, route, bucket] += 1
            self.seconds[method, route] += seconds

    def render(self, ready: bool) -> str:
        with self.lock:
            requests, buckets, seconds = dict(self.requests), Counter(self.buckets), dict(self.seconds)
        lines = [
            "# HELP dx_ready Whether the service can serve: its database (and storage, for Core) answers.",
            "# TYPE dx_ready gauge",
            f"dx_ready {int(ready)}",
            "# HELP dx_http_requests_total Requests answered, by method, route template and status.",
            "# TYPE dx_http_requests_total counter",
        ]
        for (method, route, status), count in sorted(requests.items()):
            lines.append(
                f'dx_http_requests_total{{method="{method}",route="{escape(route)}",status="{status}"}} {count}'
            )
        lines += [
            "# HELP dx_http_request_duration_seconds Time until the response starts, by method and route template.",
            "# TYPE dx_http_request_duration_seconds histogram",
        ]
        name = "dx_http_request_duration_seconds"
        for (method, route), total in sorted(seconds.items()):
            labels, count = f'method="{method}",route="{escape(route)}"', 0
            for index, limit in enumerate((*BUCKETS, "+Inf")):
                count += buckets[method, route, index]
                lines.append(f'{name}_bucket{{{labels},le="{limit}"}} {count}')
            lines += [f"{name}_sum{{{labels}}} {total:.6f}", f"{name}_count{{{labels}}} {count}"]
        return "\n".join(lines) + "\n"


class MetricsMiddleware:
    def __init__(self, app, metrics: Metrics):
        self.app, self.metrics = app, metrics

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] in SKIPPED:
            return await self.app(scope, receive, send)
        start, seen = perf_counter(), []

        async def watch(message):
            # A stream (a file, an assistant's answer) counts until it starts: its length is not the server's speed.
            if message["type"] == "http.response.start" and not seen:
                seen.append((message["status"], perf_counter() - start))
            await send(message)

        try:
            await self.app(scope, receive, watch)
        except Exception:
            seen = seen or [(500, perf_counter() - start)]  # the server answers 500 for it, outside this middleware
            raise
        finally:
            if seen:
                method = scope["method"] if scope["method"] in METHODS else "OTHER"
                route = getattr(scope.get("route"), "path_format", None) or "unmatched"
                self.metrics.observe(method, route, *seen[0])


def install_metrics(app: FastAPI, enabled: bool, check):
    """Count requests and serve `GET /metrics`. `check` raises when the service is not ready."""
    if not enabled:
        return
    metrics = Metrics()
    app.add_middleware(MetricsMiddleware, metrics=metrics)

    @app.get("/metrics", include_in_schema=False)
    def read():
        try:
            check()
            ready = True
        except Exception:
            ready = False
        return PlainTextResponse(metrics.render(ready), media_type="text/plain; version=0.0.4; charset=utf-8")
