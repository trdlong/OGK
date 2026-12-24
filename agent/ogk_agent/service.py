"""Windows Service cho OGK-Agent (chế độ service — mục 2.4, 3.1).

- Tên dịch vụ: OGKAgent, hiển thị "OGK-Agent (hỗ trợ quản lý thời gian dùng máy)". Dịch vụ hiện
  bình thường trong services.msc, có mô tả rõ ràng; KHÔNG ẩn, KHÔNG chống gỡ kiểu mã độc (C2).
- Tự khởi động lại khi lỗi bằng Service Recovery Options của SCM (đặt bởi install_agent_service.bat:
  `sc failure OGKAgent reset= 86400 actions= restart/60000/restart/60000/restart/60000`).
- Theo dõi thay đổi phiên (SERVICE_CONTROL_SESSIONCHANGE): khóa/mở khóa phiên, đăng nhập → mở Tray.
- F5.9: nếu runtime tự dừng vì không hiển thị được biểu tượng, tiến trình thoát với mã 3 mà không báo
  "đã dừng bình thường" → SCM coi là lỗi và khởi động lại sau 1 phút theo Recovery Options.

Cài/gỡ (cần Admin): xem install_agent_service.bat và agent/HUONG_DAN_CAI_DICH_VU.md.
Đã chạy thật trên máy ảo từ 21/12/2026; mục nào chưa thử xem docs/CHUA_KIEM_CHUNG.md.
"""
from __future__ import annotations

import logging
import logging.handlers
import os
import sys
import threading
from pathlib import Path

import servicemanager
import win32event
import win32service
import win32serviceutil

WTS_SESSION_LOGON = 0x5
WTS_SESSION_LOCK = 0x7
WTS_SESSION_UNLOCK = 0x8


class OGKAgentService(win32serviceutil.ServiceFramework):
    _svc_name_ = "OGKAgent"
    _svc_display_name_ = "OGK-Agent (ho tro quan ly thoi gian dung may)"
    _svc_description_ = ("OGK - cong cu dong hanh, khong phai phan mem theo doi len. Ap dung luat dung may "
                         "do phu huynh dat; tre luon thay bieu tuong OGK o khay he thong.")

    def __init__(self, args):
        super().__init__(args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.runtime = None

    def GetAcceptedControls(self):  # noqa: N802
        return super().GetAcceptedControls() | win32service.SERVICE_ACCEPT_SESSIONCHANGE

    def SvcStop(self):  # noqa: N802
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        if self.runtime is not None:
            self.runtime.stop()
        win32event.SetEvent(self.stop_event)

    def SvcOtherEx(self, control, event_type, data):  # noqa: N802
        if control != win32service.SERVICE_CONTROL_SESSIONCHANGE or self.runtime is None:
            return
        # data = (mã phiên,). Chuyển người dùng thì Windows báo khóa cho phiên vừa rời đi: không tính cho phiên đang dùng
        session = data[0] if isinstance(data, (tuple, list)) and data else None
        in_front = session is None or session == self.runtime.platform.active_session_id()
        if event_type in (WTS_SESSION_LOCK, WTS_SESSION_UNLOCK):
            if in_front:
                self.runtime.tray["session_locked"] = event_type == WTS_SESSION_LOCK
        elif event_type == WTS_SESSION_LOGON:
            threading.Thread(target=self.runtime.platform.launch_tray, daemon=True).start()

    def SvcDoRun(self):  # noqa: N802
        agent_dir = Path(__file__).resolve().parents[1]
        if str(agent_dir) not in sys.path:
            sys.path.insert(0, str(agent_dir))
        from .config import AgentConfig
        from .platform.windows_impl import WindowsServicePlatform
        from .runtime import AgentRuntime

        platform = WindowsServicePlatform()
        platform.data_dir.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s",
                            handlers=[logging.handlers.RotatingFileHandler(platform.data_dir / "agent.log",
                                                                       maxBytes=1_000_000, backupCount=3,
                                                                       encoding="utf-8")])
        servicemanager.LogInfoMsg("OGK-Agent đang khởi động")
        cfg = AgentConfig.load(platform.data_dir)
        cfg.mode, cfg.dns_port, cfg.block_port = "service", platform.dns_port, platform.block_port
        self.runtime = AgentRuntime(cfg, platform)
        platform.launch_tray()
        code = self.runtime.run()
        if code == 3:
            servicemanager.LogErrorMsg("OGK-Agent tự dừng vì không hiển thị được biểu tượng khay (F5.9)")
            os._exit(3)  # để SCM áp Recovery Options (khởi động lại sau 1 phút)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(OGKAgentService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(OGKAgentService)
