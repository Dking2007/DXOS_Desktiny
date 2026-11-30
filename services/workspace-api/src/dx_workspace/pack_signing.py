# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Chữ ký nhà phát hành trên gói .zip (gói giao diện và plugin đóng gói).

Nhà phát hành ký bằng `desktiny-plugin sign` (SDK, packages/desktiny-plugin): lệnh này thêm vào gốc .zip tệp
`desktiny.sig` = {"key_id", "signature"}, chữ ký Ed25519 trên **danh sách tệp**, mỗi dòng `<sha256>  <đường dẫn>`, xếp
theo đường dẫn, không gồm chính `desktiny.sig`. Ký danh sách chứ không ký byte của .zip, nên nén lại hay đổi thứ tự
tệp không làm hỏng chữ ký, còn thêm, bớt hay sửa một tệp bất kỳ thì hỏng.

Tổ chức khai nhà phát hành tin cậy và danh sách thu hồi bằng biến môi trường:

    PACK_TRUSTED_KEYS='{"desktiny-pack": {"name": "Desktiny Expansion Pack", "public_key": "<base64 32 byte>"}}'
    PACK_REVOKED='desktiny-pack-2025,9f2c…'      # mã khóa đã thu hồi, hoặc SHA-256 của danh sách tệp một gói
    PACK_REQUIRE_SIGNATURE=true                  # chỉ nhận gói ký bởi nhà phát hành tin cậy

Chữ ký sai, khóa hay gói đã thu hồi thì luôn bị từ chối. Gói không ký, hay ký bằng khóa lạ, chỉ được nhận khi
PACK_REQUIRE_SIGNATURE=false (mặc định, để các gói cũ vẫn cài được), và màn hình xem trước nói rõ là chưa xác minh.
"""

from __future__ import annotations

import base64
import hashlib
import json

from dx_platform.errors import AppError

SIG_FILE = "desktiny.sig"


def listing(files: dict[str, bytes]) -> bytes:
    """What is signed: one line per file, `<sha256>  <path>`, sorted by path, without the signature file."""
    lines = [f"{hashlib.sha256(data).hexdigest()}  {path}\n" for path, data in sorted(files.items()) if path != SIG_FILE]
    return "".join(lines).encode()


def _trusted(settings) -> dict[str, dict]:
    if not settings.pack_trusted_keys:
        return {}
    try:
        raw = json.loads(settings.pack_trusted_keys)
    except json.JSONDecodeError as exc:
        raise AppError(500, "pack_keys_invalid", "PACK_TRUSTED_KEYS không phải JSON hợp lệ.") from exc
    return {key_id: (value if isinstance(value, dict) else {"public_key": value, "name": key_id}) for key_id, value in raw.items()}


def check(files: dict[str, bytes], settings) -> dict:
    """The publisher's signature on a pack or plugin, checked against the trusted keys and revocations.

    Returns {"state": "verified" | "unsigned" | "untrusted", "publisher", "key_id", "digest"}; raises AppError(422)
    when the signature is wrong, the key or the pack is revoked, or a signature is required and missing."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    digest = hashlib.sha256(listing(files)).hexdigest()
    revoked = {item.strip() for item in (settings.pack_revoked or "").split(",") if item.strip()}
    if digest in revoked:
        raise AppError(422, "pack_revoked", "Gói này đã bị thu hồi (PACK_REVOKED), không cài được.")
    result = {"state": "unsigned", "publisher": None, "key_id": None, "digest": digest}
    if SIG_FILE in files:
        try:
            sig = json.loads(files[SIG_FILE])
            key_id, signature = str(sig["key_id"]), base64.b64decode(sig["signature"], validate=True)
        except (ValueError, KeyError, TypeError) as exc:
            raise AppError(422, "pack_signature_invalid", f"{SIG_FILE} không đúng định dạng.") from exc
        result["key_id"] = key_id
        if key_id in revoked:
            raise AppError(422, "pack_key_revoked", f"Khóa ký “{key_id}” đã bị thu hồi; gói ký bằng khóa này không cài được.")
        key = _trusted(settings).get(key_id)
        if key is None:
            result["state"] = "untrusted"
        else:
            try:
                Ed25519PublicKey.from_public_bytes(base64.b64decode(key["public_key"])).verify(signature, listing(files))
            except (InvalidSignature, ValueError) as exc:
                raise AppError(
                    422, "pack_signature_invalid", "Chữ ký không khớp nội dung: gói đã bị sửa sau khi ký, hoặc ký sai khóa."
                ) from exc
            result.update(state="verified", publisher=key.get("name") or key_id)
    if result["state"] != "verified" and settings.pack_require_signature:
        reason = "chưa được ký" if result["state"] == "unsigned" else f"ký bằng khóa “{result['key_id']}” chưa được tin cậy"
        raise AppError(422, "pack_signature_required", f"Tổ chức chỉ nhận gói đã ký bởi nhà phát hành tin cậy; gói này {reason}.")
    return result
