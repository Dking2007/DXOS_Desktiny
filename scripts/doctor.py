# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Tự chẩn đoán một bản cài Desktiny: máy, cấu hình, và stack đang chạy (nếu có). Chỉ đọc, không sửa gì.

    python3 scripts/doctor.py                    # hoặc: make doctor
    python3 scripts/doctor.py --project dxthu    # stack chạy với COMPOSE_PROJECT_NAME khác

Mỗi dòng là ĐẠT, CẢNH BÁO hoặc LỖI kèm cách sửa. Thoát 1 nếu có LỖI. Không in mật khẩu hay khóa nào.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "PUBLIC_BASE_URL", "POSTGRES_ADMIN_PASSWORD", "CORE_DB_PASSWORD", "WORKSPACE_DB_PASSWORD", "IDENTITY_DB_PASSWORD",
    "KEYCLOAK_ADMIN_PASSWORD", "WORKSPACE_CLIENT_SECRET", "CORE_ADMIN_CLIENT_SECRET", "WORKSPACE_SERVICE_CLIENT_SECRET",
    "SESSION_SECRET", "CREDENTIAL_ENCRYPTION_KEY", "S3_ACCESS_KEY", "S3_SECRET_KEY", "ONLYOFFICE_JWT_SECRET",
]
SAMPLE = ("REPLACE_WITH", "changeme", "password", "secret", "admin123")
SERVICES = ["postgres", "identity", "object-storage", "core-api", "core-worker", "gateway", "workspace-api",
            "workspace-worker", "workspace-web"]


class Report:
    def __init__(self):
        self.rows: list[tuple[str, str, str]] = []

    def add(self, level: str, what: str, hint: str = ""):
        self.rows.append((level, what, hint))
        mark = {"ok": "ĐẠT     ", "warn": "CẢNH BÁO", "fail": "LỖI     "}[level]
        print(f"  {mark} {what}" + (f"\n             → {hint}" if hint else ""))

    @property
    def failed(self) -> bool:
        return any(level == "fail" for level, _, _ in self.rows)


def run(cmd: list[str]) -> tuple[int, str]:
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, str(exc)
    return done.returncode, (done.stdout or done.stderr).strip()


def read_env(path: Path) -> dict[str, str]:
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def check_host(report: Report):
    print("\nMáy")
    code, out = run(["docker", "version", "--format", "{{.Server.Version}}"])
    if code:
        report.add("fail", "Docker không chạy hoặc không gọi được", "cài Docker, bật dịch vụ, thêm người dùng vào nhóm docker")
        return False
    report.add("ok", f"Docker {out}")
    code, out = run(["docker", "compose", "version", "--short"])
    major = int(out.split(".")[0].lstrip("v") or 0) if not code and out else 0
    if code or major < 2:
        report.add("fail", "thiếu Docker Compose v2 (lệnh `docker compose`)", "cài plugin docker-compose-plugin")
    else:
        report.add("ok", f"Docker Compose {out}")
    try:
        pages, size = os.sysconf("SC_PHYS_PAGES"), os.sysconf("SC_PAGE_SIZE")
        ram = pages * size / 2**30
        level = "ok" if ram >= 8 else "warn"
        report.add(level, f"RAM {ram:.1f} GiB", "" if level == "ok" else "bản đầy đủ cần khoảng 8 GiB; chạy `--profile core` nếu thiếu")
    except (ValueError, OSError, AttributeError):
        report.add("warn", "không đọc được dung lượng RAM")
    free = shutil.disk_usage(ROOT).free / 2**30
    report.add("ok" if free >= 15 else "warn", f"ổ đĩa còn {free:.0f} GiB",
               "" if free >= 15 else "image và dữ liệu cần khoảng 15 GiB; dọn bằng `docker system prune`")
    return True


