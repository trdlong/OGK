"""Dừng các tiến trình demo OGK (server, agent dev, tray) — dùng trong stop_demo.bat và đầu run_demo.bat.

Hai cách nhận diện:
1. Tệp PID mà mỗi thành phần tự ghi (.devdata/*.pid, server/instance/server.pid).
2. Quét tiến trình python có dòng lệnh chứa `-m ogk_agent` hoặc `-m server.app.main` VÀ đường dẫn thuộc thư mục
   dự án này — để dọn cả tiến trình sót từ lần demo trước (tệp PID đã bị ghi đè).
Chỉ dừng đúng tiến trình OGK của thư mục này — không đụng tới tiến trình khác.
"""
from __future__ import annotations

from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent.parent
PID_FILES = [ROOT / ".devdata" / "tray.pid", ROOT / ".devdata" / "agent.pid", ROOT / "server" / "instance" / "server.pid"]
MARKERS = ("-m ogk_agent", "-m server.app.main")


def _is_ogk_demo(p: psutil.Process) -> bool:
    try:
        cmd = " ".join(p.cmdline())
        cwd = p.cwd()
    except (psutil.Error, OSError):
        return False
    if not any(m in cmd for m in MARKERS):
        return False
    root = str(ROOT).lower()
    return root in cmd.lower() or cwd.lower().startswith(root)


def _stop(p: psutil.Process, label: str) -> None:
    try:
        name = p.name()
        for child in p.children(recursive=True):
            child.terminate()
        p.terminate()
        try:
            p.wait(5)
        except psutil.TimeoutExpired:
            p.kill()
        print(f"Da dung {label} (PID {p.pid}, {name})")
    except psutil.NoSuchProcess:
        pass


def main() -> None:
    stopped: set[int] = set()
    for pf in PID_FILES:
        if pf.exists():
            try:
                p = psutil.Process(int(pf.read_text().strip()))
                if _is_ogk_demo(p):
                    _stop(p, pf.stem)
                    stopped.add(p.pid)
            except (ValueError, psutil.NoSuchProcess):
                pass
            pf.unlink(missing_ok=True)
    for p in psutil.process_iter(["pid", "name"]):
        if p.pid in stopped or not (p.info["name"] or "").lower().startswith("python"):
            continue
        if _is_ogk_demo(p):
            _stop(p, "tien trinh OGK con sot")
            stopped.add(p.pid)
    if not stopped:
        print("Khong co tien trinh demo OGK nao dang chay.")


if __name__ == "__main__":
    main()
