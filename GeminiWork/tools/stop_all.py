"""Cleanly terminate running OpenGuard Kids Studio (GeminiWork) dev processes without touching external apps."""
from __future__ import annotations

import os
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ("guardcore.server_app", "guardagent", "guardagent.tray_ui")


def stop_demo_processes() -> int:
    me = os.getpid()
    killed = 0

    pid_file = ROOT / "server" / "storage" / "guardcore.pid"
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text(encoding="ascii").strip())
            if pid != me and psutil.pid_exists(pid):
                psutil.Process(pid).terminate()
                killed += 1
        except Exception:
            pass
        pid_file.unlink(missing_ok=True)

    root_low = str(ROOT).lower()
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if proc.pid == me:
                continue
            name = (proc.info.get("name") or "").lower()
            if "python" not in name:
                continue
            cmd = " ".join(proc.info.get("cmdline") or []).lower()
            if any(t in cmd for t in TARGETS) and ("geminiwork" in cmd or root_low in cmd or "-m guard" in cmd):
                proc.terminate()
                killed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    print(f"[stop_all] Stopped {killed} OpenGuard Kids process(es).")
    return killed


if __name__ == "__main__":
    stop_demo_processes()
