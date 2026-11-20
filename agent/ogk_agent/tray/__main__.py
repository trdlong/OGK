"""Chạy Tray UI: python -m ogk_agent.tray [--data-dir .devdata] [--demo-windows]

--demo-windows: mở lần lượt từng cửa sổ của trẻ trong vài giây rồi tự đóng (kiểm tra không lỗi, GĐ6).
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path


def demo_windows(seconds: float = 1.5) -> int:
    import customtkinter as ctk

    from . import theme
    from .windows.about import AboutWindow, PairWindow
    from .windows.block import BlockWindow
    from .windows.lock import LockOverlay
    from .windows.request import MoreTimeWindow, ResponseWindow, WrongBlockWindow
    from .windows.warning import GraceWindow, WarningWindow

    theme.load_fonts()
    root = ctk.CTk()
    root.withdraw()
    noop = lambda *a, **k: {"ok": True}  # noqa: E731
    emergency = [["111", "Tổng đài bảo vệ trẻ em"], ["112", "Cứu nạn"], ["113", "Công an"], ["114", "Cứu hỏa"],
                 ["115", "Cấp cứu"]]
    factories = [
        ("warning", lambda: WarningWindow(root, 5, noop)),
        ("grace", lambda: GraceWindow(root, lambda: 42, noop)),
        ("block_app", lambda: BlockWindow(root, "blocked_app", "game.exe",
                                          "Trò chơi này đang tạm nghỉ. Bố mẹ đã đặt luật: chỉ chơi game sau 5 giờ chiều.", noop)),
        ("block_domain", lambda: BlockWindow(root, "blocked_domain", "tiktok.com",
                                             "Trang thuộc nhóm “Mạng xã hội”. Mẹ đã đặt luật chặn nhóm này.", noop)),
        ("more_time", lambda: MoreTimeWindow(root, noop, [{"status": "approved", "response_message": "Mẹ đồng ý nhé!"}])),
        ("wrong_block", lambda: WrongBlockWindow(root, noop, "scratch.mit.edu")),
        ("response", lambda: ResponseWindow(root, True, "Mẹ cho thêm 15 phút, làm bài xong rồi nghỉ nhé!", "more_time")),
        ("about", lambda: AboutWindow(root, noop)),
        ("pair", lambda: PairWindow(root, lambda c: (False, "Mã không đúng"))),
        ("lock_demo", lambda: LockOverlay(root, "parent", "Bố mẹ vừa tạm khóa máy.", "Mẹ", emergency, noop, demo=True)),
        ("lock", lambda: LockOverlay(root, "quota", "Hôm nay em đã dùng máy đủ rồi. Hẹn gặp lại ngày mai!", "Mẹ",
                                     emergency, noop)),
    ]
    errors = []
    state = {"i": 0, "cur": None}

    def step():
        if state["cur"] is not None:
            try:
                state["cur"].close()
            except Exception as exc:
                errors.append(f"{factories[state['i'] - 1][0]}: {exc}")
        if state["i"] >= len(factories):
            root.quit()
            return
        name, make = factories[state["i"]]
        state["i"] += 1
        try:
            state["cur"] = make()
            root.update()
            print(f"OK  {name}")
        except Exception as exc:
            errors.append(f"{name}: {exc!r}")
            state["cur"] = None
            print(f"LOI {name}: {exc!r}")
        root.after(int(seconds * 1000), step)

    root.after(100, step)
    root.mainloop()
    root.destroy()
    print(f"Da mo {len(factories)} cua so, {len(errors)} loi")
    return 1 if errors else 0


_MUTEX = None


def acquire_single_instance() -> bool:
    """Chỉ cho MỘT Tray chạy trong mỗi phiên Windows (mutex có tên "Local\\OGK_Tray").

    Nếu đã có Tray (ví dụ còn sót từ lần demo trước, hoặc agent vừa mở lại Tray), bản mới thoát ngay để trẻ
    không thấy hai biểu tượng và hai cửa sổ trùng nhau. Mutex tự giải phóng khi tiến trình kết thúc.
    """
    global _MUTEX
    import ctypes
    ERROR_ALREADY_EXISTS = 183
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    _MUTEX = kernel32.CreateMutexW(None, False, "Local\\OGK_Tray")
    return bool(_MUTEX) and kernel32.GetLastError() != ERROR_ALREADY_EXISTS


def main() -> None:
    ap = argparse.ArgumentParser(description="OGK Tray UI")
    ap.add_argument("--data-dir", default=".devdata")
    ap.add_argument("--demo-windows", action="store_true")
    ap.add_argument("--seconds", type=float, default=1.5)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO)
    if args.demo_windows:
        sys.exit(demo_windows(args.seconds))
    import os

    from .tray_app import TrayApp
    data_dir = Path(args.data_dir).resolve()
    try:
        (data_dir / "tray.pid").write_text(str(os.getpid()))  # cho stop_demo.bat (chế độ dev)
    except OSError:
        pass  # chế độ service: thư mục ProgramData chỉ SYSTEM/Admin ghi được
    if not acquire_single_instance():
        logging.info("Tray OGK đã chạy trong phiên này — thoát để không hiện hai biểu tượng/cửa sổ.")
        return
    TrayApp(data_dir).run()


if __name__ == "__main__":
    main()
