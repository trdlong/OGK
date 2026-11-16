"""Chế độ dev: agent chạy console trong phiên người dùng, không cần quyền Administrator.

- Dữ liệu ở .\\.devdata, DNS proxy ở 127.0.0.1:5353, trang giải thích ở cổng 8081.
- Khóa máy = lớp phủ toàn màn hình của Tray (không có WTSDisconnectSession).
"""
from __future__ import annotations

import ctypes
import logging
import os
import subprocess
import sys
from pathlib import Path

from .base import Platform

log = logging.getLogger("ogk.platform.dev")


class DevPlatform(Platform):
    name = "dev"
    dns_port = 5353
    block_port = 8081
    machine_secret_scope = False

    def __init__(self, data_dir: Path | None = None, launch_tray_enabled: bool = True):
        self._data_dir = Path(data_dir or ".devdata").resolve()
        self.launch_tray_enabled = launch_tray_enabled

    @property
    def data_dir(self) -> Path:
        return self._data_dir

    def console_session_id(self) -> int:
        sid = ctypes.c_ulong()
        try:
            ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid))
            return sid.value
        except (OSError, AttributeError):
            return 1

    def launch_tray(self) -> bool:
        if not self.launch_tray_enabled:
            return False
        exe = Path(sys.executable)
        pyw = exe.with_name("pythonw.exe")
        cmd = [str(pyw if pyw.exists() else exe), "-m", "ogk_agent.tray", "--data-dir", str(self._data_dir)]
        try:
            subprocess.Popen(cmd, cwd=str(Path(__file__).resolve().parents[2]),
                             creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
            log.info("Đã thử mở lại Tray UI")
            return True
        except OSError as exc:
            log.warning("Không mở được Tray UI: %s", exc)
            return False

    def disconnect_session(self) -> None:
        # Chế độ dev không ngắt phiên (tránh làm phiền người phát triển); chỉ ghi log.
        log.info("[dev] Lớp phủ khóa không hiển thị — chế độ service sẽ gọi WTSDisconnectSession ở đây")
