"""Cửa sổ "Xin thêm giờ" và "Em nghĩ trang này bị chặn nhầm" (NT3) + phản hồi của bố mẹ.

Luồng bấm nút (đơn giản, khó bấm nhầm với trẻ):
- Chọn 15/30 phút bằng nút lớn; chọn lý do; ô "viết thêm" CHỈ hiện khi chọn "Lý do khác" (và lúc đó bắt buộc).
- Bấm "Gửi" → nút khóa lại, hiện "Đang gửi…" (gửi ở luồng nền, cửa sổ không đơ, không gửi trùng).
- Gửi được (hoặc đã xếp hàng chờ có mạng) → thay bằng màn hình "Đã gửi" và TỰ ĐÓNG sau 2,5 giây.
- Bị từ chối (ví dụ máy chưa ghép đôi) → báo lỗi màu san hô, mở lại nút để sửa/gửi lại; cửa sổ không tự đóng.
- Đã có yêu cầu thêm giờ đang chờ → không hiện form, chỉ báo "Bố mẹ chưa trả lời" (tránh xin dồn dập).
"""
from __future__ import annotations

import customtkinter as ctk

from .. import theme
from .common import (base_window, big_button, body_label, center, choice_buttons, fit_height, focus_entry, mascot,
                     run_async, title_label)

REASONS = ["Em đang làm dở bài tập", "Em muốn xem nốt video học", "Em đang nói chuyện với ông bà", "Lý do khác"]
OTHER = REASONS[-1]
MINUTE_CHOICES = {"15 phút": 15, "30 phút": 30}
AUTO_CLOSE_MS = 2500


def pending_more_time(requests: list[dict]) -> dict | None:
    """Yêu cầu thêm giờ đang chờ bố mẹ trả lời (nếu có)."""
    return next((r for r in requests if r.get("kind") == "more_time" and r.get("status") == "pending"), None)


class _SendWindow:
    """Phần chung: nút gửi + trạng thái + màn hình "Đã gửi" tự đóng."""

    def _build_send(self, parent, label: str):
        self.send_btn = big_button(parent, label, self._on_send)
        self.send_btn.pack(fill="x")
        self.status = body_label(parent, "", size=14, color=theme.CORAL)
        self.status.pack(anchor="w", pady=(8, 0))
        self.win.bind("<Return>", lambda _e: self._on_send())
        self.win.bind("<Escape>", lambda _e: self.close())

    def _error(self, text: str):
        self.status.configure(text=text, text_color=theme.CORAL_INK)

    def _busy(self, busy: bool, label: str):
        self.sending = busy
        self.send_btn.configure(state="disabled" if busy else "normal", text="Đang gửi…" if busy else label)

    def _done(self, res: dict, label: str, sent_text: str):
        self._busy(False, label)
        if not res.get("ok", "_status" not in res):
            self._error(str(res.get("detail") or "Chưa gửi được, em thử lại nhé."))
            return
        for w in self.win.winfo_children():
            w.destroy()
        box = ctk.CTkFrame(self.win, fg_color=theme.PRIMARY_SOFT, corner_radius=0)
        box.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(box, fg_color=theme.PRIMARY_SOFT)
        inner.place(relx=0.5, rely=0.5, anchor="center")
        mascot(inner, "happy", 88, bg=theme.PRIMARY_SOFT).pack()
        title_label(inner, "Đã gửi cho bố mẹ!", size=24).pack(pady=(10, 4))
        body_label(inner, "Máy đang mất mạng — OGK sẽ tự gửi khi có mạng lại." if res.get("queued") else sent_text,
                   size=15).pack()
        self.win.after(AUTO_CLOSE_MS, self.close)

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()

    def exists(self) -> bool:
        try:
            return bool(self.win.winfo_exists())
        except Exception:
            return False

    def show(self):
        self.win.deiconify()
        self.win.lift()
        self.win.focus_force()


