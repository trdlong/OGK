"""Cửa sổ "Xin thêm giờ" và "Em nghĩ trang này bị chặn nhầm" (NT3) + trạng thái phản hồi của bố mẹ."""
from __future__ import annotations

import customtkinter as ctk

from .. import theme
from .common import base_window, big_button, body_label, title_label

REASONS = ["Em đang làm dở bài tập", "Em muốn xem nốt video học", "Em đang nói chuyện với ông bà", "Lý do khác"]
STATUS_TEXT = {"pending": "Đang chờ bố mẹ trả lời", "approved": "Bố mẹ đã đồng ý", "rejected": "Bố mẹ chưa đồng ý"}


class MoreTimeWindow:
    def __init__(self, master, send, recent: list[dict]):
        self.send = send
        self.win = base_window(master, "OGK — Xin thêm giờ", 480, 520)
        f = ctk.CTkFrame(self.win, fg_color=theme.CREAM)
        f.pack(fill="both", expand=True, padx=24, pady=18)
        title_label(f, "Em muốn xin thêm bao lâu?").pack(anchor="w")
        self.minutes = ctk.IntVar(value=15)
        row = ctk.CTkFrame(f, fg_color=theme.CREAM)
        row.pack(fill="x", pady=(10, 6))
        for m in (15, 30):
            ctk.CTkRadioButton(row, text=f"{m} phút", variable=self.minutes, value=m, fg_color=theme.TEAL,
                               font=(theme.BODY_FONT, 16), text_color=theme.INK).pack(side="left", padx=(0, 24), pady=8)
        body_label(f, "Vì sao em cần thêm giờ?").pack(anchor="w", pady=(8, 4))
        self.reason = ctk.CTkOptionMenu(f, values=REASONS, height=44, fg_color=theme.SURFACE, text_color=theme.INK,
                                        button_color=theme.TEAL, font=(theme.BODY_FONT, 15))
        self.reason.pack(fill="x")
        self.note = ctk.CTkEntry(f, placeholder_text="Em có thể viết thêm (không bắt buộc)", height=44,
                                 font=(theme.BODY_FONT, 15))
        self.note.pack(fill="x", pady=(8, 12))
        big_button(f, "Gửi cho bố mẹ", self._send).pack(fill="x")
        self.status = body_label(f, "", size=14, color=theme.GREEN)
        self.status.pack(anchor="w", pady=(8, 4))
        if recent:
            body_label(f, "Yêu cầu gần đây:", size=14, color=theme.MUTED).pack(anchor="w", pady=(6, 2))
            for r in recent[:3]:
                txt = STATUS_TEXT.get(r.get("status"), "")
                if r.get("response_message"):
                    txt += f" — “{r['response_message']}”"
                body_label(f, "• " + txt, size=13).pack(anchor="w")

    def _send(self):
        reason = self.reason.get()
        if self.note.get().strip():
            reason = f"{reason}: {self.note.get().strip()}"
        res = self.send(self.minutes.get(), reason)
        if res.get("queued"):
            self.status.configure(text="Máy đang mất mạng. OGK sẽ gửi khi có mạng lại nhé.")
        else:
            self.status.configure(text="Đã gửi! Bố mẹ sẽ trả lời em sớm.")
        self.win.after(2500, self.close)

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()


class WrongBlockWindow:
    def __init__(self, master, send, domain: str = ""):
        self.send = send
        self.win = base_window(master, "OGK — Em nghĩ bị chặn nhầm", 480, 380)
        f = ctk.CTkFrame(self.win, fg_color=theme.CREAM)
        f.pack(fill="both", expand=True, padx=24, pady=18)
        title_label(f, "Em nghĩ trang này bị chặn nhầm?").pack(anchor="w")
        body_label(f, "Tên trang (ví dụ: olm.vn)").pack(anchor="w", pady=(10, 4))
        self.domain = ctk.CTkEntry(f, height=44, font=(theme.BODY_FONT, 15))
        self.domain.insert(0, domain)
        self.domain.pack(fill="x")
        body_label(f, "Em cần trang này để làm gì?").pack(anchor="w", pady=(10, 4))
        self.reason = ctk.CTkEntry(f, height=44, placeholder_text="Ví dụ: cô giáo giao bài trên trang này",
                                   font=(theme.BODY_FONT, 15))
        self.reason.pack(fill="x", pady=(0, 12))
        big_button(f, "Gửi cho bố mẹ", self._send).pack(fill="x")
        self.status = body_label(f, "", size=14, color=theme.GREEN)
        self.status.pack(anchor="w", pady=8)

    def _send(self):
        res = self.send(self.domain.get().strip(), self.reason.get().strip())
        self.status.configure(text="Máy đang mất mạng, OGK sẽ gửi sau nhé." if res.get("queued")
                              else "Đã gửi! Bố mẹ sẽ xem và trả lời em.")
        self.win.after(2500, self.close)

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()


class ResponseWindow:
    """Hiện phản hồi của bố mẹ cho yêu cầu (NT3: mọi yêu cầu đều có phản hồi hiện lại cho trẻ)."""

    def __init__(self, master, approved: bool, message: str, kind: str):
        self.win = base_window(master, "OGK — Bố mẹ đã trả lời", 460, 300)
        f = ctk.CTkFrame(self.win, fg_color=theme.TEAL_SOFT if approved else theme.CORAL_SOFT, corner_radius=0)
        f.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(f, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=24, pady=20)
        what = "xin thêm giờ" if kind == "more_time" else "báo chặn nhầm"
        title_label(inner, ("Bố mẹ đã đồng ý" if approved else "Bố mẹ chưa đồng ý") + f" yêu cầu {what} của em.",
                    size=20).pack(anchor="w")
        if message:
            box = ctk.CTkFrame(inner, fg_color=theme.SURFACE, corner_radius=14)
            box.pack(fill="x", pady=14)
            body_label(box, f"“{message}”", size=17).pack(anchor="w", padx=14, pady=12)
        big_button(inner, "Em biết rồi", self.close).pack(fill="x")

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()
