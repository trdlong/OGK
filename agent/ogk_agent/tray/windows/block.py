"""Cửa sổ giải thích khi chặn ứng dụng/trang web (F2.2, NT4): cái gì bị chặn, vì sao, ai đặt luật.

Không im lặng, không giả lỗi mạng. Có nút "Em nghĩ bị chặn nhầm" gửi yêu cầu tới bố mẹ (NT3).

Trang web chỉ có MỘT cửa sổ. Một trang được phép như trang đặt vé có thể gắn kèm Facebook, Reddit, LINE…, trình duyệt gọi
cả chục trang đó trong một giây; mỗi trang một cửa sổ thì che kín màn hình mà em không hề mở chúng (lỗi 24/12/2026).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import customtkinter as ctk

from .. import theme
from .common import base_window, big_button, body_label, fit_height, mascot, title_label

TOGETHER_SEC = 5.0  # các trang bị chặn trong 5 giây kể từ trang đầu tiên là do cùng một lần mở trang


@dataclass(frozen=True)
class Blocked:
    """Các trang đang ghi trên cửa sổ. chosen: trang do chính bố mẹ đặt chặn, không phải chặn theo nhóm."""
    sites: dict[str, str] = field(default_factory=dict)
    since: float = 0.0
    chosen: bool = False


def merge_site(now: Blocked, site: str, reason: str, ts: float, chosen: bool = False) -> Blocked:
    """Trang bố mẹ đặt chặn luôn đứng một mình: đó có thể là chính trang em đang mở, gộp vào "trang gắn kèm" là báo sai.
    Trang chặn theo nhóm và bị chặn cùng lúc thì gộp; cách xa thì là lần mở khác, chỉ hiện trang mới."""
    if site in now.sites or (now.chosen and not chosen):
        return now  # trình duyệt tự gọi lại trang gắn kèm: giữ nguyên cửa sổ
    if not chosen and now.sites and abs(ts - now.since) <= TOGETHER_SEC:
        return Blocked({**now.sites, site: reason}, now.since)
    return Blocked({site: reason}, ts, chosen)


def site_texts(sites: dict[str, str], chosen: bool = False) -> tuple[str, str, str, str]:
    """(tiêu đề, dòng tên trang, lý do, câu gợi ý) của cửa sổ chặn trang web."""
    reasons = " ".join(dict.fromkeys(r or "Bố mẹ đã đặt luật cho mục này." for r in sites.values()))
    if chosen:
        return ("Trang này đang tạm nghỉ.", "Trang: " + next(iter(sites)), reasons,
                "Nếu trang vẫn còn trên màn hình thì đó là phần đã tải từ trước, em bấm tiếp sẽ không được.")
    if len(sites) == 1:
        return ("Trang này đang tạm nghỉ.", "Trang: " + next(iter(sites)), reasons,
                "Nếu em nghĩ bị chặn nhầm, em có thể nói với bố mẹ.")
    return ("Mấy trang này đang tạm nghỉ.", "Trang: " + ", ".join(sites), reasons,
            "Thường là do trang em đang mở có gắn kèm chúng. Trang em đang mở vẫn dùng được.")


class BlockWindow:
    def __init__(self, master, kind: str, subject: str, reason: str, on_wrong_block, ts: float = 0.0,
                 chosen: bool = False):
        self.on_wrong_block = on_wrong_block
        self.win = base_window(master, "OGK — Đang tạm nghỉ", 480, 380)
        self.frame = None
        self.blocked = Blocked()
        if kind == "blocked_app":
            self._build("Ứng dụng này đang tạm nghỉ.", "Ứng dụng: " + subject,
                        reason or "Bố mẹ đã đặt luật cho mục này.",
                        "Nếu em nghĩ bị chặn nhầm, em có thể nói với bố mẹ.", subject)
        else:
            self.add_site(subject, reason, ts, chosen)

    def add_site(self, site: str, reason: str, ts: float, chosen: bool = False) -> None:
        blocked = merge_site(self.blocked, site, reason, ts, chosen)
        if blocked != self.blocked:
            self.blocked = blocked
            # Nhiều trang thì để em tự ghi tên trang muốn xin mở
            self._build(*site_texts(blocked.sites, blocked.chosen), site if len(blocked.sites) == 1 else "")
        self.win.lift()

    def _build(self, title: str, what_text: str, reason: str, hint: str, wrong_subject: str) -> None:
        if self.frame is not None:
            self.frame.destroy()
        self.frame = frame = ctk.CTkFrame(self.win, fg_color=theme.BG)
        frame.pack(fill="both", expand=True, padx=24, pady=20)
        top = ctk.CTkFrame(frame, fg_color=theme.BG)
        top.pack(fill="x")
        mascot(top, "sleep", 72).pack(side="left")
        title_label(top, title, size=22, wrap=340).pack(side="left", padx=12)
        what = ctk.CTkFrame(frame, fg_color=theme.SURFACE, corner_radius=14)
        what.pack(fill="x", pady=(14, 8))
        body_label(what, what_text, size=16, wrap=390).pack(anchor="w", padx=14, pady=(10, 2))
        body_label(what, reason, size=15, color=theme.MUTED, wrap=390).pack(anchor="w", padx=14, pady=(0, 10))
        body_label(frame, hint, size=14, color=theme.MUTED).pack(anchor="w", pady=(4, 12))
        row = ctk.CTkFrame(frame, fg_color=theme.BG)
        row.pack(fill="x")
        big_button(row, "Em hiểu rồi", self.close).pack(side="left", expand=True, fill="x", padx=(0, 8))
        big_button(row, "Em nghĩ bị chặn nhầm", lambda: (self.close(), self.on_wrong_block(wrong_subject)),
                   "ghost").pack(side="left", expand=True, fill="x")
        fit_height(self.win, 480)

    def is_open(self) -> bool:
        """Em bấm dấu trừ cũng như đã đọc xong: lần chặn sau phải mở cửa sổ mới, không ghi vào cửa sổ đang ẩn."""
        return bool(self.win.winfo_exists()) and self.win.state() != "iconic"

    def close(self):
        if self.win.winfo_exists():
            self.win.destroy()
