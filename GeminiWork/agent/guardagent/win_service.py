"""Windows platform utilities (64-bit GetTickCount64 idle, active session detection) & pywin32 Service host."""
from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

SERVICE_NAME = "OpenGuardKidsService"
SERVICE_DISPLAY = "OpenGuard Kids Companion Service"


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def idle_seconds_win64() -> float:
    """Overflow-safe idle duration using GetTickCount64() (never breaks after 24.85 days uptime!)."""
    if sys.platform != "win32":
        return 0.0
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        kernel32.GetTickCount64.restype = ctypes.c_ulonglong
        lii = _LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(_LASTINPUTINFO)
        if not user32.GetLastInputInfo(ctypes.byref(lii)):
            return 0.0
        now64 = kernel32.GetTickCount64()
        # Handle 32-bit wrap cleanly with modular unsigned subtraction
        diff_ms = (now64 - lii.dwTime) & 0xFFFFFFFF
        return max(0.0, diff_ms / 1000.0)
    except Exception:
        return 0.0


def has_active_console_user() -> bool:
    """Detect whether a user is actually logged into the Windows desktop (prevents logon-screen crash loop!)."""
    if sys.platform != "win32":
        return True
    try:
        import win32ts

        sid = win32ts.WTSGetActiveConsoleSessionId()
        if sid in (0, 0xFFFFFFFF):
            return False
        user = win32ts.WTSQuerySessionInformation(win32ts.WTS_CURRENT_SERVER_HANDLE, sid, win32ts.WTSUserName)
        return bool(user and str(user).strip())
    except Exception:
        return True


def create_windows_service_class():
    import win32event
    import win32service
    import win32serviceutil

    from .daemon import GuardDaemon
    from .settings import AgentSettings

    class OpenGuardWinService(win32serviceutil.ServiceFramework):
        _svc_name_ = SERVICE_NAME
        _svc_display_name_ = SERVICE_DISPLAY
        _svc_description_ = "OpenGuard Kids — Công cụ đồng hành minh bạch quản lý sử dụng máy tính trẻ em."

        def __init__(self, args):
            super().__init__(args)
            self._stop_ev = win32event.CreateEvent(None, 0, 0, None)
            self._daemon: GuardDaemon | None = None

        def SvcStop(self):
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
            if self._daemon:
                self._daemon.stop()
            win32event.SetEvent(self._stop_ev)

        def SvcDoRun(self):
            state_dir = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "OpenGuardKids"
            cfg = AgentSettings.load(state_dir)
            cfg.mode = "service"
            cfg.dns_port = 53
            cfg.blockpage_port = 80
            self._daemon = GuardDaemon(cfg)
            self._daemon.start()
            win32event.WaitForSingleObject(self._stop_ev, win32event.INFINITE)

    return OpenGuardWinService