class MoreTimeWindow(_SendWindow):
    LABEL = "Gửi cho bố mẹ"

    def __init__(self, master, send, recent: list[dict]):
        self.send = send
        self.sending = False
        waiting = pending_more_time(recent)
        self.win = base_window(master, "OGK — Xin thêm giờ", 480, 260 if waiting else 330)
        f = ctk.CTkFrame(self.win, fg_color=theme.BG)
        f.pack(fill="both", expand=True, padx=24, pady=18)
        if waiting:
            title_label(f, "Em đã xin thêm giờ rồi.", size=22).pack(anchor="w")
            body_label(f, f"Yêu cầu thêm {waiting.get('minutes', 15)} phút đang chờ bố mẹ trả lời. "
                          "Khi bố mẹ trả lời, OGK sẽ báo em ngay.", size=15).pack(anchor="w", pady=(8, 18))
            big_button(f, "Em biết rồi", self.close).pack(fill="x")
            self.win.bind("<Escape>", lambda _e: self.close())
            fit_height(self.win, 480)
            center(self.win)
            return
        title_label(f, "Em muốn xin thêm bao lâu?").pack(anchor="w")
        self.minutes = choice_buttons(f, list(MINUTE_CHOICES), "15 phút")
        self.minutes.pack(fill="x", pady=(10, 14))
        body_label(f, "Vì sao em cần thêm giờ?").pack(anchor="w", pady=(0, 4))
        self.reason = ctk.CTkOptionMenu(f, values=REASONS, height=44, fg_color=theme.SURFACE, text_color=theme.INK,
                                        button_color=theme.PRIMARY, button_hover_color=theme.PRIMARY_HOVER,
                                        dropdown_font=(theme.BODY_FONT, 15), font=(theme.BODY_FONT, 15),
                                        command=self._reason_changed)
        self.reason.pack(fill="x")
        self.note = ctk.CTkEntry(f, placeholder_text="Em viết lý do của em nhé", height=44,
                                 font=(theme.BODY_FONT, 15))
        self.spacer = ctk.CTkFrame(f, fg_color=theme.BG, height=14)
        self.spacer.pack(fill="x")
        self._build_send(f, self.LABEL)
        fit_height(self.win, 480)
        center(self.win)

    def _reason_changed(self, value: str):
        # Ô viết thêm chỉ cần khi chọn "Lý do khác"
        if value == OTHER:
            self.note.pack(fill="x", pady=(8, 0), before=self.spacer)
            self.note.focus_set()
        else:
            self.note.pack_forget()
        fit_height(self.win, 480)

    def _on_send(self):
        if self.sending:
            return
        reason = self.reason.get()
        if reason == OTHER:
            note = self.note.get().strip()
            if not note:
                self._error("Em viết lý do vào ô phía trên nhé.")
                return
            reason = note
        minutes = MINUTE_CHOICES.get(self.minutes.get(), 15)
        self._error("")
        self._busy(True, self.LABEL)
        run_async(self.win, lambda: self.send(minutes, reason),
                  lambda res: self._done(res, self.LABEL, "Bố mẹ sẽ trả lời em sớm."))


class WrongBlockWindow(_SendWindow):
    LABEL = "Gửi cho bố mẹ"

    def __init__(self, master, send, domain: str = ""):
        self.send = send
        self.sending = False
        self.win = base_window(master, "OGK — Em nghĩ bị chặn nhầm", 480, 360)
        f = ctk.CTkFrame(self.win, fg_color=theme.BG)
        f.pack(fill="both", expand=True, padx=24, pady=18)
        title_label(f, "Em nghĩ trang này bị chặn nhầm?").pack(anchor="w")
        body_label(f, "Tên trang hoặc ứng dụng (ví dụ: olm.vn)").pack(anchor="w", pady=(10, 4))
        self.domain = ctk.CTkEntry(f, height=44, font=(theme.BODY_FONT, 15), placeholder_text="olm.vn")
        if domain:
            self.domain.insert(0, domain)
        self.domain.pack(fill="x")
        body_label(f, "Em cần trang này để làm gì?").pack(anchor="w", pady=(10, 4))
        self.reason = ctk.CTkEntry(f, height=44, placeholder_text="Ví dụ: cô giáo giao bài trên trang này",
                                   font=(theme.BODY_FONT, 15))
        self.reason.pack(fill="x", pady=(0, 14))
        self._build_send(f, self.LABEL)
        fit_height(self.win, 480)
        focus_entry(self.win, self.reason if domain else self.domain)

    def _on_send(self):
        if self.sending:
            return
        domain = self.domain.get().strip()
        if not domain:
            self._error("Em ghi tên trang bị chặn vào ô đầu tiên nhé.")
            return
        self._error("")
        self._busy(True, self.LABEL)
        run_async(self.win, lambda: self.send(domain, self.reason.get().strip()),
                  lambda res: self._done(res, self.LABEL, "Bố mẹ sẽ xem và trả lời em."))


class ResponseWindow:
    """Hiện phản hồi của bố mẹ cho yêu cầu (NT3: mọi yêu cầu đều có phản hồi hiện lại cho trẻ)."""

    def __init__(self, master, approved: bool, message: str, kind: str):
        self.win = base_window(master, "OGK — Bố mẹ đã trả lời", 460, 260)
        f = ctk.CTkFrame(self.win, fg_color=theme.PRIMARY_SOFT if approved else theme.CORAL_SOFT, corner_radius=0)
        f.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(f, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=24, pady=20)
        what = "xin thêm giờ" if kind == "more_time" else "báo chặn nhầm"
        title_label(inner, ("Bố mẹ đã đồng ý" if approved else "Bố mẹ chưa đồng ý") + f" yêu cầu {what} của em.",
                    size=20, wrap=400).pack(anchor="w")
        if message:
            box = ctk.CTkFrame(inner, fg_color=theme.SURFACE, corner_radius=14)
            box.pack(fill="x", pady=14)
            # 460 − 2×24 (lề) − 2×14 (lề hộp) = 384 px: trước đây wraplength 420 nên lời nhắn bị cắt hai đầu
            body_label(box, f"“{message}”", size=17, wrap=370).pack(anchor="w", padx=14, pady=12)
        else:
            ctk.CTkFrame(inner, fg_color="transparent", height=14).pack()
        big_button(inner, "Em biết rồi", self.close).pack(fill="x")
        self.win.bind("<Return>", lambda _e: self.close())
        self.win.bind("<Escape>", lambda _e: self.close())
        fit_height(self.win, 460)

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()
