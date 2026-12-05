"""Chụp ảnh từng cửa sổ của trẻ trong Tray (mục 8.4) — CÔNG CỤ PHÁT TRIỂN, không nằm trong sản phẩm.

Playwright không chụp được cửa sổ customtkinter, nên công cụ này mở lần lượt các cửa sổ mẫu của
`python -m ogk_agent.tray --demo-windows` (dữ liệu giả, không cần agent/server) và chụp đúng vùng cửa sổ trên màn hình
bằng Pillow (ImageGrab) vào docs/screenshots/tray/<tên>.png. ImageGrab chụp VÙNG MÀN HÌNH, nên cửa sổ OGK được đặt
"luôn trên cùng" trước khi chụp; dù vậy hãy THU NHỎ mọi cửa sổ khác trước khi chạy và XEM LẠI từng ảnh trước khi
commit (lần chạy ngày 22/11 có ảnh dính nội dung cửa sổ khác của máy — đã xóa). Cần chạy trong phiên Windows đang mở
(không khóa màn hình); cửa sổ khóa mẫu phủ toàn màn hình ~1 giây.

Chạy: .venv\\Scripts\\python tools\\screenshot_tray.py [thư_mục_ra]
"""
from __future__ import annotations

import builtins
import sys
import time
import tkinter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))

from PIL import ImageGrab  # noqa: E402

import ogk_agent.tray.__main__ as tray_main  # noqa: E402


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots" / "tray"
    out.mkdir(parents=True, exist_ok=True)

    def on_print(*args, **kw):
        # demo_windows in "OK  <tên>" ngay sau khi mở một cửa sổ → chờ vẽ xong rồi chụp đúng vùng cửa sổ đó
        msg = " ".join(str(a) for a in args)
        builtins.print(msg, **kw)
        if not msg.startswith("OK  "):
            return
        root = tkinter._default_root
        t = time.time()
        while time.time() - t < 1.0:
            root.update()
            time.sleep(0.03)
        wins = [w for w in root.winfo_children() if isinstance(w, tkinter.Toplevel) and w.winfo_viewable()]
        if not wins:
            builtins.print("    (không thấy cửa sổ để chụp)")
            return
        w = wins[-1]
        # "luôn trên cùng" để vùng chụp là cửa sổ OGK, không phải cửa sổ khác đang che (tránh chụp nhầm nội dung riêng)
        w.attributes("-topmost", True)
        w.lift()
        w.focus_force()
        root.update()
        time.sleep(0.2)
        x, y = w.winfo_rootx(), w.winfo_rooty()
        ImageGrab.grab(bbox=(x, y, x + w.winfo_width(), y + w.winfo_height())).save(out / f"{msg[4:].strip()}.png")

    tray_main.print = on_print
    code = tray_main.demo_windows(0.3)
    builtins.print(f"Ảnh lưu ở {out}")
    return code


if __name__ == "__main__":
    sys.exit(main())
