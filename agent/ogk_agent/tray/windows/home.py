"""Cửa sổ "Màn hình của em" — trang chính của trẻ trên máy (NT1, NT2, NT3, NT5, F1.1).

Một chỗ để trẻ luôn thấy: còn bao nhiêu thời gian hôm nay, máy đang ở trạng thái nào và vì sao, ai đặt luật,
máy có đang kết nối với bố mẹ không, các yêu cầu đã gửi và câu trả lời của bố mẹ, cùng các nút "Xin thêm giờ",
"Em nghĩ trang này bị chặn nhầm" và đường tới các trang minh bạch. Cập nhật mỗi giây từ trạng thái agent.

Chế độ dev (demo trên một máy): tự mở ở mép phải màn hình, có nhãn "giả lập máy của trẻ", để đặt cạnh dashboard
của bố mẹ khi trình bày. Máy thật: mở từ menu khay ("Mở màn hình của em") hoặc nhấp vào biểu tượng.
Chỉ hiển thị dữ liệu agent vốn có (bộ đếm giờ, luật, yêu cầu) — không đọc nội dung gì trên máy (C1).
"""
from __future__ import annotations

import time

import customtkinter as ctk

from .. import theme
from .common import big_button, body_label, mascot, title_label

STATE_STYLE = {  # trạng thái → (màu nền thẻ, màu chữ, tâm trạng mặt trời)
    "active": (theme.PRIMARY_SOFT, theme.PRIMARY, "happy"),
    "grace": (theme.SUN_SOFT, "#8A5A00", "oops"),
    "locked": (theme.CORAL_SOFT, theme.CORAL_INK, "sleep"),
    "paused": (theme.NEUTRAL, theme.MUTED, "happy"),
    "unpaired": (theme.NEUTRAL, theme.MUTED, "happy"),
    "offline": (theme.NEUTRAL, theme.MUTED, "happy"),
}
REQ_KIND = {"more_time": "Xin thêm {m} phút", "wrong_block": "Báo chặn nhầm {s}"}
REQ_STATUS = {"pending": ("Đang chờ bố mẹ", theme.MUTED), "approved": ("Bố mẹ đồng ý", theme.GREEN),
              "rejected": ("Bố mẹ chưa đồng ý", theme.CORAL_INK)}
WIDTH, HEIGHT = 440, 720


