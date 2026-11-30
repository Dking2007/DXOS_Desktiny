# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("doctor", Path(__file__).resolve().parents[1] / "scripts" / "doctor.py")
doctor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(doctor)


def _env(tmp_path, **override):
    values = {key: "x" * 40 for key in doctor.REQUIRED} | {"PUBLIC_BASE_URL": "http://localhost:8080"} | override
    path = tmp_path / ".env"
    path.write_text("".join(f"{k}={v}\n" for k, v in values.items()), encoding="utf-8")
    path.chmod(0o600)
    return path


def test_a_generated_env_passes(tmp_path):
    report = doctor.Report()
    doctor.check_config(report, _env(tmp_path))
    assert [level for level, what, _ in report.rows if "khóa bí mật" in what] == ["ok"]


def test_sample_short_or_missing_secrets_and_https_without_secure_cookie_fail(tmp_path, capsys):
    report = doctor.Report()
    env = _env(tmp_path, SESSION_SECRET="REPLACE_WITH_AT_LEAST_32_RANDOM_CHARACTERS", S3_SECRET_KEY="ngan",
               CORE_DB_PASSWORD="", PUBLIC_BASE_URL="https://dx.example.vn")
    doctor.check_config(report, env)
    failures = [what for level, what, _ in report.rows if level == "fail"]
    assert any("CORE_DB_PASSWORD" in f for f in failures)
    assert any("SESSION_SECRET" in f and "S3_SECRET_KEY" in f for f in failures)
    assert any("COOKIE_SECURE" in f for f in failures)
    assert "ngan" not in capsys.readouterr().out  # tên khóa thì in, giá trị thì không


def test_a_missing_env_says_how_to_create_it(tmp_path):
    report = doctor.Report()
    assert doctor.check_config(report, tmp_path / ".env") == {}
    assert report.failed and "bootstrap" in report.rows[0][2]


def test_signing_and_lake_settings_are_checked(tmp_path):
    import base64
    import json

    good = base64.b64encode(b"k" * 32).decode()
    report = doctor.Report()
    doctor.check_config(report, _env(tmp_path, PACK_TRUSTED_KEYS=json.dumps({"vn.a": {"name": "A", "public_key": good}}),
                                     LAKE_LOCK_MODE="GOVERNANCE"))
    assert ("ok", "PACK_TRUSTED_KEYS hợp lệ (khóa Ed25519 32 byte)") in [(lvl, what) for lvl, what, _ in report.rows]
    report = doctor.Report()
    doctor.check_config(report, _env(tmp_path, PACK_TRUSTED_KEYS='{"vn.a": "ngan"}', PACK_REQUIRE_SIGNATURE="true",
                                     LAKE_LOCK_MODE="KHOA"))
    failures = " | ".join(what for lvl, what, _ in report.rows if lvl == "fail")
    assert "PACK_TRUSTED_KEYS sai" in failures and "vn.a" not in failures and "LAKE_LOCK_MODE=KHOA" in failures
