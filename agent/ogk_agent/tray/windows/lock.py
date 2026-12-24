"""Màn hình khóa = lớp phủ toàn màn hình (F1.2, F1.4, NT6).

Hiện: lý do, khi nào dùng lại được, ai đặt luật, nút "Xin thêm giờ", SỐ KHẨN CẤP 111/112/113/114/115.
KHÔNG chặn phím hệ thống (Ctrl+Alt+Del, Win+L vẫn dùng được) và không che cuộc gọi khẩn cấp của
hệ điều hành. Nếu lớp phủ bị đóng khi vẫn đang khóa: Tray mở lại ở lần kiểm tra kế tiếp; chế độ service
còn có dự phòng ngắt phiên (WTSDisconnectSession).
"""
from __future__ import annotations

import ctypes

import customtkinter as ctk

from .. import theme
from .common import big_button, body_label, mascot, title_label

RDW_INVALIDATE, RDW_ALLCHILDREN = 0x1, 0x80

# Dự phòng khi agent không gửi unlock_text (bản cũ). "quota" để trống: tiêu đề đã nói "Hẹn gặp lại ngày mai!"
WHEN_TEXT = {
    "quota": "",
    "schedule": "Em dùng lại được khi tới giờ bố mẹ cho phép.",
    "parent": "Em dùng lại được khi bố mẹ mở khóa.",
}


class LockOverlay:
    """Màn hình khóa.

    demo=False (máy thật của trẻ, chế độ service): phủ toàn màn hình, luôn trên cùng.
    demo=True (chế độ dev — phụ huynh và "máy của trẻ" là CÙNG một máy): hiện thành cửa sổ lớn có nhãn
    "giả lập máy của trẻ", di chuyển/đóng được, để người demo vẫn chuyển sang dashboard mở khóa hoặc duyệt yêu cầu.
    Phủ toàn màn hình ở chế độ dev sẽ khóa luôn màn hình của người demo (không vào được dashboard).
    """

    def __init__(self, master, reason: str, reason_text: str, owner: str, emergency: list, on_more_time,
                 demo: bool = False, on_dismiss=None, unlock_text: str | None = None):
        self.win = ctk.CTkToplevel(master)
        theme.set_window_icon(self.win)
        self.win.configure(fg_color=theme.BG if demo else theme.PRIMARY_SOFT)
        if demo:
            self.win.title("OGK — Màn hình khóa (giả lập máy của trẻ — chế độ demo)")
            self.win.geometry("820x760")
            self.win.attributes("-topmost", False)
            self.win.after(50, self.win.lift)

            def dismiss():
                if on_dismiss:
                    on_dismiss()
                self.close()
            self.win.protocol("WM_DELETE_WINDOW", dismiss)
            banner = ctk.CTkFrame(self.win, fg_color=theme.SUN_SOFT, corner_radius=0)
            banner.pack(fill="x")
            body_label(banner, "CHẾ ĐỘ DEMO TRÊN MỘT MÁY — trên máy thật của trẻ, màn hình này phủ toàn màn hình. "
                               "Mở dashboard (https://localhost:8443) để Mở khóa hoặc duyệt “Xin thêm giờ”.",
                       size=13, wrap=760, justify="center").pack(fill="x", padx=16, pady=8)
        else:
            self.win.title("OGK — Máy đang tạm nghỉ")
            self.win.attributes("-fullscreen", True)
            self.win.attributes("-topmost", True)
            self.win.protocol("WM_DELETE_WINDOW", lambda: None)  # nút X không đóng; Alt+F4/Task Manager vẫn được
        wrap = ctk.CTkFrame(self.win, fg_color=theme.SURFACE, corner_radius=28, border_width=1,
                            border_color=theme.NEUTRAL)
        wrap.place(relx=0.5, rely=0.55 if demo else 0.5, anchor="center")
        inner = ctk.CTkFrame(wrap, fg_color=theme.SURFACE)
        inner.pack(padx=52, pady=38)
        mascot(inner, "sleep", 132, bg=theme.SURFACE).pack()
        # Căn giữa cả khối chữ (trước: tiêu đề hai dòng căn trái trong một thẻ căn giữa)
        title_label(inner, reason_text or "Máy đang tạm nghỉ.", size=32, wrap=500, justify="center").pack(pady=(14, 4))
        when = WHEN_TEXT.get(reason, "") if unlock_text is None else unlock_text
        if when:
            body_label(inner, when, size=19, wrap=500, justify="center").pack()
        body_label(inner, f"Luật do {owner} đặt. Bài em đang làm vẫn còn nguyên.", size=15, color=theme.MUTED,
                   wrap=500, justify="center").pack(pady=(6, 20))
        big_button(inner, "Xin bố mẹ thêm giờ", on_more_time, "sun").pack(fill="x", pady=(0, 18))
        em = ctk.CTkFrame(inner, fg_color=theme.PRIMARY_SOFT, corner_radius=16)
        em.pack(fill="x")
        body_label(em, "Khi cần giúp đỡ khẩn cấp, em hãy gọi:", size=15).pack(anchor="w", padx=16, pady=(12, 6))
        grid = ctk.CTkFrame(em, fg_color=theme.PRIMARY_SOFT)
        grid.pack(fill="x", padx=12, pady=(0, 12))
        for i, (num, label) in enumerate(emergency):
            cell = ctk.CTkFrame(grid, fg_color=theme.SURFACE, corner_radius=12)
            cell.grid(row=0, column=i, padx=4, sticky="nsew")
            ctk.CTkLabel(cell, text=num, text_color=theme.PRIMARY, font=(theme.TITLE_FONT, 26, "bold")).pack(padx=10, pady=(6, 0))
            ctk.CTkLabel(cell, text=label, text_color=theme.INK, font=(theme.BODY_FONT, 13), wraplength=92).pack(
                padx=6, pady=(0, 6))
            grid.grid_columnconfigure(i, weight=1, uniform="so", minsize=104)  # năm ô rộng bằng nhau

    def repaint(self) -> None:
        """Bảo Windows vẽ lại cả lớp phủ. Phiên vừa bị ngắt rồi nối lại thì phần đang vẽ dở bị mất, lộ hình nền."""
        try:
            ctypes.windll.user32.RedrawWindow(ctypes.c_void_p(self.win.winfo_id()), None, None,
                                              RDW_INVALIDATE | RDW_ALLCHILDREN)
        except (OSError, AttributeError):
            pass

    def visible(self) -> bool:
        try:
            return bool(self.win.winfo_exists() and self.win.winfo_viewable())
        except Exception:
            return False

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()