def check_config(report: Report, env_path: Path) -> dict[str, str]:
    print("\nCấu hình")
    if not env_path.exists():
        report.add("fail", f"chưa có {env_path.name}", "chạy `python3 scripts/bootstrap.py --base-url http://localhost:8080`")
        return {}
    env = read_env(env_path)
    if os.name == "posix" and env_path.stat().st_mode & 0o077:
        report.add("warn", f"{env_path.name} người khác đọc được", f"chmod 600 {env_path.name}")
    missing = [k for k in REQUIRED if not env.get(k)]
    sample = [k for k in REQUIRED if any(s.lower() in env.get(k, "").lower() for s in SAMPLE) or 0 < len(env.get(k, "")) < 16]
    if missing:
        report.add("fail", f"thiếu giá trị: {', '.join(missing)}", "chạy lại bootstrap cho bản cài mới, hoặc điền tay")
    if sample:
        report.add("fail", f"giá trị mẫu hoặc quá ngắn: {', '.join(sample)}", "thay bằng chuỗi ngẫu nhiên (bootstrap tự sinh)")
    if not missing and not sample:
        report.add("ok", f"{len(REQUIRED)} khóa bí mật có giá trị riêng, không phải giá trị mẫu")
    url = env.get("PUBLIC_BASE_URL", "")
    if url.startswith("https://") and env.get("COOKIE_SECURE", "false") != "true":
        report.add("fail", "PUBLIC_BASE_URL là https nhưng COOKIE_SECURE khác true", "đặt COOKIE_SECURE=true")
    elif url:
        report.add("ok", f"địa chỉ công khai {url}")
    check_optional(report, env)
    if (ROOT / "infra/identity/generated/dx-realm.json").exists():
        report.add("ok", "cấu hình Keycloak đã sinh (infra/identity/generated)")
    else:
        report.add("fail", "thiếu infra/identity/generated/dx-realm.json", "chạy bootstrap")
    return env


def check_optional(report: Report, env: dict[str, str]):
    """Các biến tùy chọn mà sai thì dịch vụ vẫn chạy nhưng hành xử khác ý người cài."""
    keys = env.get("PACK_TRUSTED_KEYS", "")
    trusted = {}
    if keys:
        try:
            trusted = json.loads(keys)
            bad = [k for k, v in trusted.items()
                   if len(base64.b64decode((v if isinstance(v, str) else v.get("public_key", "")) or "", validate=False)) != 32]
        except (ValueError, AttributeError, TypeError):
            bad = ["(không phải JSON)"]
        # Chỉ báo có sai hay không: không in gì lấy từ biến này ra màn hình (CodeQL py/clear-text-logging).
        if bad:
            report.add("fail", "PACK_TRUSTED_KEYS sai: không phải JSON, hoặc có khóa không đủ 32 byte",
                       'JSON {"mã": {"name": "...", "public_key": "<base64 32 byte>"}} (desktiny-plugin keygen in ra khóa)')
        else:
            report.add("ok", "PACK_TRUSTED_KEYS hợp lệ (khóa Ed25519 32 byte)")
    if env.get("PACK_REQUIRE_SIGNATURE", "false").lower() == "true" and not trusted:
        report.add("fail", "PACK_REQUIRE_SIGNATURE=true nhưng chưa có khóa tin cậy: không cài được gói nào",
                   "thêm PACK_TRUSTED_KEYS hoặc đặt PACK_REQUIRE_SIGNATURE=false")
    mode = env.get("LAKE_LOCK_MODE", "COMPLIANCE")
    if mode not in ("COMPLIANCE", "GOVERNANCE"):
        report.add("fail", f"LAKE_LOCK_MODE={mode} không hợp lệ", "COMPLIANCE hoặc GOVERNANCE")
    elif mode == "COMPLIANCE" and env.get("LAKE_LOCK_DAYS", "365") not in ("0", ""):
        report.add("warn", f"hồ dữ liệu sẽ khóa ghi một lần COMPLIANCE {env.get('LAKE_LOCK_DAYS', '365')} ngày, không rút ngắn được",
                   "thử nghiệm thì đặt LAKE_LOCK_MODE=GOVERNANCE")


def probe(url: str) -> int | None:
    try:
        return urllib.request.urlopen(url, timeout=5).status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, OSError):
        return None


