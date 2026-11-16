"""Ký chính sách bằng Ed25519 trên JSON chuẩn hóa (F4.3).

Vì sao chữ ký số mà không phải HMAC?
- HMAC dùng CÙNG một khóa bí mật để tạo và kiểm tra. Nếu agent giữ khóa HMAC thì một đứa trẻ
  rành máy tính lấy được khóa trên máy mình là tự tạo được "chính sách hợp lệ".
- Ed25519: server giữ khóa riêng (ký), agent chỉ giữ khóa công khai (kiểm tra). Lộ khóa công
  khai không giúp giả mạo được chữ ký.

JSON chuẩn hóa: khóa sắp xếp theo thứ tự, không khoảng trắng, UTF-8 → cùng nội dung luôn ra cùng
chuỗi byte, nên chữ ký kiểm tra được ở phía agent.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def canonical_json(obj) -> bytes:
    """Chuẩn hóa JSON: sort_keys, không khoảng trắng, giữ nguyên tiếng Việt (UTF-8)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class PolicySigner:
    """Giữ khóa riêng Ed25519 của server; khóa được sinh một lần và lưu trong instance/."""

    def __init__(self, key_path: Path):
        key_path.parent.mkdir(parents=True, exist_ok=True)
        if key_path.exists():
            self._key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
        else:
            self._key = Ed25519PrivateKey.generate()
            key_path.write_bytes(self._key.private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption()))

    def sign(self, body: dict) -> str:
        """Ký nội dung chính sách, trả chữ ký base64."""
        return base64.b64encode(self._key.sign(canonical_json(body))).decode("ascii")

    def public_key_b64(self) -> str:
        """Khóa công khai dạng raw 32 byte, base64 — gửi cho agent lúc ghép đôi."""
        raw = self._key.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        return base64.b64encode(raw).decode("ascii")


def verify_signature(public_key_b64: str, body: dict, signature_b64: str) -> bool:
    """Kiểm tra chữ ký (dùng trong test phía server; agent có bản tương đương)."""
    try:
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_b64))
        pub.verify(base64.b64decode(signature_b64), canonical_json(body))
        return True
    except (InvalidSignature, ValueError):
        return False
