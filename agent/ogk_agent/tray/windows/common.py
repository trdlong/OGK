"""Thành phần dùng chung cho cửa sổ của trẻ: khung cửa sổ, nút lớn (≥ 44px), hình minh họa tự vẽ."""
from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from .. import theme


def base_window(master, title: str, width: int = 460, height: int = 360) -> ctk.CTkToplevel:
    win = ctk.CTkToplevel(master)
    win.title(title)
    win.configure(fg_color=theme.CREAM)
    win.geometry(f"{width}x{height}")
    win.resizable(False, False)
    win.attributes("-topmost", True)
    win.after(50, win.lift)
    return win


def title_label(parent, text: str, color: str = theme.TEAL, size: int = 24):
    return ctk.CTkLabel(parent, text=text, text_color=color, font=(theme.TITLE_FONT, size, "bold"),
                        wraplength=420, justify="left")


def body_label(parent, text: str, size: int = 16, color: str = theme.INK):
    return ctk.CTkLabel(parent, text=text, text_color=color, font=(theme.BODY_FONT, size), wraplength=420,
                        justify="left")


def big_button(parent, text: str, command, kind: str = "primary"):
    colors = {"primary": (theme.TEAL, "#0B4A4E", "#FFFFFF"), "sun": (theme.SUN, "#E0AE2E", theme.INK),
              "ghost": (theme.SURFACE, theme.TEAL_SOFT, theme.TEAL)}[kind]
    return ctk.CTkButton(parent, text=text, command=command, height=48, corner_radius=14,
                         fg_color=colors[0], hover_color=colors[1], text_color=colors[2],
                         border_width=2 if kind == "ghost" else 0, border_color=theme.TEAL,
                         font=(theme.BODY_FONT, 16, "bold"))


def choice_buttons(parent, values: list[str], initial: str, command=None) -> ctk.CTkSegmentedButton:
    """Nhóm nút chọn một (dạng viên thuốc, cao 44px) thay cho nút tròn radio nhỏ khó bấm với trẻ."""
    seg = ctk.CTkSegmentedButton(parent, values=values, height=44, corner_radius=14, command=command,
                                 font=(theme.BODY_FONT, 16, "bold"), fg_color=theme.TEAL_SOFT,
                                 # nút đang chọn màu vàng + chữ mực: tương phản tốt mà chỉ cần một màu chữ
                                 selected_color=theme.SUN, selected_hover_color="#E0AE2E",
                                 unselected_color=theme.SURFACE, unselected_hover_color=theme.TEAL_SOFT,
                                 text_color=theme.INK)
    seg.set(initial)
    return seg


def run_async(win, fn, on_done, poll_ms: int = 100) -> None:
    """Chạy fn() ở luồng nền (gọi agent có thể mất vài giây) rồi gọi on_done(kết quả) trên luồng Tk.

    Vì sao: gọi thẳng trên luồng giao diện làm cửa sổ "đơ" trong lúc chờ và trẻ bấm gửi nhiều lần.
    Tk không an toàn đa luồng nên luồng nền chỉ ghi kết quả; luồng Tk tự hỏi lại bằng after().
    """
    import threading
    box: dict = {}

    def work():
        try:
            box["res"] = fn()
        except Exception as exc:  # noqa: BLE001 — mọi lỗi đều phải báo lại cho trẻ, không để cửa sổ treo
            box["res"] = {"ok": False, "detail": str(exc)}

    def check():
        if not win.winfo_exists():
            return
        if "res" in box:
            on_done(box["res"])
        else:
            win.after(poll_ms, check)

    threading.Thread(target=work, daemon=True, name="tray-send").start()
    win.after(poll_ms, check)


def mascot(parent, mood: str = "happy", size: int = 96, bg: str = theme.CREAM) -> tk.Canvas:
    """Mặt trời tròn tự vẽ (không dùng ảnh tải về, không nhân vật có bản quyền)."""
    c = tk.Canvas(parent, width=size, height=size, bg=bg, highlightthickness=0)
    s = size / 96
    color = {"happy": theme.SUN, "sleep": "#F2D27A", "oops": "#F4B89F"}.get(mood, theme.SUN)
    c.create_oval(10 * s, 10 * s, 86 * s, 86 * s, fill=color, outline="")
    if mood == "sleep":
        c.create_line(30 * s, 42 * s, 42 * s, 42 * s, width=3 * s, fill=theme.INK, capstyle="round")
        c.create_line(54 * s, 42 * s, 66 * s, 42 * s, width=3 * s, fill=theme.INK, capstyle="round")
        c.create_text(76 * s, 18 * s, text="z", font=(theme.TITLE_FONT, int(14 * s), "bold"), fill=theme.TEAL)
    else:
        c.create_oval(32 * s, 36 * s, 40 * s, 44 * s, fill=theme.INK, outline="")
        c.create_oval(56 * s, 36 * s, 64 * s, 44 * s, fill=theme.INK, outline="")
    if mood == "oops":
        c.create_oval(42 * s, 58 * s, 54 * s, 68 * s, outline=theme.INK, width=3 * s)
    else:
        c.create_arc(32 * s, 44 * s, 64 * s, 70 * s, start=200, extent=140, style="arc", width=3 * s,
                     outline=theme.INK)
    return c