def check_stack(report: Report, env: dict[str, str], project: str):
    print(f"\nStack {project}")
    code, out = run(["docker", "ps", "-a", "--filter", f"label=com.docker.compose.project={project}",
                     "--format", "{{json .}}"])
    rows = [json.loads(line) for line in out.splitlines() if line.startswith("{")] if not code else []
    if not rows:
        port = int(env.get("GATEWAY_PORT") or 8080)
        with socket.socket() as sock:
            busy = sock.connect_ex(("127.0.0.1", port)) == 0
        report.add("warn" if busy else "ok",
                   f"stack chưa chạy; cổng {port} {'đang bị chương trình khác dùng' if busy else 'còn trống'}",
                   "đổi GATEWAY_PORT và PUBLIC_BASE_URL, hoặc tắt chương trình kia" if busy else "chạy `make up`")
        return
    by_service = {r.get("Labels", "").split("com.docker.compose.service=")[-1].split(",")[0]: r for r in rows}
    for service in SERVICES:
        row = by_service.get(service)
        if row is None:
            if service.startswith("workspace"):
                continue  # `--profile core` alone runs no Workspace
            report.add("fail", f"{service}: không có container", f"`docker compose ... up -d {service}`")
            continue
        status = row.get("Status", "")
        if row.get("State") != "running":
            report.add("fail", f"{service}: {status}", f"xem log: docker logs {row['Names']} --tail 50")
        elif "unhealthy" in status:
            report.add("fail", f"{service}: chạy nhưng không khỏe ({status})", f"docker logs {row['Names']} --tail 50")
        else:
            report.add("ok", f"{service}: {status}")
    for name in ("migrate", "storage-init"):
        for service, row in by_service.items():
            if name in service and row.get("State") == "exited" and "Exited (0)" not in row.get("Status", ""):
                report.add("fail", f"{service} kết thúc lỗi ({row['Status']})", f"docker logs {row['Names']}")
    base = env.get("PUBLIC_BASE_URL", "").rstrip("/") or f"http://localhost:{env.get('GATEWAY_PORT', '8080')}"
    local = f"http://127.0.0.1:{env.get('GATEWAY_PORT', '8080')}"
    for path, name in (("/core/v1/schemas", "Core API"), ("/workspace/v1/me", "Workspace API")):
        status = probe(local + path)
        if status == 401:
            report.add("ok", f"{name} trả lời qua cổng (401 khi chưa đăng nhập)")
        elif name == "Workspace API" and "workspace-api" not in by_service:
            continue
        else:
            report.add("fail", f"{name} qua cổng trả {status}", "502: dịch vụ chưa lên hoặc đã dừng; None: cổng chưa mở")
    status = probe(local + "/identity/realms/dx/.well-known/openid-configuration")
    report.add("ok" if status == 200 else "fail", f"Keycloak realm dx: {status}",
               "" if status == 200 else "đợi Keycloak khởi động (1–2 phút) hoặc xem log identity")
    if base.startswith("http://") and not base.startswith(("http://localhost", "http://127.0.0.1")):
        report.add("warn", f"{base} không mã hóa", "đặt sau reverse proxy có TLS, rồi PUBLIC_BASE_URL=https://…")
    if "clamav" in by_service:
        status = by_service["clamav"].get("Status", "")
        level = "ok" if "healthy" in status and "unhealthy" not in status else "warn"
        report.add(level, f"ClamAV: {status}", "" if level == "ok" else "lần đầu cần vài phút tải cơ sở dữ liệu virus")
    else:
        report.add("warn", "ClamAV không chạy: tệp tải lên không được quét mã độc", "`make up-secure`")


def main() -> int:
    parser = argparse.ArgumentParser(prog="scripts/doctor.py")
    parser.add_argument("--env", default=str(ROOT / ".env"))
    parser.add_argument("--project", default=os.environ.get("COMPOSE_PROJECT_NAME", "dx-workspace"))
    args = parser.parse_args()
    report = Report()
    print("Desktiny doctor: kiểm máy, cấu hình và stack (chỉ đọc)")
    docker = check_host(report)
    env = check_config(report, Path(args.env))
    if docker:
        check_stack(report, env, args.project)
    errors = sum(1 for level, _, _ in report.rows if level == "fail")
    warnings = sum(1 for level, _, _ in report.rows if level == "warn")
    print(f"\n{len(report.rows)} mục: {errors} lỗi, {warnings} cảnh báo.")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
