"""Bảo vệ token thiết bị bằng Windows DPAPI (F5.5).

DPAPI (CryptProtectData) mã hóa dữ liệu bằng khóa gắn với tài khoản Windows (hoặc với máy nếu dùng
cờ LOCAL_MACHINE ở chế độ service chạy dưới SYSTEM). Không cần tự quản lý khóa → không hardcode.
Kẻ chép tệp token sang máy khác sẽ không giải mã được.

Nếu không có pywin32 (ví dụ chạy test trên hệ không phải Windows) thì từ chối lưu bí mật thay vì
âm thầm lưu bản rõ.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

CRYPTPROTECT_LOCAL_MACHINE = 0x4
_ENTROPY = b"OGK-Agent-token-v1"


def protect(data: bytes, machine_scope: bool = False) -> bytes:
    import win32crypt  # pywin32
    flags = CRYPTPROTECT_LOCAL_MACHINE if machine_scope else 0
    return win32crypt.CryptProtectData(data, "OGK token", _ENTROPY, None, None, flags)


def unprotect(blob: bytes) -> bytes:
    import win32crypt
    _desc, data = win32crypt.CryptUnprotectData(blob, _ENTROPY, None, None, 0)
    return data


class SecretStore:
    """Lưu dict bí mật (token) vào một tệp đã mã hóa DPAPI."""

    def __init__(self, path: Path, machine_scope: bool = False):
        self.path = path
        self.machine_scope = machine_scope

    def load(self) -> dict:
        if not self.path.exists():
            return {}
        blob = base64.b64decode(self.path.read_bytes())
        return json.loads(unprotect(blob).decode("utf-8"))

    def save(self, secrets: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        blob = protect(json.dumps(secrets).encode("utf-8"), self.machine_scope)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_bytes(base64.b64encode(blob))
        tmp.replace(self.path)

    def clear(self) -> None:
        if self.path.exists():
            self.path.unlink()
