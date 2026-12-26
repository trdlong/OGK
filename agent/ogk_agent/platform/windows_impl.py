"""Chế độ service: agent chạy là Windows Service dưới LocalSystem (cài bằng install_agent_service.bat).

- Dữ liệu ở C:\\ProgramData\\OGK (ACL chỉ SYSTEM/Administrators ghi — đặt bởi script cài, F5.7).
- DNS proxy ở 127.0.0.1:53; card mạng được script cài đặt DNS về 127.0.0.1.
- Service chạy ở session 0, không vẽ được giao diện → mở Tray UI trong phiên người dùng đang đăng nhập
  bằng WTSQueryUserToken + CreateProcessAsUser (F5.9).
- Khóa máy: lớp phủ của Tray + dự phòng WTSDisconnectSession nếu lớp phủ bị đóng khi đang khóa (F1.2).
  Ngắt phiên KHÔNG đăng xuất, không mất dữ liệu; trẻ đăng nhập lại sẽ thấy màn hình khóa.
Không có kỹ thuật ẩn tiến trình/dịch vụ nào (C2): service hiện bình thường trong services.msc.

Chỉ kiểm chứng được khi có quyền Admin (đã chạy trên máy ảo).
"""
from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path

from .base import Platform, close_tcp_connections

log = logging.getLogger("ogk.platform.service")

NO_SESSION = 0xFFFFFFFF           # WTSGetActiveConsoleSessionId: không có phiên nào ở màn hình
ERROR_NO_TOKEN = 1008             # WTSQueryUserToken: phiên đang ở màn hình đăng nhập
ERROR_CTX_WINSTATION_NOT_FOUND = 7022
PROGRAM_DATA = Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "OGK"


def tray_python(agent_dir: Path, exe: Path) -> Path:
    """Chọn pythonw.exe để mở Tray. Trong dịch vụ, `sys.executable` là `.venv\\pythonservice.exe` chứ không phải Python:
    lấy tệp cạnh nó thì mở nhầm chương trình, Tray bị tắt sẽ không bao giờ hiện lại và agent tự dừng (F5.9)."""
    for p in (agent_dir.parent / ".venv" / "Scripts" / "pythonw.exe", exe.parent / "Scripts" / "pythonw.exe",
              exe.with_name("pythonw.exe")):
        if p.exists():
            return p
    raise FileNotFoundError(f"không tìm thấy pythonw.exe cạnh {exe}")


class WindowsServicePlatform(Platform):
    name = "service"
    dns_port = 53
    block_port = 80
    machine_secret_scope = True

    @property
    def data_dir(self) -> Path:
        return PROGRAM_DATA

    def console_session_id(self) -> int:
        import win32ts
        return win32ts.WTSGetActiveConsoleSessionId()

    def active_session_id(self) -> int | None:
        session = self.console_session_id()
        return None if session == NO_SESSION else session

    def user_signed_in(self) -> bool:
        session = self.active_session_id()
        if session is None:
            return False
        import pywintypes
        import win32ts
        try:
            win32ts.WTSQueryUserToken(session).Close()  # chỉ xem có người đăng nhập không, không đọc tên hay dữ liệu gì
            return True
        except pywintypes.error as exc:
            # Lỗi khác thì coi như có người: thà tự dừng theo F5.9 còn hơn chạy mà không ai thấy biểu tượng
            return exc.winerror not in (ERROR_NO_TOKEN, ERROR_CTX_WINSTATION_NOT_FOUND)

    def launch_tray(self) -> bool:
        """Mở Tray UI dưới quyền NGƯỜI DÙNG (không phải SYSTEM) trong phiên đang hoạt động."""
        try:
            import win32con
            import win32process
            import win32profile
            import win32ts

            session = win32ts.WTSGetActiveConsoleSessionId()
            if session == 0xFFFFFFFF:
                return False  # chưa ai đăng nhập
            token = win32ts.WTSQueryUserToken(session)
            env = win32profile.CreateEnvironmentBlock(token, False)
            agent_dir = Path(__file__).resolve().parents[2]
            cmd = f'"{tray_python(agent_dir, Path(sys.executable))}" -m ogk_agent.tray --data-dir "{PROGRAM_DATA}"'
            si = win32process.STARTUPINFO()
            si.lpDesktop = "winsta0\\default"
            win32process.CreateProcessAsUser(token, None, cmd, None, None, False,
                                             win32con.CREATE_UNICODE_ENVIRONMENT | win32con.DETACHED_PROCESS,
                                             env, str(agent_dir), si)
            log.info("Đã mở Tray UI trong phiên %s", session)
            return True
        except Exception as exc:
            log.warning("Không mở được Tray UI trong phiên người dùng: %s", exc)
            return False

    def cut_connections(self, ips: set[str]) -> int:
        return close_tcp_connections(ips)

    def block_quic(self) -> None:
        """Thêm luật tường lửa chặn UDP 443 nếu chưa có (máy cài bản cũ). Gỡ OGK thì dns_config.ps1 -Restore xóa luật
        này cùng các luật "OGK - …" khác."""
        name = 'name=OGK - chan QUIC (UDP 443)'
        base = ["netsh", "advfirewall", "firewall"]
        try:
            if subprocess.run([*base, "show", "rule", name], capture_output=True, timeout=20).returncode != 0:
                subprocess.run([*base, "add", "rule", name, "dir=out", "action=block", "protocol=UDP", "remoteport=443"],
                               capture_output=True, timeout=20, check=True)
                log.info("Đã thêm luật tường lửa chặn QUIC")
        except (OSError, subprocess.SubprocessError) as exc:
            log.warning("Không thêm được luật chặn QUIC: %s", exc)

    def disconnect_session(self) -> None:
        try:
            import win32ts
            session = win32ts.WTSGetActiveConsoleSessionId()
            if session != 0xFFFFFFFF:
                win32ts.WTSDisconnectSession(win32ts.WTS_CURRENT_SERVER_HANDLE, session, False)
                log.info("Đã ngắt phiên %s vì lớp phủ khóa bị đóng", session)
        except Exception as exc:
            log.warning("WTSDisconnectSession lỗi: %s", exc)

    def current_user_is_admin(self) -> bool | None:
        """Kiểm tra người dùng đang đăng nhập (không phải SYSTEM) có thuộc Administrators không."""
        try:
            import win32security
            import win32ts

            session = win32ts.WTSGetActiveConsoleSessionId()
            token = win32ts.WTSQueryUserToken(session)
            admins = win32security.CreateWellKnownSid(win32security.WinBuiltinAdministratorsSid)
            linked = None
            try:
                linked = win32security.GetTokenInformation(token, win32security.TokenLinkedToken)
            except Exception:
                pass
            check_token = linked or token
            groups = win32security.GetTokenInformation(check_token, win32security.TokenGroups)
            return any(sid == admins for sid, _attr in groups)
        except Exception:
            return None
