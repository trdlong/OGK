"""Windows Service installer/controller for OpenGuardKidsService (safe unquoted exeName + ACL ProgramData)."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT_DIR = ROOT / "agent"
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

from guardagent.win_service import SERVICE_DISPLAY, SERVICE_NAME, create_windows_service_class  # noqa: E402

try:
    OpenGuardWinService = create_windows_service_class()
except Exception:  # pragma: no cover - non-Windows or missing pywin32
    OpenGuardWinService = None


def _ensure_programdata_acl() -> Path:
    data_dir = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "OpenGuardKids"
    data_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["icacls", str(data_dir), "/inheritance:r", "/grant:r", "SYSTEM:(OI)(CI)F", "Administrators:(OI)(CI)F"],
        check=False,
        capture_output=True,
    )
    return data_dir


def main() -> None:
    ap = argparse.ArgumentParser(description="Manage OpenGuardKidsService on Windows")
    ap.add_argument("action", choices=["install", "start", "stop", "remove", "status"])
    args = ap.parse_args()

    import win32service
    import win32serviceutil

    cls = create_windows_service_class()
    module_spec = f"{Path(__file__).stem}.{cls.__name__}"

    if args.action == "install":
        data_dir = _ensure_programdata_acl()
        exe_path = str(Path(sys.executable).resolve())
        win32serviceutil.InstallService(
            pythonClassString=module_spec,
            serviceName=SERVICE_NAME,
            displayName=SERVICE_DISPLAY,
            startType=win32service.SERVICE_AUTO_START,
            exeName=exe_path,
            description=cls._svc_description_,
        )
        print(f"[service_ctl] Installed {SERVICE_NAME} (data: {data_dir}).")
    elif args.action == "start":
        win32serviceutil.StartService(SERVICE_NAME)
        print(f"[service_ctl] Started {SERVICE_NAME}.")
    elif args.action == "stop":
        win32serviceutil.StopService(SERVICE_NAME)
        print(f"[service_ctl] Stopped {SERVICE_NAME}.")
    elif args.action == "remove":
        try:
            win32serviceutil.StopService(SERVICE_NAME)
        except Exception:
            pass
        win32serviceutil.RemoveService(SERVICE_NAME)
        print(f"[service_ctl] Removed {SERVICE_NAME}.")
    elif args.action == "status":
        st = win32serviceutil.QueryServiceStatus(SERVICE_NAME)
        print(f"[service_ctl] {SERVICE_NAME} state code = {st[1]}")


if __name__ == "__main__":
    main()