class ChildHomeWindow:
    def __init__(self, master, *, demo: bool, on_more_time, on_wrong_block, on_web, on_pair=None):
        self.win = ctk.CTkToplevel(master)
        theme.set_window_icon(self.win)
        self.win.title("OGK — Màn hình của em" + (" (giả lập máy của trẻ)" if demo else ""))
        self.win.configure(fg_color=theme.BG)
        self.win.resizable(False, False)
        x = max(0, self.win.winfo_screenwidth() - WIDTH - 32)
        self.win.geometry(f"{WIDTH}x{HEIGHT}+{x}+40")
        # Đóng = ẩn (mở lại từ menu khay); không phải thoát OGK
        self.win.protocol("WM_DELETE_WINDOW", self.hide)
        self._mood = None
        self._req_sig = None

        if demo:
            banner = ctk.CTkFrame(self.win, fg_color=theme.SUN_SOFT, corner_radius=0)
            banner.pack(fill="x")
            ctk.CTkLabel(banner, text="GIẢ LẬP MÀN HÌNH MÁY CỦA TRẺ — chế độ demo trên một máy",
                         text_color=theme.INK, font=(theme.BODY_FONT, 12, "bold")).pack(padx=12, pady=6)

        body = ctk.CTkFrame(self.win, fg_color=theme.BG)
        body.pack(fill="both", expand=True, padx=20, pady=(12, 14))

        head = ctk.CTkFrame(body, fg_color=theme.BG)
        head.pack(fill="x")
        self.mascot_holder = ctk.CTkFrame(head, fg_color=theme.BG, width=72, height=72)
        self.mascot_holder.pack(side="left")
        names = ctk.CTkFrame(head, fg_color=theme.BG)
        names.pack(side="left", padx=12, fill="x", expand=True)
        title_label(names, "Chào em!", size=24).pack(anchor="w")
        self.conn = body_label(names, "", size=13, color=theme.MUTED)
        self.conn.pack(anchor="w")

        # Thẻ trạng thái: thời gian còn lại + lý do
        self.card = ctk.CTkFrame(body, fg_color=theme.PRIMARY_SOFT, corner_radius=20)
        self.card.pack(fill="x", pady=(12, 10))
        self.state_lbl = ctk.CTkLabel(self.card, text="", font=(theme.BODY_FONT, 14, "bold"), text_color=theme.PRIMARY)
        self.state_lbl.pack(anchor="w", padx=18, pady=(14, 0))
        self.big = ctk.CTkLabel(self.card, text="", font=(theme.TITLE_FONT, 34, "bold"), text_color=theme.INK)
        self.big.pack(anchor="w", padx=18)
        self.sub = ctk.CTkLabel(self.card, text="", font=(theme.BODY_FONT, 13), text_color=theme.INK,
                                wraplength=WIDTH - 80, justify="left")
        self.sub.pack(anchor="w", padx=18)
        self.bar = ctk.CTkProgressBar(self.card, height=12, corner_radius=6, fg_color=theme.SURFACE,
                                      progress_color=theme.PRIMARY)
        self.bar.pack(fill="x", padx=18, pady=(8, 4))
        self.owner = ctk.CTkLabel(self.card, text="", font=(theme.BODY_FONT, 12), text_color=theme.MUTED)
        self.owner.pack(anchor="w", padx=18, pady=(0, 12))

        # Khu nút: ẩn/hiện theo trạng thái trong _update_actions (chưa ghép đôi → ẩn hết; bố mẹ tạm tắt → ẩn
        # "Xin thêm giờ"; đang có yêu cầu chờ → nút đổi thành "Đang chờ bố mẹ trả lời" và không bấm được)
        self.actions = ctk.CTkFrame(body, fg_color=theme.BG)
        self.actions.pack(fill="x")
        self.more_btn = big_button(self.actions, "Xin bố mẹ thêm giờ", on_more_time, "sun")
        self.more_btn.configure(text_color_disabled=theme.MUTED)
        self.wrong_btn = big_button(self.actions, "Em nghĩ trang này bị chặn nhầm", on_wrong_block, "ghost")
        self.pair_btn = big_button(self.actions, "Nhập mã ghép đôi", on_pair or (lambda: None))
        self.links = ctk.CTkFrame(self.actions, fg_color=theme.BG)
        for text, page in (("Hôm nay em đã dùng gì", "today"), ("Luật của em và ai đã đổi", "rules"),
                           ("OGK ghi nhận gì về em", "privacy")):
            ctk.CTkButton(self.links, text="›  " + text, command=lambda p=page: on_web(p), height=36,
                          corner_radius=10, fg_color="transparent", hover_color=theme.PRIMARY_SOFT,
                          text_color=theme.PRIMARY, anchor="w", font=(theme.BODY_FONT, 14, "bold")).pack(fill="x")
        self.req_title = body_label(self.actions, "Yêu cầu em đã gửi", size=14, color=theme.MUTED)
        self.req_box = ctk.CTkFrame(self.actions, fg_color=theme.SURFACE, corner_radius=14)
        self._actions_sig = None

    # ---------- hiển thị ----------
    def hide(self) -> None:
        self.win.withdraw()

    def show(self) -> None:
        self.win.deiconify()
        self.win.lift()

    def close(self) -> None:
        if self.exists():
            self.win.destroy()

    def exists(self) -> bool:
        try:
            return bool(self.win.winfo_exists())
        except Exception:
            return False

    def _set_mascot(self, mood: str) -> None:
        if mood == self._mood:
            return
        self._mood = mood
        for w in self.mascot_holder.winfo_children():
            w.destroy()
        mascot(self.mascot_holder, mood, 72, bg=theme.BG).pack()

    def update(self, s: dict) -> None:
        """Vẽ lại theo trạng thái agent (gọi mỗi giây từ TrayApp.poll)."""
        state = s.get("state", "offline")
        bg, fg, mood = STATE_STYLE.get(state, STATE_STYLE["active"])
        self._set_mascot(mood)
        self.card.configure(fg_color=bg)
        self.state_lbl.configure(text=s.get("state_text", ""), text_color=fg)
        self.bar.configure(progress_color=fg)

        if state == "offline":
            self.conn.configure(text="Đang chờ OGK khởi động…", text_color=theme.MUTED)
        elif not s.get("paired"):
            self.conn.configure(text="Máy chưa được ghép đôi với bố mẹ", text_color=theme.MUTED)
        elif s.get("online"):
            self.conn.configure(text="● Đã kết nối với bố mẹ", text_color=theme.GREEN)
        else:
            self.conn.configure(text="● Đang mất mạng — luật vẫn áp dụng như cũ", text_color=theme.CORAL_INK)

        quota_sec = int(s.get("quota_min") or 0) * 60
        remaining = s.get("remaining_sec")
        if not s.get("paired"):
            self.big.configure(text="Chưa kết nối")
            self.sub.configure(text="Nhờ bố mẹ tạo mã ghép đôi trên trang của bố mẹ rồi nhập vào cửa sổ OGK.")
            self._bar(None)
        elif state == "locked":
            self.big.configure(text="Máy đang nghỉ")
            self.sub.configure(text=" ".join(t for t in (s.get("reason_text"), s.get("unlock_text")) if t)
                               or "Em có thể xin bố mẹ thêm giờ.")
            self._bar(None)
        elif state == "grace":
            self.big.configure(text=f"{int(s.get('grace_left', 0))} giây")
            self.sub.configure(text="Hết giờ rồi. Em lưu bài lại nhé, máy sắp tạm nghỉ.")
            self._bar(None)
        elif s.get("pause_until"):
            hhmm = time.strftime("%H:%M", time.localtime(s["pause_until"]))
            self.big.configure(text=f"Đến {hhmm}")
            self.sub.configure(text="Bố mẹ đang tạm tắt kiểm soát. Thời gian này không bị tính.")
            self._bar(None)
        elif s.get("reason") == "override":
            # Bản cũ vẫn ghi "Còn lại 0 phút" trong khi máy dùng bình thường: em tưởng OGK hỏng (24/12/2026)
            self.big.configure(text="Không giới hạn")
            self.sub.configure(text=f"Bố mẹ đã mở khóa đến hết hôm nay. Em đã dùng {theme.fmt_minutes(s.get('used_sec'))}.")
            self._bar(None)
        else:
            self.big.configure(text=theme.fmt_minutes(remaining))
            extra = f"Hôm nay em đã dùng {theme.fmt_minutes(s.get('used_sec'))}"
            if quota_sec:
                extra += f" / {theme.fmt_minutes(quota_sec)}"
                bonus = int(remaining or 0) - (quota_sec - int(s.get("used_sec") or 0))
                if bonus >= 60:  # thời gian còn lại gồm cả giờ bố mẹ vừa cho thêm
                    extra += f" (bố mẹ cho thêm {theme.fmt_minutes(bonus)})"
            if s.get("games_remaining_sec") is not None:
                extra += f" · Trò chơi còn {theme.fmt_minutes(s.get('games_remaining_sec'))}"
            self.sub.configure(text="Còn lại hôm nay. " + extra)
            self._bar(min(1.0, (remaining or 0) / quota_sec) if quota_sec else None)
        self.owner.configure(text=f"Luật do {s.get('rule_owner', 'bố mẹ')} đặt · phiên bản {s.get('policy_version', 0)}"
                             if s.get("paired") else "")
        self._update_actions(s)
        self._update_requests(s.get("requests") or [])

    def _update_actions(self, s: dict) -> None:
        paired = bool(s.get("paired")) and s.get("state") != "offline"
        paused = bool(s.get("pause_until")) or s.get("state") == "paused"
        waiting = next((r for r in s.get("requests") or []
                        if r.get("kind") == "more_time" and r.get("status") == "pending"), None)
        sig = (paired, paused, waiting.get("minutes") if waiting else None, s.get("state") == "offline")
        if sig == self._actions_sig:
            return  # chỉ sắp xếp lại khi trạng thái nút thật sự đổi (tránh nháy mỗi giây)
        self._actions_sig = sig
        for w in (self.more_btn, self.wrong_btn, self.pair_btn, self.links, self.req_title, self.req_box):
            w.pack_forget()
        if not paired:
            if s.get("state") != "offline":
                self.pair_btn.pack(fill="x")  # chưa ghép đôi: chỉ còn một việc cần làm
            return
        if not paused:
            if waiting:
                self.more_btn.configure(state="disabled", fg_color=theme.SUN_SOFT,
                                        text=f"Đã xin thêm {waiting.get('minutes', 15)} phút — chờ bố mẹ trả lời")
            else:
                self.more_btn.configure(state="normal", fg_color=theme.SUN, text="Xin bố mẹ thêm giờ")
            self.more_btn.pack(fill="x", pady=(0, 8))
        self.wrong_btn.pack(fill="x", pady=(0, 10))
        self.links.pack(fill="x")
        self.req_title.pack(anchor="w", pady=(10, 4))
        self.req_box.pack(fill="x")

    def _bar(self, value: float | None) -> None:
        """Thanh thời gian còn lại; ẩn khi không có ý nghĩa (đang khóa, ân hạn, tạm tắt, chưa ghép đôi)."""
        if value is None:
            self.bar.pack_forget()
            return
        if not self.bar.winfo_ismapped():
            self.bar.pack(fill="x", padx=18, pady=(8, 4), before=self.owner)
        self.bar.set(value)

    def _update_requests(self, reqs: list[dict]) -> None:
        sig = [(r.get("id"), r.get("status"), r.get("response_message")) for r in reqs[:4]]
        if sig == self._req_sig:
            return  # không vẽ lại khi không đổi (tránh nháy)
        self._req_sig = sig
        for w in self.req_box.winfo_children():
            w.destroy()
        if not reqs:
            body_label(self.req_box, "Chưa có yêu cầu nào.", size=13, color=theme.MUTED).pack(anchor="w", padx=14,
                                                                                               pady=10)
            return
        for r in reqs[:4]:
            row = ctk.CTkFrame(self.req_box, fg_color=theme.SURFACE)
            row.pack(fill="x", padx=14, pady=(8, 0))
            what = REQ_KIND.get(r.get("kind"), "Yêu cầu").format(m=r.get("minutes", ""), s=r.get("subject", ""))
            st, color = REQ_STATUS.get(r.get("status"), ("", theme.MUTED))
            # Đặt nhãn trạng thái bên phải trước và cho tiêu đề tự xuống dòng để tên miền dài không đè chữ
            ctk.CTkLabel(row, text=st, font=(theme.BODY_FONT, 12, "bold"), text_color=color).pack(side="right", padx=(8, 0))
            ctk.CTkLabel(row, text=what, font=(theme.BODY_FONT, 13, "bold"), text_color=theme.INK,
                         wraplength=230, justify="left").pack(side="left", anchor="w")
            if r.get("response_message"):
                ctk.CTkLabel(self.req_box, text=f"“{r['response_message']}”", font=(theme.BODY_FONT, 12),
                             text_color=theme.MUTED, wraplength=WIDTH - 90, justify="left").pack(anchor="w", padx=14)
        ctk.CTkFrame(self.req_box, fg_color=theme.SURFACE, height=8).pack()
