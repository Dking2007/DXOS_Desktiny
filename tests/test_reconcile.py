# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
import importlib.util
import json
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "reconcile.py"
spec = importlib.util.spec_from_file_location("reconcile", SCRIPT)
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


class FakeHost:
    """Answers git and docker compose like a host would, and records what was run."""

    def __init__(self, head="aaa", tags="v0.3.0\nv0.10.0\nv0.4.0\nnot-semver", dirty="", health="healthy", gone=(),
                 signed=()):
        self.head, self.tags, self.dirty, self.health, self.calls = head, tags, dirty, health, []
        self.signed = set(signed)  # what `git verify-tag` / `git verify-commit` accept
        self.gone = set(gone)  # services whose container was deleted; `up -d` brings them back

    def __call__(self, cmd, check=True):
        self.calls.append(cmd)
        if cmd[:2] == ["git", "tag"]:
            return self.tags
        if cmd[:2] == ["git", "rev-parse"]:
            return self.head if cmd[2] == "HEAD" else {"v0.10.0^{commit}": "bbb", "origin/main^{commit}": "aaa"}[cmd[2]]
        if cmd[:2] in (["git", "verify-tag"], ["git", "verify-commit"]):
            if cmd[2] not in self.signed:
                raise subprocess.CalledProcessError(1, cmd)
            return ""
        if cmd[:2] == ["git", "status"]:
            return self.dirty
        if cmd[:2] == ["git", "checkout"]:
            self.head = cmd[-1]
            return ""
        if "config" in cmd:
            return "core-api\ngateway\ncore-migrate"
        if "up" in cmd:
            self.gone.clear()
        if "ps" in cmd:
            return "\n".join(
                json.dumps(row)
                for row in (
                    {"Service": "core-api", "State": "running", "Health": self.health},
                    {"Service": "gateway", "State": "running", "Health": ""},
                    {"Service": "core-migrate", "State": "exited", "ExitCode": 0, "Health": ""},
                )
                if row["Service"] not in self.gone
            )
        return ""

    def ran(self, *words):
        return [c for c in self.calls if all(w in c for w in words)]


PROFILES = ["--profile", "workspace"]


def test_newest_semver_tag_is_the_target_not_the_last_in_text_order():
    assert rc.resolve("tag:v*", FakeHost()) == ("bbb", "v0.10.0")


def test_a_new_tag_is_checked_out_built_and_waited_for():
    host = FakeHost()
    assert rc.cycle("tag:v*", PROFILES, 30, run=host, sleep=lambda _: None, log=lambda _: None) == "deployed"
    assert host.head == "bbb" and host.ran("up", "--build")


def test_unhealthy_release_rolls_back_to_the_previous_commit():
    host = FakeHost(health="unhealthy")
    result = rc.cycle("tag:v*", PROFILES, 0, run=host, sleep=lambda _: None, log=lambda _: None)
    assert result == "rolled_back" and host.head == "aaa" and len(host.ran("up", "--build")) == 2


def test_in_sync_still_brings_missing_containers_back_without_rebuilding():
    host = FakeHost(head="aaa")
    assert rc.cycle("origin/main", PROFILES, 30, run=host, log=lambda _: None) == "in_sync"
    assert host.ran("up", "-d") and not host.ran("--build")


def test_a_deleted_container_is_brought_back_and_the_heal_is_confirmed():
    host, said = FakeHost(head="aaa", gone={"gateway"}), []
    assert rc.cycle("origin/main", PROFILES, 30, run=host, sleep=lambda _: None, log=said.append) == "healed"
    assert "gateway (thiếu)" in said[0] and said[-1] == "Đã tự phục hồi, mọi container khỏe."
    assert not host.ran("--build")


def test_a_heal_that_does_not_come_back_healthy_is_reported():
    host, said = FakeHost(head="aaa", health="unhealthy"), []
    assert rc.cycle("origin/main", PROFILES, 0, run=host, sleep=lambda _: None, log=said.append) == "unhealthy"
    assert "core-api (unhealthy)" in said[-1]


def test_an_unsigned_release_is_not_deployed():
    host, said = FakeHost(head="aaa"), []
    assert rc.cycle("tag:v*", PROFILES, 30, run=host, log=said.append, require_signed=True) == "unsigned"
    assert host.head == "aaa" and not host.ran("up") and "không triển khai" in said[-1]


def test_a_release_signed_by_its_tag_or_its_commit_is_deployed():
    for proof in ("v0.10.0", "bbb"):  # a signed tag, or a tag on a commit GitHub signed when merging the PR
        host = FakeHost(head="aaa", signed={proof})
        assert rc.cycle("tag:v*", PROFILES, 30, run=host, sleep=lambda _: None, log=lambda _: None,
                        require_signed=True) == "deployed"
        assert host.head == "bbb"


def test_local_edits_are_never_overwritten():
    host = FakeHost(dirty=" M README.md")
    assert rc.cycle("tag:v*", PROFILES, 30, run=host, log=lambda _: None) == "dirty"
    assert not host.ran("checkout") and not host.ran("up")


def test_dry_run_changes_nothing():
    host = FakeHost()
    assert rc.cycle("tag:v*", PROFILES, 30, dry_run=True, run=host, log=lambda _: None) == "would_deploy"
    assert not host.ran("checkout") and not host.ran("up")
