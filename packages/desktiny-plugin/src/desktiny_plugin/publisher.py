# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Chữ ký nhà phát hành cho gói .zip (gói giao diện, plugin đóng gói): Desktiny kiểm khi xem trước và khi cài.

Ký **danh sách tệp** (mỗi dòng `<sha256>  <đường dẫn>`, xếp theo đường dẫn, bỏ `desktiny.sig`) bằng Ed25519, rồi
ghi `desktiny.sig` = {"key_id", "signature"} vào gốc .zip. Nén lại không làm hỏng chữ ký; sửa, thêm, bớt tệp thì hỏng.
Cần thư viện `cryptography` (`pip install "desktiny-plugin[ky]"`).
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import zipfile
from pathlib import Path

SIG_FILE = "desktiny.sig"


def _crypto():
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise SystemExit('Cần thư viện cryptography: pip install "desktiny-plugin[ky]"') from exc
    return serialization, Ed25519PrivateKey


def listing(files: dict[str, bytes]) -> bytes:
    lines = [f"{hashlib.sha256(data).hexdigest()}  {path}\n" for path, data in sorted(files.items()) if path != SIG_FILE]
    return "".join(lines).encode()


def zip_files(data: bytes) -> dict[str, bytes]:
    """Files of a .zip by path, the one top folder dropped as Desktiny does when the manifest is not at the root."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = {info.filename: archive.read(info) for info in archive.infolist() if not info.is_dir()}
    if not ({"desktiny-pack.json", "desktiny-plugin.json"} & set(files)):
        tops = {name.split("/", 1)[0] for name in files}
        if len(tops) == 1 and all("/" in name for name in files):
            files = {name.split("/", 1)[1]: content for name, content in files.items()}
    return files


def keygen(private_path: Path) -> str:
    """A new Ed25519 key: the private key written (PEM, owner-only), the public key returned in base64."""
    serialization, Ed25519PrivateKey = _crypto()
    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    with os.fdopen(os.open(private_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as handle:
        handle.write(pem)
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode()


def sign_zip(path: Path, private_path: Path, key_id: str) -> str:
    """Add (or replace) `desktiny.sig` at the root of the .zip; returns the SHA-256 of the signed listing."""
    serialization, _ = _crypto()
    key = serialization.load_pem_private_key(private_path.read_bytes(), password=None)
    data = path.read_bytes()
    files = zip_files(data)
    body = listing(files)
    signature = json.dumps({"key_id": key_id, "signature": base64.b64encode(key.sign(body)).decode()})
    with zipfile.ZipFile(io.BytesIO(data)) as source:
        entries = [(info, source.read(info)) for info in source.infolist() if info.filename.rsplit("/", 1)[-1] != SIG_FILE]
    prefix = "" if {"desktiny-pack.json", "desktiny-plugin.json"} & {info.filename for info, _ in entries} else (
        entries[0][0].filename.split("/", 1)[0] + "/" if entries else ""
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as target:
        for info, content in entries:
            target.writestr(info, content)
        target.writestr(prefix + SIG_FILE, signature)
    path.write_bytes(buffer.getvalue())
    return hashlib.sha256(body).hexdigest()
