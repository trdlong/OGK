"""Cửa sổ cảnh báo 10/5/1 phút và ân hạn 60 giây (F1.4) — đồng hồ đếm ngược lớn, lời nhẹ nhàng."""
from __future__ import annotations

import customtkinter as ctk

from .. import theme
from .common import base_window, big_button, fit_height, mascot, title_label


class WarningWindow:
    """Cảnh báo sắp hết giờ: 'Còn 5 phút nữa thôi. Em lưu bài lại nhé!'

    Ở lại cho tới khi em bấm, số phút tự giảm theo. Bản cũ tự tắt sau 20 giây: em rời mắt một lát là không biết đã được nhắc.
    """

    def __init__(self, master, minutes: int, on_more_time, minutes_getter=None):
        self.minutes_getter = minutes_getter
        self.win = base_window(master, "OGK — Sắp hết giờ", 460, 340)
        frame = ctk.CTkFrame(self.win, fg_color=theme.BG)
        frame.pack(fill="both", expand=True, padx=24, pady=20)
        top = ctk.CTkFrame(frame, fg_color=theme.BG)
        top.pack(fill="x")
        mascot(top, "happy", 80).pack(side="left")
        self.number = ctk.CTkLabel(top, text=f"{minutes}", text_color=theme.PRIMARY,
                                   font=(theme.TITLE_FONT, 64, "bold"))
        self.number.pack(side="left", padx=(16, 4))
        ctk.CTkLabel(top, text="phút", text_color=theme.PRIMARY, font=(theme.TITLE_FONT, 22, "bold")).pack(
            side="left", pady=(28, 0))
        ctk.CTkLabel(top, text="nữa thôi", text_color=theme.MUTED, font=(theme.BODY_FONT, 16)).pack(
            side="left", padx=(8, 0), pady=(30, 0))
        title_label(frame, "Em lưu bài lại nhé!").pack(anchor="w", pady=(12, 16))
        row = ctk.CTkFrame(frame, fg_color=theme.BG)
        row.pack(fill="x")
        big_button(row, "Em biết rồi", self.close).pack(side="left", expand=True, fill="x", padx=(0, 8))
        big_button(row, "Xin thêm giờ", lambda: (self.close(), on_more_time()), "ghost").pack(
            side="left", expand=True, fill="x")
        fit_height(self.win, 460)
        if minutes_getter is not None:
            self.win.after(1000, self._tick)

    def _tick(self):
        if not self.win.winfo_exists():
            return
        left = self.minutes_getter()
        if left is None:  # đã khóa, đang ân hạn, hoặc bố mẹ vừa cho thêm giờ → lời nhắc này hết đúng
            self.close()
            return
        self.number.configure(text=str(left))
        self.win.after(1000, self._tick)

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()


class GraceWindow:
    """Ân hạn 60 giây: đếm ngược lớn 'Em lưu bài lại nhé' trước khi khóa (hết giờ, hoặc bố mẹ hẹn khóa)."""

    def __init__(self, master, seconds_getter, on_more_time, title: str = "Hôm nay em đã dùng máy đủ rồi."):
        self.seconds_getter = seconds_getter
        self.win = base_window(master, "OGK — Lưu bài nhé", 480, 380)
        frame = ctk.CTkFrame(self.win, fg_color=theme.SUN_SOFT, corner_radius=0)
        frame.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(frame, fg_color=theme.SUN_SOFT)
        inner.pack(fill="both", expand=True, padx=24, pady=20)
        title_label(inner, title, size=22).pack(anchor="w")
        ctk.CTkLabel(inner, text="Em lưu bài lại nhé! Máy sẽ tạm nghỉ sau:", text_color=theme.INK,
                     font=(theme.BODY_FONT, 16)).pack(anchor="w", pady=(6, 0))
        self.count = ctk.CTkLabel(inner, text="60", text_color=theme.PRIMARY, font=(theme.TITLE_FONT, 84, "bold"))
        self.count.pack(pady=4)
        ctk.CTkLabel(inner, text="giây", text_color=theme.MUTED, font=(theme.BODY_FONT, 16)).pack()
        big_button(inner, "Xin bố mẹ thêm giờ", lambda: on_more_time(), "primary").pack(fill="x", pady=(12, 0))
        fit_height(self.win, 480)
        self._tick()

    def _tick(self):
        if not self.win.winfo_exists():
            return
        left = max(0, int(self.seconds_getter()))
        self.count.configure(text=str(left))
        if left <= 0:
            self.close()
            return
        self.win.after(500, self._tick)

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()
