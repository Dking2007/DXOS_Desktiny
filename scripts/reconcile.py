#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""GitOps reconciler: the running stack follows a Git ref, and heals itself between changes.

Each cycle:
  1. fetch, and resolve the target: a branch (`origin/main`) or the newest release tag (`tag:v*`);
  2. if it differs from what runs, check it out and `docker compose up -d --build`, then wait until every
     container is running and healthy; if that fails, go back to the previous commit and bring it up again;
  3. if nothing changed, still run `docker compose up -d`: a container that crashed or was deleted comes back. It then
     waits until every container is healthy again and says what it repaired, so a heal is confirmed, not assumed.

    python scripts/reconcile.py --ref tag:v* --once          # one pass, e.g. from a systemd timer or cron
    python scripts/reconcile.py --ref origin/main --interval 300
    python scripts/reconcile.py --ref tag:v* --once --dry-run  # print what it would do
    python scripts/reconcile.py --ref tag:v* --once --require-signed  # deploy only a signed commit or tag

With --require-signed a new version is deployed only if `git verify-tag` or `git verify-commit` accepts it, checked
against the keys in the service account's GnuPG keyring. Commits GitHub creates when a pull request is merged are
signed with GitHub's key (https://github.com/web-flow.gpg), so importing that key is enough for a team that merges
through pull requests; a commit pushed straight to the branch, or a key nobody imported, stops the deploy.
The systemd units in infra/systemd run one pass every minute.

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


def problems(profiles, run=sh):
    """Services that are missing, stopped or unhealthy, by name: what this cycle is about to repair."""
    wanted = set(run([*COMPOSE, *profiles, "config", "--services"]).split())
    rows = [json.loads(line) for line in run([*COMPOSE, *profiles, "ps", "--all", "--format", "json"]).splitlines() if line.strip()]
    seen, bad = set(), []
    for item in rows:
        seen.add(item.get("Service"))
        if item.get("State") == "exited" and item.get("ExitCode") == 0:
            continue
        if item.get("State") != "running" or item.get("Health") not in ("", "healthy"):
            bad.append(f"{item.get('Service')} ({item.get('Health') or item.get('State')})")
    return sorted(f"{name} (thiếu)" for name in wanted - seen) + sorted(bad)


def up(profiles, build, run=sh):
    run([*COMPOSE, *profiles, "up", "-d", "--remove-orphans", *(["--build"] if build else [])])


def wait_healthy(profiles, timeout, run=sh, sleep=time.sleep):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if healthy(profiles, run):
            return True
        sleep(5)
    return False


def signed(target, name, run=sh):
    """The release tag carries a valid signature, or the commit it points at does."""
    checks = ([["git", "verify-tag", name]] if name != target and not name.startswith("origin/") else [])
    for cmd in [*checks, ["git", "verify-commit", target]]:
        try:
            run(cmd)
            return True
        except subprocess.CalledProcessError:
            continue
    return False


def cycle(ref, profiles, timeout, dry_run=False, run=sh, sleep=time.sleep, log=print, require_signed=False):
    # The remote is the source of truth: a tag moved or deleted there is moved or deleted here too.
    run(["git", "fetch", "--quiet", "--tags", "--force", "--prune", "--prune-tags", "origin"])
    target, name = resolve(ref, run)
    current = run(["git", "rev-parse", "HEAD"])
    if target == current:
        broken = problems(profiles, run)
        if dry_run:
            log(f"Đang chạy đúng {name} ({current[:8]}); "
                + (f"sẽ dựng lại: {', '.join(broken)}." if broken else "mọi container khỏe."))
            return "noop"
        up(profiles, build=False, run=run)
        if not broken:
            log(f"Đang chạy đúng {name} ({current[:8]}), mọi container khỏe.")
            return "in_sync"
        log(f"Đang chạy đúng {name} ({current[:8]}); dựng lại: {', '.join(broken)}.")
        if wait_healthy(profiles, timeout, run, sleep):
            log("Đã tự phục hồi, mọi container khỏe.")
            return "healed"
        log(f"Chưa khỏe sau {timeout}s: {', '.join(problems(profiles, run)) or 'không rõ'}.")
        return "unhealthy"
    if run(["git", "status", "--porcelain", "--untracked-files=no"]):
        log("Có thay đổi chưa commit trong thư mục mã; không chuyển phiên bản.")
        return "dirty"
    if require_signed and not signed(target, name, run):
        log(f"{name} ({target[:8]}) chưa ký hoặc chữ ký không khớp khóa đã tin; không triển khai, vẫn chạy {current[:8]}.")
        return "unsigned"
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
    parser.add_argument(
        "--require-signed", action="store_true",
        help="chỉ triển khai tag hoặc commit có chữ ký hợp lệ theo khóa trong keyring GnuPG",
    )
    args = parser.parse_args()
    profiles = [p for name in (args.profile or ["workspace"]) for p in ("--profile", name)]
    while True:
        result = cycle(args.ref, profiles, args.timeout, args.dry_run, require_signed=args.require_signed)
        if args.once:
            return 1 if result in ("dirty", "rolled_back", "unhealthy", "unsigned") else 0
        time.sleep(args.interval)


if __name__ == "__main__":
    sys.exit(main())
