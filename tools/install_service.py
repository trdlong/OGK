"""Đăng ký / gỡ Windows Service OGKAgent (gọi từ install_agent_service.bat / uninstall_agent.bat — CẦN ADMIN).

Dịch vụ chạy bằng chính python.exe của môi trường ảo: `python.exe -m ogk_agent.service` (không dùng
pythonservice.exe để tránh lỗi đường dẫn DLL/sys.path khi chạy dưới LocalSystem).
Dịch vụ HIỆN BÌNH THƯỜNG trong services.msc với tên và mô tả rõ ràng — không ẩn (C2).

Chạy: python tools/install_service.py install|remove --dest "C:\\Program Files\\OGK"
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SERVICE = "OGKAgent"
DISPLAY = "OGK-Agent (ho tro quan ly thoi gian dung may)"
DESCRIPTION = ("OGK - cong cu dong hanh, khong phai phan mem theo doi len. Ap dung luat dung may do phu huynh dat; "
               "tre luon thay bieu tuong OGK o khay he thong. Go cai dat: uninstall_agent.bat (can mat khau phu huynh).")


def install(dest: Path) -> None:
    import win32service
    import win32serviceutil

    python = dest / ".venv" / "Scripts" / "python.exe"
    if not python.exists():
        raise SystemExit(f"Khong thay {python}")
    try:
        win32serviceutil.RemoveService(SERVICE)  # cài lại nhiều lần không hỏng
    except Exception:
        pass
    win32serviceutil.InstallService(
        pythonClassString="ogk_agent.service.OGKAgentService",
        serviceName=SERVICE,
        displayName=DISPLAY,
        startType=win32service.SERVICE_AUTO_START,
        exeName=f'"{python}"',
        exeArgs="-m ogk_agent.service",
        description=DESCRIPTION,
    )
    print("Da dang ky dich vu", SERVICE)


def remove() -> None:
    import win32serviceutil
    try:
        win32serviceutil.StopService(SERVICE)
    except Exception:
        pass
    try:
        win32serviceutil.RemoveService(SERVICE)
        print("Da go dich vu", SERVICE)
    except Exception as exc:
        print("Khong go duoc dich vu (co the chua cai):", exc)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["install", "remove"])
    ap.add_argument("--dest", default=r"C:\Program Files\OGK")
    a = ap.parse_args()
    if a.action == "install":
        install(Path(a.dest))
    else:
        remove()
    sys.exit(0)
