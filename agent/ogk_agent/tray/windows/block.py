"""Cửa sổ giải thích khi chặn ứng dụng/trang web (F2.2, NT4): cái gì bị chặn, vì sao, ai đặt luật.

Không im lặng, không giả lỗi mạng. Có nút "Em nghĩ bị chặn nhầm" gửi yêu cầu tới bố mẹ (NT3).
"""
from __future__ import annotations

import customtkinter as ctk

from .. import theme
from .common import base_window, big_button, body_label, fit_height, mascot, title_label


class BlockWindow:
    def __init__(self, master, kind: str, subject: str, reason: str, on_wrong_block):
        is_app = kind == "blocked_app"
        self.win = base_window(master, "OGK — Đang tạm nghỉ", 480, 380)
        frame = ctk.CTkFrame(self.win, fg_color=theme.BG)
        frame.pack(fill="both", expand=True, padx=24, pady=20)
        top = ctk.CTkFrame(frame, fg_color=theme.BG)
        top.pack(fill="x")
        mascot(top, "sleep", 72).pack(side="left")
        title_label(top, "Ứng dụng này đang tạm nghỉ." if is_app else "Trang này đang tạm nghỉ.", size=22).pack(
            side="left", padx=12)
        what = ctk.CTkFrame(frame, fg_color=theme.SURFACE, corner_radius=14)
        what.pack(fill="x", pady=(14, 8))
        body_label(what, ("Ứng dụng: " if is_app else "Trang: ") + subject, size=16, wrap=390).pack(
            anchor="w", padx=14, pady=(10, 2))
        body_label(what, reason or "Bố mẹ đã đặt luật cho mục này.", size=15, color=theme.MUTED, wrap=390).pack(
            anchor="w", padx=14, pady=(0, 10))
        body_label(frame, "Nếu em nghĩ bị chặn nhầm, em có thể nói với bố mẹ.", size=14, color=theme.MUTED).pack(
            anchor="w", pady=(4, 12))
        row = ctk.CTkFrame(frame, fg_color=theme.BG)
        row.pack(fill="x")
        big_button(row, "Em hiểu rồi", self.close).pack(side="left", expand=True, fill="x", padx=(0, 8))
        big_button(row, "Em nghĩ bị chặn nhầm", lambda: (self.close(), on_wrong_block(subject)), "ghost").pack(
            side="left", expand=True, fill="x")
        fit_height(self.win, 480)

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()
