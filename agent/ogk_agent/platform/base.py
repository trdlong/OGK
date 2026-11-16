"""Lớp trừu tượng nền tảng (mục 2.4 đề): mọi thứ phụ thuộc Windows/đặc quyền nằm sau giao diện này.

Hai bản hiện thực:
- DevPlatform (dev_impl.py): chạy console trong phiên người dùng, không cần Admin.
- WindowsServicePlatform (windows_impl.py): Windows Service dưới LocalSystem.
Mã lõi (đếm giờ, DNS, đồng bộ…) giống hệt nhau ở hai chế độ.
"""
from __future__ import annotations

import ctypes
import hashlib
import logging
from abc import ABC, abstractmethod
from ctypes import wintypes
from pathlib import Path

log = logging.getLogger("ogk.platform")

WTS_CURRENT_SERVER_HANDLE = 0
WTSSessionInfoEx = 25
WTS_SESSIONSTATE_LOCK = 0


def query_session_locked(session_id: int) -> bool | None:
    """Phiên Windows có đang bị khóa (màn hình Win+L) không — qua WTSQuerySessionInformation.

    Chỉ đọc cờ trạng thái phiên; không đọc gì về nội dung màn hình. Trả None nếu không xác định được.
    """
    try:
        wtsapi = ctypes.WinDLL("wtsapi32")
        buf = ctypes.c_void_p()
        size = wintypes.DWORD()
        ok = wtsapi.WTSQuerySessionInformationW(WTS_CURRENT_SERVER_HANDLE, session_id, WTSSessionInfoEx,
                                                ctypes.byref(buf), ctypes.byref(size))
        if not ok or not buf:
            return None
        try:
            ints = ctypes.cast(buf, ctypes.POINTER(ctypes.c_int32))
            level, flags = ints[0], ints[3]  # WTSINFOEXW: Level, SessionId, SessionState, SessionFlags…
            if level != 1:
                return None
            if flags == WTS_SESSIONSTATE_LOCK:
                return True
            if flags == 1:
                return False
            return None
        finally:
            wtsapi.WTSFreeMemory(buf)
    except (OSError, AttributeError):
        return None


def machine_fingerprint() -> str:
    """Định danh thiết bị = SHA-256 của MachineGuid (không gửi giá trị gốc). Server mã hóa thêm AES-GCM."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as k:
            guid, _ = winreg.QueryValueEx(k, "MachineGuid")
    except OSError:
        import uuid
        guid = str(uuid.getnode())
    return hashlib.sha256(("ogk:" + guid).encode()).hexdigest()


class Platform(ABC):
    name = "base"
    dns_port = 5353
    block_port = 8081
    machine_secret_scope = False

    @property
    @abstractmethod
    def data_dir(self) -> Path: ...

    @abstractmethod
    def console_session_id(self) -> int: ...

    def session_locked(self) -> bool:
        return bool(query_session_locked(self.console_session_id()))

    @abstractmethod
    def launch_tray(self) -> bool:
        """Thử mở Tray UI trong phiên người dùng (F5.9). Trả True nếu đã gọi được lệnh mở."""

    @abstractmethod
    def disconnect_session(self) -> None:
        """Dự phòng khi lớp phủ khóa bị đóng (chỉ có tác dụng ở chế độ service)."""

    def current_user_is_admin(self) -> bool | None:
        """F5.7: cảnh báo nếu tài khoản trẻ thuộc Administrators."""
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except (OSError, AttributeError):
            return None

    def fingerprint(self) -> str:
        return machine_fingerprint()
