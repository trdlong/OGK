"""Dừng các tiến trình demo (server, agent dev, tray) theo tệp PID mà mỗi thành phần tự ghi.

Chỉ dừng đúng tiến trình OGK của demo — không đụng tới tiến trình khác.
"""
from __future__ import annotations

from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent.parent
PID_FILES = [ROOT / ".devdata" / "tray.pid", ROOT / ".devdata" / "agent.pid", ROOT / "server" / "instance" / "server.pid"]


def main() -> None:
    for pf in PID_FILES:
        if not pf.exists():
            continue
        try:
            pid = int(pf.read_text().strip())
            p = psutil.Process(pid)
            name = p.name()
            for child in p.children(recursive=True):
                child.terminate()
            p.terminate()
            p.wait(5)
            print(f"Da dung {pf.stem} (PID {pid}, {name})")
        except (ValueError, psutil.NoSuchProcess):
            print(f"{pf.stem}: khong con chay")
        except psutil.TimeoutExpired:
            psutil.Process(pid).kill()
        pf.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
