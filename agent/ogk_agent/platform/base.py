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
WTS_SESSIONSTATE_UNLOCK = 1


class WTSINFOEX_LEVEL1_W(ctypes.Structure):
    """Bố cục đúng của WTSINFOEX_LEVEL1_W (wtsapi32.h). Khai báo đủ trường chỉ để ctypes tính đúng vị trí và
    căn lề; OGK CHỈ đọc SessionFlags (khóa/chưa khóa), không đọc tên người dùng hay thông tin nào khác."""
    _fields_ = [("SessionId", wintypes.ULONG), ("SessionState", ctypes.c_int), ("SessionFlags", wintypes.LONG),
                ("WinStationName", wintypes.WCHAR * 33), ("UserName", wintypes.WCHAR * 21),
                ("DomainName", wintypes.WCHAR * 18), ("LogonTime", wintypes.LARGE_INTEGER),
                ("ConnectTime", wintypes.LARGE_INTEGER), ("DisconnectTime", wintypes.LARGE_INTEGER),
                ("LastInputTime", wintypes.LARGE_INTEGER), ("CurrentTime", wintypes.LARGE_INTEGER),
                ("IncomingBytes", wintypes.DWORD), ("OutgoingBytes", wintypes.DWORD),
                ("IncomingFrames", wintypes.DWORD), ("OutgoingFrames", wintypes.DWORD),
                ("IncomingCompressedBytes", wintypes.DWORD), ("OutgoingCompressedBytes", wintypes.DWORD)]


class WTSINFOEXW(ctypes.Structure):
    # Vì sao không đọc thẳng mảng int: phần Data căn lề 8 byte (có LARGE_INTEGER) nên sau Level có 4 byte đệm.
    # Bản cũ đọc nhầm SessionState (0 = đang hoạt động) thành SessionFlags (0 = đã khóa) → luôn báo "đã khóa"
    # và OGK không đếm giờ khi trẻ đang dùng máy.
    _fields_ = [("Level", wintypes.DWORD), ("Data", WTSINFOEX_LEVEL1_W)]


def parse_session_info(buf: bytes, session_id: int) -> bool | None:
    """Đọc cờ khóa từ bộ đệm WTSINFOEXW thô. True = đã khóa, False = chưa khóa, None = không xác định."""
    if len(buf) < ctypes.sizeof(WTSINFOEXW):
        return None
    info = WTSINFOEXW.from_buffer_copy(buf[:ctypes.sizeof(WTSINFOEXW)])
    if info.Level != 1 or info.Data.SessionId != session_id:
        return None
    if info.Data.SessionFlags == WTS_SESSIONSTATE_LOCK:
        return True
    if info.Data.SessionFlags == WTS_SESSIONSTATE_UNLOCK:
        return False
    return None  # WTS_SESSIONSTATE_UNKNOWN (-1)


def query_session_locked(session_id: int) -> bool | None:
    """Phiên Windows có đang bị khóa (màn hình Win+L) không — qua WTSQuerySessionInformation(WTSSessionInfoEx).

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
            return parse_session_info(ctypes.string_at(buf, size.value), session_id)
        finally:
            wtsapi.WTSFreeMemory(buf)
    except (OSError, AttributeError):
        return None


class _TcpRow(ctypes.Structure):
    """MIB_TCPROW: một kết nối TCP IPv4 trong bảng của Windows."""
    _fields_ = [(n, wintypes.DWORD) for n in ("state", "local_addr", "local_port", "remote_addr", "remote_port")]


def close_tcp_connections(ips: set[str]) -> int:
    """Đóng các kết nối TCP IPv4 đang mở tới những địa chỉ này; trả về số kết nối đã đóng. Cần quyền Admin/SYSTEM.

    Dùng SetTcpEntry với trạng thái DELETE_TCB của Windows: trình duyệt thấy kết nối bị ngắt và tự nối lại.
    Windows không có hàm tương ứng cho IPv6.
    """
    import socket

    import psutil
    closed = 0
    for c in psutil.net_connections(kind="tcp4"):
        if not c.raddr or c.raddr.ip not in ips or c.raddr.ip.startswith("127."):
            continue
        row = _TcpRow(12, int.from_bytes(socket.inet_aton(c.laddr.ip), "little"), socket.htons(c.laddr.port),
                      int.from_bytes(socket.inet_aton(c.raddr.ip), "little"), socket.htons(c.raddr.port))
        if ctypes.windll.iphlpapi.SetTcpEntry(ctypes.byref(row)) == 0:
            closed += 1
    return closed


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

    def active_session_id(self) -> int | None:
        """Phiên Windows đang ở trước màn hình. None = không phân biệt phiên (chế độ dev chỉ có một phiên)."""
        return None

    def user_signed_in(self) -> bool:
        """Có ai đang đăng nhập ở phiên trước màn hình không (màn hình đăng nhập thì chưa có ai để hiện biểu tượng)."""
        return True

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

    def cut_connections(self, ips: set[str]) -> int:
        """Đóng kết nối đang mở tới các địa chỉ của trang vừa bị chặn. Chế độ dev không có quyền nên không làm gì."""
        return 0

    def block_quic(self) -> None:
        """Bảo đảm trình duyệt dùng TCP (xem dns/connection_guard.py). Chỉ có tác dụng ở chế độ service."""

    def flush_dns_cache(self) -> bool:
        """Xóa địa chỉ Windows đã nhớ (như `ipconfig /flushdns`) khi luật đổi (F2.3).

        Không xóa thì trang vừa bị chặn vẫn mở được cho tới khi địa chỉ cũ hết hạn, vì máy không hỏi lại OGK.
        """
        try:
            return bool(ctypes.windll.dnsapi.DnsFlushResolverCache())
        except (OSError, AttributeError):
            return False
