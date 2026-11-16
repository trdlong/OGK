"""Mã hóa trường nhạy cảm bằng AES-256-GCM và băm bí mật (F5.5).

- AES-GCM vừa mã hóa vừa xác thực: nếu ai sửa bản mã trong DB, giải mã sẽ báo lỗi thay vì
  trả về dữ liệu sai.
- Mỗi lần mã hóa dùng nonce 12 byte ngẫu nhiên mới (không bao giờ lặp nonce với cùng khóa).
- Khóa lấy từ biến môi trường OGK_DATA_KEY (xem config.py), không hardcode.
- Bí mật chỉ cần so khớp (refresh token, mã ghép đôi, mã phiên) thì chỉ lưu SHA-256, không
  cần giải mã lại → lộ DB cũng không dùng được.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

_DATA_KEY: bytes | None = None
_PREFIX = "v1:"


def set_data_key(key: bytes) -> None:
    """Đặt khóa dữ liệu dùng chung cho tiến trình (gọi lúc khởi động)."""
    global _DATA_KEY
    if len(key) != 32:
        raise ValueError("Khóa AES-256 phải dài 32 byte")
    _DATA_KEY = key


def encrypt_str(plain: str, key: bytes | None = None) -> str:
    """Mã hóa chuỗi → 'v1:<base64(nonce|ciphertext|tag)>'."""
    k = key or _DATA_KEY
    if k is None:
        raise RuntimeError("Chưa đặt khóa dữ liệu")
    nonce = os.urandom(12)
    ct = AESGCM(k).encrypt(nonce, plain.encode("utf-8"), None)
    return _PREFIX + base64.b64encode(nonce + ct).decode("ascii")


def decrypt_str(token: str, key: bytes | None = None) -> str:
    """Giải mã chuỗi do encrypt_str tạo. Ném InvalidTag nếu dữ liệu bị sửa."""
    k = key or _DATA_KEY
    if k is None:
        raise RuntimeError("Chưa đặt khóa dữ liệu")
    if not token.startswith(_PREFIX):
        raise ValueError("Định dạng bản mã không hợp lệ")
    raw = base64.b64decode(token[len(_PREFIX):])
    return AESGCM(k).decrypt(raw[:12], raw[12:], None).decode("utf-8")


class EncryptedText(TypeDecorator):
    """Kiểu cột SQLAlchemy tự mã hóa khi ghi và giải mã khi đọc."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return encrypt_str(str(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return decrypt_str(value)


def sha256_hex(value: str) -> str:
    """Băm SHA-256 dạng hex — dùng cho token/mã ngẫu nhiên có entropy cao."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def new_token(nbytes: int = 32) -> str:
    """Sinh token ngẫu nhiên an toàn mật mã (URL-safe)."""
    return secrets.token_urlsafe(nbytes)


def constant_time_equals(a: str, b: str) -> bool:
    """So sánh thời gian hằng để tránh tấn công đo thời gian."""
    return hmac.compare_digest(a.encode(), b.encode())
