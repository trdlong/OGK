"""Thread-safe Warm Ivory & Indigo Tray Companion UI with dynamic update_menu() & NT1/NT3/NT4/NT6 windows."""
from __future__ import annotations

import json
import os
import queue
import threading
import time
import tkinter as tk
import urllib.request
import webbrowser
from pathlib import Path

from PIL import Image, ImageDraw
import pystray

from ..win_service import idle_seconds_win64

BG = "#FAF7F2"
CARD = "#FFFFFF"
INDIGO = "#273469"
CORAL = "#E05A47"
INK = "#181C2E"
MUTED = "#5A627A"
SAGE = "#2E7D5B"


def _build_badge_icon(color: str) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 4, 60, 60), radius=16, fill=color)
    d.polygon([(32, 13), (50, 21), (47, 42), (32, 52), (17, 42), (14, 21)], outline="#FFFFFF", width=3)
    d.line([(24, 33), (30, 39), (42, 26)], fill="#FFFFFF", width=4)
    return img


class TrayCompanion:
    def __init__(self, state_dir: Path, ipc_port: int = 47931):
        self.state_dir = state_dir
        self.ipc_port = ipc_port
        self._ui_queue: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self._paired = False
        self._status = "unpaired"
        self._snapshot: dict = {}
        self._icons = {
            "active": _build_badge_icon(INDIGO),
            "grace": _build_badge_icon("#D9822B"),
            "locked": _build_badge_icon(CORAL),
            "paused": _build_badge_icon(SAGE),
            "unpaired": _build_badge_icon("#7B849B"),
        }
        self._last_icon_key = "unpaired"
        self._lock_win: tk.Toplevel | None = None
        self.icon: pystray.Icon | None = None
        self.root = tk.Tk()
        self.root.withdraw()

    def _token(self) -> str:
        p = self.state_dir / "ipc_token"
        return p.read_text(encoding="ascii").strip() if p.exists() else ""

    def _ipc(self, method: str, path: str, body: dict | None = None) -> dict | None:
        tok = self._token()
        if not tok:
            return None
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.ipc_port}{path}",
            data=json.dumps(body).encode("utf-8") if body is not None else None,
            method=method,
            headers={"X-Guard-Token": tok, "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return None

    def _build_menu(self) -> pystray.Menu:
        if not self._paired:
            return pystray.Menu(
                pystray.MenuItem("OpenGuard Kids — Chưa ghép đôi", None, enabled=False),
                pystray.MenuItem("Nhập mã ghép đôi 8 ký tự…", lambda: self._ui_queue.put(("pair", None))),
                pystray.MenuItem("Ứng dụng này ghi nhận gì về em? (NT1)", lambda: self._ui_queue.put(("privacy", None))),
            )
        rem = max(0, (int(self._snapshot.get("remaining_sec", 0)) + 59) // 60)
        return pystray.Menu(
            pystray.MenuItem(f"Còn lại hôm nay: {rem} phút", lambda: self._ui_queue.put(("home", None)), default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Hôm nay em đã dùng gì? (NT5)", lambda: self._ui_queue.put(("portal", None))),
            pystray.MenuItem("Xin thêm giờ (NT3)", lambda: self._ui_queue.put(("req_time", None))),
            pystray.MenuItem("Em nghĩ trang/ứng dụng bị chặn nhầm (NT3)", lambda: self._ui_queue.put(("req_wrong", None))),
            pystray.MenuItem("Ứng dụng này ghi nhận gì về em? (NT1)", lambda: self._ui_queue.put(("privacy", None))),
        )

    def _poll_loop(self) -> None:
        while not self._stop.is_set():
            vis = bool(self.icon and self.icon.visible)
            self._ipc(
                "POST",
                "/tray/heartbeat",
                {"pid": os.getpid(), "icon_visible": vis, "idle_sec": idle_seconds_win64(), "session_locked": False},
            )
            snap = self._ipc("GET", "/status")
            if snap:
                prev_paired = self._paired
                self._snapshot = snap
                self._paired = bool(snap.get("paired"))
                self._status = snap.get("status", "unpaired")
                if self.icon:
                    if self._status != self._last_icon_key and self._status in self._icons:
                        self._last_icon_key = self._status
                        self.icon.icon = self._icons[self._status]
                    if prev_paired != self._paired:
                        # Refresh Windows native HMENU immediately on pairing state transitions!
                        self.icon.menu = self._build_menu()
                        self.icon.update_menu()
                self._ui_queue.put(("sync", snap))
            self._stop.wait(2.0)

    def _drain_ui(self) -> None:
        try:
            while True:
                ev, payload = self._ui_queue.get_nowait()
                if ev == "sync":
                    self._handle_sync(payload)
                elif ev == "home":
                    self._show_home()
                elif ev == "privacy":
                    self._show_privacy_nt1()
                elif ev == "pair":
                    self._show_pair_dialog()
                elif ev == "req_time":
                    self._show_request_dialog("more_time")
                elif ev == "req_wrong":
                    self._show_request_dialog("wrong_block")
                elif ev == "portal":
                    res = self._ipc("POST", "/open-kid-portal", {})
                    if res and res.get("url"):
                        webbrowser.open(res["url"])
        except queue.Empty:
            pass
        if not self._stop.is_set():
            self.root.after(250, self._drain_ui)

    def _handle_sync(self, snap: dict) -> None:
        if snap.get("status") == "locked":
            self._show_lock_overlay(snap.get("lock_reason", ""), snap.get("guardian", "Bố mẹ"))
        else:
            if self._lock_win and self._lock_win.winfo_exists():
                self._lock_win.destroy()
                self._lock_win = None
        for note in snap.get("notifications", []):
            kind = note.get("kind")
            if kind == "app_blocked":
                self._toast(f"Đã tạm dừng {note.get('app')}", note.get("reason", ""))
            elif kind == "pin_mismatch":
                self._toast("Cảnh báo chứng chỉ bảo mật", "Chứng chỉ TLS máy chủ không khớp mã ghim SPKI.")
            elif kind == "quota_warning":
                self._toast("Sắp hết giờ dùng máy", f"Còn {note.get('value')} phút nữa, em lưu bài lại nhé!")

    def _styled_window(self, title: str, w: int = 440, h: int = 320) -> tk.Toplevel:
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=BG)
        win.geometry(f"{w}x{h}")
        win.attributes("-topmost", True)
        return win

    def _toast(self, title: str, msg: str) -> None:
        w = self._styled_window(title, 420, 170)
        tk.Label(w, text=title, bg=BG, fg=INDIGO, font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=20, pady=(18, 6))
        tk.Label(w, text=msg, bg=BG, fg=INK, wraplength=380, justify="left", font=("Segoe UI", 10)).pack(anchor="w", padx=20)
        tk.Button(w, text="Đã hiểu", bg=INDIGO, fg="white", relief="flat", padx=14, pady=6, command=w.destroy).pack(anchor="e", padx=20, pady=16)

    def _show_home(self) -> None:
        w = self._styled_window("OpenGuard Kids — Thời gian hôm nay", 430, 260)
        rem = max(0, (int(self._snapshot.get("remaining_sec", 0)) + 59) // 60)
        tk.Label(w, text=f"Còn lại hôm nay: {rem} phút", bg=BG, fg=INDIGO, font=("Segoe UI", 18, "bold")).pack(pady=(22, 6))
        tk.Label(
            w,
            text=f"Đã dùng {self._snapshot.get('used_min', 0)} / {self._snapshot.get('quota_min', 90)} phút · Luật của {self._snapshot.get('guardian', 'Bố mẹ')}",
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 10),
        ).pack(pady=(0, 18))
        tk.Button(w, text="Xem báo cáo chung với bố mẹ (NT5)", bg=INDIGO, fg="white", relief="flat", padx=14, pady=8, command=lambda: self._ui_queue.put(("portal", None))).pack(pady=4)
        tk.Button(w, text="Xin thêm giờ (NT3)", bg=CARD, fg=INDIGO, relief="solid", bd=1, padx=14, pady=6, command=lambda: self._ui_queue.put(("req_time", None))).pack(pady=4)

    def _show_privacy_nt1(self) -> None:
        w = self._styled_window("Ứng dụng này ghi nhận gì về em? (NT1)", 480, 340)
        tk.Label(w, text="OpenGuard Kids là công cụ đồng hành minh bạch", bg=BG, fg=INDIGO, font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=20, pady=(18, 8))
        txt = (
            "✓ CHỈ GHI 3 ĐIỀU:\n"
            "  1. Tổng thời gian dùng máy mỗi ngày (dừng đếm khi nghỉ 5 phút).\n"
            "  2. Tên ứng dụng em mở và thời lượng.\n"
            "  3. Tên miền chính của website (ví dụ: wikipedia.org).\n\n"
            "✕ TUYỆT ĐỐI KHÔNG:\n"
            "  • Không đọc tin nhắn, email, bài làm.\n"
            "  • Không chụp màn hình, không bật webcam, không ghi phím gõ.\n"
            "  • Không bao giờ chạy ẩn — biểu tượng luôn hiển thị.\n\n"
            "☎ Hỗ trợ khẩn cấp NT6 luôn mở: 111 · 113 · 114 · 115"
        )
        tk.Label(w, text=txt, bg=CARD, fg=INK, justify="left", anchor="w", padx=14, pady=12, font=("Segoe UI", 9.5)).pack(fill="both", expand=True, padx=20, pady=6)
        tk.Button(w, text="Đóng", bg=INDIGO, fg="white", relief="flat", padx=14, pady=6, command=w.destroy).pack(anchor="e", padx=20, pady=10)

    def _show_pair_dialog(self) -> None:
        w = self._styled_window("Ghép đôi thiết bị", 400, 210)
        tk.Label(w, text="Nhập mã ghép đôi 8 ký tự từ bố mẹ:", bg=BG, fg=INDIGO, font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=20, pady=(18, 8))
        ent = tk.Entry(w, font=("Consolas", 15, "bold"), justify="center")
        ent.pack(fill="x", padx=20, pady=6)
        lbl = tk.Label(w, text="", bg=BG, fg=CORAL, font=("Segoe UI", 9))
        lbl.pack()

        def go():
            res = self._ipc("POST", "/pair", {"code": ent.get().strip()})
            if res and res.get("ok"):
                w.destroy()
            else:
                lbl.config(text=(res or {}).get("error", "Ghép đôi thất bại."))

        tk.Button(w, text="Kết nối ngay", bg=INDIGO, fg="white", relief="flat", padx=16, pady=7, command=go).pack(pady=10)

    def _show_request_dialog(self, kind: str) -> None:
        title = "Xin thêm thời gian (NT3)" if kind == "more_time" else "Báo trang/ứng dụng bị chặn nhầm (NT3)"
        w = self._styled_window(title, 440, 280)
        tk.Label(w, text=title, bg=BG, fg=INDIGO, font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=20, pady=(16, 8))
        subj_ent = None
        if kind == "wrong_block":
            tk.Label(w, text="Tên miền hoặc tên ứng dụng (.exe):", bg=BG, fg=INK).pack(anchor="w", padx=20)
            subj_ent = tk.Entry(w, font=("Segoe UI", 10))
            subj_ent.pack(fill="x", padx=20, pady=4)
        tk.Label(w, text="Lời nhắn gửi bố mẹ:", bg=BG, fg=INK).pack(anchor="w", padx=20)
        reason_ent = tk.Entry(w, font=("Segoe UI", 10))
        reason_ent.pack(fill="x", padx=20, pady=4)
        msg_lbl = tk.Label(w, text="", bg=BG, fg=SAGE)
        msg_lbl.pack(pady=4)

        def send():
            payload = {"kind": kind, "reason": reason_ent.get().strip()}
            if kind == "more_time":
                payload["minutes"] = 15
            else:
                payload["subject"] = subj_ent.get().strip() if subj_ent else ""
            res = self._ipc("POST", "/request", payload)
            if res and res.get("ok"):
                w.destroy()
                self._toast("Đã gửi bố mẹ!", "Khi bố mẹ trả lời, máy sẽ cập nhật ngay.")
            else:
                msg_lbl.config(text=(res or {}).get("message", "Không gửi được yêu cầu."), fg=CORAL)

        tk.Button(w, text="Gửi lời nhắn", bg=INDIGO, fg="white", relief="flat", padx=16, pady=7, command=send).pack(pady=8)

    def _show_lock_overlay(self, reason: str, guardian: str) -> None:
        if self._lock_win and self._lock_win.winfo_exists():
            return
        w = tk.Toplevel(self.root)
        w.attributes("-fullscreen", True)
        w.attributes("-topmost", True)
        w.configure(bg=INDIGO)
        self._lock_win = w
        txt = {
            "quota": "Hôm nay em đã dùng đủ thời gian rồi. Nghỉ ngơi cho khỏe mắt nhé!",
            "schedule": f"Bây giờ là khung giờ nghỉ theo lịch {guardian} đã đặt.",
            "parent": f"{guardian} vừa tạm khóa màn hình.",
        }.get(reason, "Máy tính đang tạm nghỉ.")
        tk.Label(w, text="🌙 Đến giờ nghỉ ngơi rồi!", bg=INDIGO, fg="#FAF7F2", font=("Segoe UI", 28, "bold")).pack(pady=(140, 14))
        tk.Label(w, text=txt, bg=INDIGO, fg="#DCE2FA", font=("Segoe UI", 14)).pack(pady=6)
        tk.Button(w, text="Xin thêm giờ từ bố mẹ (NT3)", bg=CORAL, fg="white", relief="flat", font=("Segoe UI", 12, "bold"), padx=20, pady=10, command=lambda: self._show_request_dialog("more_time")).pack(pady=28)
        tk.Label(w, text="☎ Hỗ trợ khẩn cấp NT6 luôn sẵn sàng: 111 (Bảo vệ Trẻ em) · 113 · 114 · 115", bg=INDIGO, fg="#9BE5C4", font=("Segoe UI", 11)).pack(side="bottom", pady=30)

    def run(self) -> None:
        self.icon = pystray.Icon("OpenGuardKids", self._icons["unpaired"], "OpenGuard Kids", self._build_menu())
        threading.Thread(target=self.icon.run, daemon=True, name="tray-icon").start()
        threading.Thread(target=self._poll_loop, daemon=True, name="tray-poll").start()
        self.root.after(250, self._drain_ui)
        self.root.mainloop()
