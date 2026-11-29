#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""GitOps reconciler: the running stack follows a Git ref, and heals itself between changes.

Each cycle:
  1. fetch, and resolve the target: a branch (`origin/main`) or the newest release tag (`tag:v*`);
  2. if it differs from what runs, check it out and `docker compose up -d --build`, then wait until every
     container is running and healthy; if that fails, go back to the previous commit and bring it up again;
  3. if nothing changed, still run `docker compose up -d`: a container that crashed or was deleted comes back.

    python scripts/reconcile.py --ref tag:v* --once          # one pass, e.g. from a systemd timer or cron
    python scripts/reconcile.py --ref origin/main --interval 300
    python scripts/reconcile.py --ref tag:v* --once --dry-run  # print what it would do

Only a clean working tree is moved: local edits make it stop rather than be overwritten. Configuration stays
in `.env` (not in Git), so secrets never pass through the repository.
"""

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ["docker", "compose", "--env-file", ".env", "-f", "infra/compose/compose.yaml"]


def sh(cmd, check=True):
    return subprocess.run(cmd, cwd=ROOT, check=check, capture_output=True, text=True).stdout.strip()


def semver_key(tag):
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", tag)
    return tuple(int(p) for p in match.groups()) if match else None


def resolve(ref, run=sh):
    if ref.startswith("tag:"):
        tags = [t for t in run(["git", "tag", "--list", ref[4:]]).splitlines() if semver_key(t)]
        if not tags:
            raise SystemExit(f"Không có tag nào khớp {ref[4:]}")
        ref = max(tags, key=semver_key)
    return run(["git", "rev-parse", f"{ref}^{{commit}}"]), ref


def healthy(profiles, run=sh):
    """Every container of the project is running, and healthy where it has a healthcheck.

    One-shot jobs (migrations, bucket setup) are skipped once they exited 0."""
    lines = run([*COMPOSE, *profiles, "ps", "--all", "--format", "json"]).splitlines()
    services = [json.loads(line) for line in lines if line.strip()]
    if not services:
        return False
    for item in services:
        if item.get("State") == "exited" and item.get("ExitCode") == 0:
            continue
        if item.get("State") != "running" or item.get("Health") not in ("", "healthy"):
            return False
    return True


def up(profiles, build, run=sh):
    run([*COMPOSE, *profiles, "up", "-d", "--remove-orphans", *(["--build"] if build else [])])


def wait_healthy(profiles, timeout, run=sh, sleep=time.sleep):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if healthy(profiles, run):
            return True
        sleep(5)
    return False


def cycle(ref, profiles, timeout, dry_run=False, run=sh, sleep=time.sleep, log=print):
    # The remote is the source of truth: a tag moved or deleted there is moved or deleted here too.
    run(["git", "fetch", "--quiet", "--tags", "--force", "--prune", "--prune-tags", "origin"])
    target, name = resolve(ref, run)
    current = run(["git", "rev-parse", "HEAD"])
    if target == current:
        if dry_run:
            log(f"Đang chạy đúng {name} ({current[:8]}); sẽ chạy `up -d` để dựng lại container thiếu.")
            return "noop"
        up(profiles, build=False, run=run)
        return "in_sync"
    if run(["git", "status", "--porcelain", "--untracked-files=no"]):
        log("Có thay đổi chưa commit trong thư mục mã; không chuyển phiên bản.")
        return "dirty"
    log(f"Chuyển {current[:8]} → {name} ({target[:8]})")
    if dry_run:
        return "would_deploy"
    run(["git", "checkout", "--quiet", "--detach", target])
    up(profiles, build=True, run=run)
    if wait_healthy(profiles, timeout, run, sleep):
        log(f"Đã triển khai {name}, mọi container khỏe.")
        return "deployed"
    log(f"{name} không khỏe sau {timeout}s; quay về {current[:8]}.")
    run(["git", "checkout", "--quiet", "--detach", current])
    up(profiles, build=True, run=run)
    return "rolled_back"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref", default="tag:v*", help="nhánh (origin/main) hoặc tag:<mẫu> lấy tag SemVer mới nhất")
    parser.add_argument("--profile", action="append", default=None, help="profile compose (mặc định workspace)")
    parser.add_argument("--interval", type=int, default=300, help="giây giữa hai lần kiểm")
    parser.add_argument("--timeout", type=int, default=600, help="giây chờ container khỏe")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    profiles = [p for name in (args.profile or ["workspace"]) for p in ("--profile", name)]
    while True:
        result = cycle(args.ref, profiles, args.timeout, args.dry_run)
        if args.once:
            return 1 if result in ("dirty", "rolled_back") else 0
        time.sleep(args.interval)


if __name__ == "__main__":
    sys.exit(main())
