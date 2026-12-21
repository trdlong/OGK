"""Chụp ảnh từng cửa sổ của trẻ trong Tray (mục 8.4) — CÔNG CỤ PHÁT TRIỂN, không nằm trong sản phẩm.

Playwright không chụp được cửa sổ customtkinter, nên công cụ này mở lần lượt các cửa sổ mẫu của
`python -m ogk_agent.tray --demo-windows` (dữ liệu giả, không cần agent/server) và chụp đúng vùng nội dung
vật lý (client rect theo DPI thật) của từng cửa sổ bằng Pillow (`ImageGrab`) vào `docs/screenshots/tray/<tên>.png`.
Luôn ép cửa sổ OGK nổi lên trên cùng (`HWND_TOPMOST`) và căn giữa màn hình trước khi chụp để không dính
cửa sổ khác hay bị thanh taskbar che; vẫn nên xem lại bằng mắt toàn bộ ảnh sau khi chụp.

Chạy: .venv\\Scripts\\python tools\\screenshot_tray.py [thư_mục_ra]
"""
from __future__ import annotations

import builtins
import ctypes
from ctypes import wintypes
import sys
import time
import tkinter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))

from PIL import ImageGrab  # noqa: E402

import ogk_agent.tray.__main__ as tray_main  # noqa: E402

HWND_TOPMOST = -1
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_SHOWWINDOW = 0x0040


def _enable_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _client_bbox(w: tkinter.Toplevel) -> tuple[int, int, int, int]:
    """Tọa độ pixel vật lý (left, top, right, bottom) của vùng nội dung cửa sổ Tk trên Windows."""
    user32 = ctypes.windll.user32
    hwnd = w.winfo_id()
    rect = wintypes.RECT()
    pt = wintypes.POINT(0, 0)
    if user32.GetClientRect(hwnd, ctypes.byref(rect)) and user32.ClientToScreen(hwnd, ctypes.byref(pt)):
        left, top = pt.x, pt.y
        right, bottom = left + rect.right, top + rect.bottom
        if right - left > 20 and bottom - top > 20:
            return (left, top, right, bottom)
    x, y = w.winfo_rootx(), w.winfo_rooty()
    return (x, y, x + w.winfo_width(), y + w.winfo_height())


def _bring_front(w: tkinter.Toplevel) -> None:
    """Ép cửa sổ OGK lên trên cùng (kể cả LockOverlay(demo=True) vốn tự đặt topmost=False)."""
    user32 = ctypes.windll.user32
    w.deiconify()
    w.attributes("-topmost", True)
    w.lift()
    w.focus_force()
    hwnd = w.winfo_id()
    top_hwnd = user32.GetParent(hwnd) or hwnd
    user32.SetWindowPos(top_hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
    user32.BringWindowToTop(top_hwnd)


def main() -> int:
    _enable_dpi_awareness()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots" / "tray"
    out.mkdir(parents=True, exist_ok=True)

    def on_print(*args, **kw):
        msg = " ".join(str(a) for a in args)
        builtins.print(msg, **kw)
        if not msg.startswith("OK  "):
            return
        name = msg[4:].strip()
        root = tkinter._default_root
        # Chờ toàn bộ callback after() (VD: LockOverlay.after(50, lift) và fit_height) hoàn tất
        t = time.time()
        while time.time() - t < 0.7:
            root.update()
            time.sleep(0.03)
        wins = [w for w in root.winfo_children() if isinstance(w, tkinter.Toplevel) and w.winfo_viewable()]
        if not wins:
            builtins.print("    (không thấy cửa sổ để chụp)")
            return
        w = wins[-1]
        # Căn giữa màn hình (trừ cửa sổ khóa toàn màn hình) để không bị taskbar hay mép màn hình che
        if name != "lock":
            w.update_idletasks()
            sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
            ww, wh = w.winfo_width(), w.winfo_height()
            if ww > 50 and wh > 50 and ww < sw and wh < sh:
                cx = max(20, (sw - ww) // 2)
                cy = max(20, min((sh - wh) // 2, sh - wh - 60))
                w.geometry(f"+{cx}+{cy}")
        _bring_front(w)
        t = time.time()
        while time.time() - t < 0.45:
            root.update()
            time.sleep(0.03)
        bbox = _client_bbox(w)
        ImageGrab.grab(bbox=bbox, all_screens=True).save(out / f"{name}.png")

    tray_main.print = on_print
    code = tray_main.demo_windows(0.3)
    builtins.print(f"Ảnh lưu ở {out}")
    return code


if __name__ == "__main__":
    sys.exit(main())
