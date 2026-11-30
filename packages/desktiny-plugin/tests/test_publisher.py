# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
import base64
import io
import json
import zipfile

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey  # noqa: E402
from desktiny_plugin import publisher  # noqa: E402
from desktiny_plugin.cli import main  # noqa: E402


def test_sign_adds_a_signature_over_the_file_listing_and_resigning_replaces_it(tmp_path, capsys):
    package = tmp_path / "goi.zip"
    with zipfile.ZipFile(package, "w") as archive:  # zipped with its folder, as people often do
        archive.writestr("goi/desktiny-pack.json", '{"id": "vn.mau"}')
        archive.writestr("goi/forms/a.json", "{}")
    assert main(["keygen", str(tmp_path / "k.pem")]) == 0
    public = capsys.readouterr().out.strip().rsplit(" ", 1)[-1]
    assert main(["sign", str(package), "--key", str(tmp_path / "k.pem"), "--key-id", "vn.mau"]) == 0
    assert main(["sign", str(package), "--key", str(tmp_path / "k.pem"), "--key-id", "vn.mau"]) == 0
    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
    assert names.count("goi/desktiny.sig") == 1
    files = publisher.zip_files(package.read_bytes())
    sig = json.loads(files["desktiny.sig"])
    assert sig["key_id"] == "vn.mau"
    Ed25519PublicKey.from_public_bytes(base64.b64decode(public)).verify(
        base64.b64decode(sig["signature"]), publisher.listing(files)
    )
    assert publisher.listing(files).decode().splitlines()[1].endswith("  forms/a.json")


def test_the_listing_ignores_order_and_compression_but_not_content():
    a = {"b.json": b"2", "a.json": b"1"}
    assert publisher.listing(a) == publisher.listing(dict(reversed(list(a.items()))))
    assert publisher.listing(a) != publisher.listing({**a, "a.json": b"x"})
    assert publisher.listing({**a, "desktiny.sig": b"old"}) == publisher.listing(a)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name, data in a.items():
            archive.writestr(name, data)
    assert publisher.zip_files(buffer.getvalue()) == a
