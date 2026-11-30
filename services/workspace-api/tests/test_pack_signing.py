# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Chữ ký nhà phát hành trên gói .zip: xác minh, khóa lạ, sửa sau khi ký, thu hồi, bắt buộc ký."""

import base64
import json
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from dx_platform.errors import AppError
from dx_workspace import pack_signing
from test_packs import API, as_, school, zipped
from test_workspace import world as world  # noqa: F401


def publisher():
    key = Ed25519PrivateKey.generate()
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return key, base64.b64encode(raw).decode()


def signed(files: dict[str, bytes], key, key_id="nha-phat-hanh") -> dict[str, bytes]:
    signature = base64.b64encode(key.sign(pack_signing.listing(files))).decode()
    return {**files, pack_signing.SIG_FILE: json.dumps({"key_id": key_id, "signature": signature}).encode()}


def settings(public=None, revoked="", required=False):
    keys = json.dumps({"nha-phat-hanh": {"name": "Nhà phát hành mẫu", "public_key": public}}) if public else ""
    return SimpleNamespace(pack_trusted_keys=keys, pack_revoked=revoked, pack_require_signature=required)


def test_a_signature_is_checked_against_the_trusted_publishers():
    key, public = publisher()
    files = {"desktiny-pack.json": b'{"id": "x"}', "forms/a.json": b"{}"}
    good = signed(files, key)
    result = pack_signing.check(good, settings(public))
    assert result["state"] == "verified" and result["publisher"] == "Nhà phát hành mẫu"
    assert pack_signing.check(files, settings(public))["state"] == "unsigned"
    assert pack_signing.check(good, settings())["state"] == "untrusted"  # nobody trusts this key here

    def refused(files, config, code):
        with pytest.raises(AppError) as error:
            pack_signing.check(files, config)
        assert error.value.code == code

    refused({**good, "forms/a.json": b'{"sua": 1}'}, settings(public), "pack_signature_invalid")  # changed after signing
    refused({**good, "forms/them.json": b"{}"}, settings(public), "pack_signature_invalid")  # a file slipped in
    other, _ = publisher()
    refused(signed(files, other), settings(public), "pack_signature_invalid")  # someone else's key, same key id
    refused(good, settings(public, revoked="nha-phat-hanh"), "pack_key_revoked")
    refused(good, settings(public, revoked=result["digest"]), "pack_revoked")
    refused(files, settings(public, required=True), "pack_signature_required")
    refused(good, settings(required=True), "pack_signature_required")


def test_installing_a_pack_reports_and_records_its_publisher(world):  # noqa: F811
    key, public = publisher()
    director = as_(world, "director")
    config = director.app.state.settings
    config.pack_trusted_keys = json.dumps({"nha-phat-hanh": {"name": "Nhà phát hành mẫu", "public_key": public}})
    preview = director.post(API + "/packs/preview", files={"file": ("p.zip", zipped(signed(school(), key)), "application/zip")})
    assert preview.json()["signature"]["state"] == "verified", preview.text
    tampered = signed(school(), key)
    tampered["desktiny-pack.json"] = tampered["desktiny-pack.json"].replace(b"Tr\xc6\xb0\xe1\xbb\x9dng", b"Truong", 1)
    refused = director.post(API + "/packs", files={"file": ("p.zip", zipped(tampered), "application/zip")})
    assert refused.status_code == 422 and refused.json()["code"] == "pack_signature_invalid"
    config.pack_require_signature = True
    unsigned = director.post(API + "/packs", files={"file": ("p.zip", zipped(school()), "application/zip")})
    assert unsigned.status_code == 422 and unsigned.json()["code"] == "pack_signature_required"
    installed = director.post(API + "/packs", files={"file": ("p.zip", zipped(signed(school(), key)), "application/zip")})
    assert installed.status_code == 201 and installed.json()["signature"]["publisher"] == "Nhà phát hành mẫu"
    config.pack_require_signature, config.pack_trusted_keys = False, ""
