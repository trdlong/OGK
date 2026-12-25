"""Cửa sổ "Giới thiệu OGK" và ghép đôi lần đầu.

"Giới thiệu" tóm tắt bằng lời cho học sinh tiểu học (NT1): OGK ghi gì và KHÔNG ghi gì. Trang web đầy đủ
"Ứng dụng này ghi nhận gì về em" mở từ menu khay.
"""
from __future__ import annotations

import customtkinter as ctk

from .. import theme
from .common import base_window, big_button, body_label, fit_height, focus_entry, mascot, run_async, title_label


class AboutWindow:
    def __init__(self, master, open_privacy_page):
        self.win = base_window(master, "OGK — Bạn đồng hành của em", 520, 520)
        f = ctk.CTkFrame(self.win, fg_color=theme.BG)
        f.pack(fill="both", expand=True, padx=24, pady=18)
        top = ctk.CTkFrame(f, fg_color=theme.BG)
        top.pack(fill="x")
        mascot(top, "happy", 72).pack(side="left")
        title_label(top, "OGK giúp em dùng máy tính hợp lý.", size=20).pack(side="left", padx=12)
        cols = ctk.CTkFrame(f, fg_color=theme.BG)
        cols.pack(fill="x", pady=12)
        yes = ctk.CTkFrame(cols, fg_color=theme.PRIMARY_SOFT, corner_radius=14)
        yes.pack(side="left", fill="both", expand=True, padx=(0, 6))
        no = ctk.CTkFrame(cols, fg_color=theme.CORAL_SOFT, corner_radius=14)
        no.pack(side="left", fill="both", expand=True, padx=(6, 0))
        body_label(yes, "OGK có ghi", size=16).pack(anchor="w", padx=12, pady=(10, 4))
        for t in ("Tên ứng dụng em mở", "Tên trang web (như olm.vn)", "Em dùng bao lâu, lúc nào"):
            body_label(yes, "✓ " + t, size=14).pack(anchor="w", padx=12, pady=2)
        body_label(no, "OGK không ghi", size=16).pack(anchor="w", padx=12, pady=(10, 4))
        for t in ("Tin nhắn của em", "Chữ em gõ", "Hình màn hình", "Trang cụ thể em xem"):
            body_label(no, "✗ " + t, size=14).pack(anchor="w", padx=12, pady=2)
        body_label(f, "Em luôn thấy biểu tượng OGK ở góc màn hình. Em xem được cùng báo cáo với bố mẹ "
                      "và có thể xin thêm giờ bất cứ lúc nào.", size=14, wrap=460).pack(anchor="w", pady=(4, 12))
        big_button(f, "Xem thêm trên trang của em", open_privacy_page, "ghost").pack(fill="x", pady=(0, 8))
        big_button(f, "Đóng", self.close).pack(fill="x")
        fit_height(self.win, 520)

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()


class PairWindow:
    """Nhập mã ghép đôi 8 ký tự (chỉ hiện khi máy CHƯA ghép đôi)."""

    def __init__(self, master, do_pair):
        self.do_pair = do_pair
        self.win = base_window(master, "OGK — Ghép đôi với bố mẹ", 460, 320)
        f = ctk.CTkFrame(self.win, fg_color=theme.BG)
        f.pack(fill="both", expand=True, padx=24, pady=18)
        title_label(f, "Nhập mã ghép đôi", size=22).pack(anchor="w")
        body_label(f, "Bố mẹ tạo mã 8 ký tự trên trang quản lý OGK (mục Trẻ và thiết bị).", size=14).pack(
            anchor="w", pady=(4, 10))
        self.code = ctk.CTkEntry(f, height=52, font=(theme.TITLE_FONT, 26, "bold"), justify="center")
        self.code.pack(fill="x")
        body_label(f, "Ví dụ: ABCD-2345 (chữ thường hay có dấu gạch đều được)", size=13,
                   color=theme.MUTED).pack(anchor="w", pady=(4, 0))
        focus_entry(self.win, self.code)
        self.msg = body_label(f, "", size=14, color=theme.CORAL)
        self.msg.pack(anchor="w", pady=6)
        self.btn = big_button(f, "Ghép đôi", self._pair)
        self.btn.pack(fill="x")
        self.win.bind("<Return>", lambda _e: self._pair())
        self.busy = False
        fit_height(self.win, 460)

    def _pair(self):
        code = self.code.get().strip().replace(" ", "").replace("-", "").upper()
        if self.busy:
            return
        if len(code) != 8:
            self.msg.configure(text="Mã gồm đúng 8 ký tự, em xem lại nhé.", text_color=theme.CORAL_INK)
            return
        self.busy = True
        self.btn.configure(state="disabled", text="Đang ghép đôi…")
        self.msg.configure(text="")
        run_async(self.win, lambda: self.do_pair(code), self._paired)

    def _paired(self, res):
        ok, msg = res if isinstance(res, tuple) else (False, str(res.get("detail", "Chưa ghép đôi được.")))
        self.busy = False
        self.btn.configure(state="normal", text="Ghép đôi")
        self.msg.configure(text=msg, text_color=theme.GREEN if ok else theme.CORAL_INK)
        if ok:
            self.btn.configure(state="disabled")
            self.win.after(1500, self.close)

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()
