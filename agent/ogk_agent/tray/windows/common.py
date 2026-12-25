"""Thành phần dùng chung cho cửa sổ của trẻ: khung cửa sổ, nút lớn (≥ 44px), hình minh họa tự vẽ."""
from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from .. import theme


def base_window(master, title: str, width: int = 460, height: int = 360) -> ctk.CTkToplevel:
    win = ctk.CTkToplevel(master)
    win.title(title)
    win.configure(fg_color=theme.BG)
    win.geometry(f"{width}x{height}")
    win.resizable(False, False)
    win.attributes("-topmost", True)
    win.after(50, win.lift)
    theme.set_window_icon(win)
    return win


def fit_height(win: ctk.CTkToplevel, width: int, min_height: int = 0) -> None:
    """Đặt chiều cao cửa sổ vừa đúng nội dung (trước đây cố định → thừa một khoảng trống lớn ở đáy).

    winfo_reqheight trả về điểm ảnh thật, còn geometry() của customtkinter nhận đơn vị trước khi nhân hệ số DPI
    → chia lại cho hệ số để cửa sổ không cao quá trên màn hình 125–150%.
    """
    win.update_idletasks()
    try:
        scale = ctk.ScalingTracker.get_window_scaling(win)
    except Exception:
        scale = 1.0
    h = max(min_height, int(win.winfo_reqheight() / (scale or 1.0)) + 2)
    win.geometry(f"{width}x{h}")


def focus_entry(win: ctk.CTkToplevel, entry: ctk.CTkEntry) -> None:
    """Đặt sẵn con trỏ vào ô nhập để em gõ được ngay, không phải bấm chuột vào ô trước.

    Gọi focus_set() lúc dựng cửa sổ là chưa đủ: Windows kích hoạt cửa sổ SAU đó và trao bàn phím cho khung cửa sổ,
    chữ em gõ không vào đâu cả. Vì vậy mỗi khi chính khung cửa sổ nhận bàn phím thì chuyển tiếp cho ô nhập.
    """
    win.bind("<FocusIn>", lambda e: entry.focus_set() if e.widget is win else None, add="+")
    entry.focus_set()


def center(win: ctk.CTkToplevel) -> None:
    """Đưa cửa sổ ra giữa màn hình (trước đây Windows tự đặt, form xin giờ nằm lệch một góc trên màn khóa)."""
    win.update_idletasks()
    x = (win.winfo_screenwidth() - win.winfo_width()) // 2
    y = (win.winfo_screenheight() - win.winfo_height()) // 2
    win.geometry(f"+{max(0, x)}+{max(0, y)}")


def title_label(parent, text: str, color: str = theme.PRIMARY, size: int = 24, wrap: int = 410,
                justify: str = "left"):
    # wrap phải NHỎ hơn bề rộng thật của khung chứa, nếu không chữ bị cắt mất hai đầu thay vì xuống dòng
    return ctk.CTkLabel(parent, text=text, text_color=color, font=(theme.TITLE_FONT, size, "bold"),
                        wraplength=wrap, justify=justify)


def body_label(parent, text: str, size: int = 16, color: str = theme.INK, wrap: int = 410, justify: str = "left"):
    return ctk.CTkLabel(parent, text=text, text_color=color, font=(theme.BODY_FONT, size), wraplength=wrap,
                        justify=justify)


def big_button(parent, text: str, command, kind: str = "primary"):
    # "ghost" = nút phụ nền xám trung tính, chữ mực (cùng kiểu nút phụ của dashboard, QĐ21)
    colors = {"primary": (theme.PRIMARY, theme.PRIMARY_HOVER, "#FFFFFF"), "sun": (theme.SUN, theme.SUN_HOVER, theme.INK),
              "ghost": (theme.NEUTRAL, theme.NEUTRAL_HOVER, theme.INK)}[kind]
    return ctk.CTkButton(parent, text=text, command=command, height=48, corner_radius=10,
                         fg_color=colors[0], hover_color=colors[1], text_color=colors[2],
                         border_width=0, font=(theme.BODY_FONT, 16, "bold"))


def choice_buttons(parent, values: list[str], initial: str, command=None) -> ctk.CTkSegmentedButton:
    """Nhóm nút chọn một (dạng viên thuốc, cao 44px) thay cho nút tròn radio nhỏ khó bấm với trẻ."""
    seg = ctk.CTkSegmentedButton(parent, values=values, height=44, corner_radius=10, command=command,
                                 font=(theme.BODY_FONT, 16, "bold"), fg_color=theme.PRIMARY_SOFT,
                                 # nút đang chọn màu vàng + chữ mực: tương phản tốt mà chỉ cần một màu chữ
                                 selected_color=theme.SUN, selected_hover_color=theme.SUN_HOVER,
                                 unselected_color=theme.SURFACE, unselected_hover_color=theme.PRIMARY_SOFT,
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


def mascot(parent, mood: str = "happy", size: int = 96, bg: str = theme.BG):
    """Con cú OGK (happy | sleep | oops). Thiếu tệp hình thì vẽ mặt tròn đơn giản thay thế."""
    img = theme.brand_image(f"mascot_{mood}.png") or theme.brand_image("mascot_happy.png")
    if img is None:
        return _plain_face(parent, mood, size, bg)
    return ctk.CTkLabel(parent, text="", fg_color=bg, image=ctk.CTkImage(light_image=img, size=(size, size)))


def _plain_face(parent, mood: str, size: int, bg: str) -> tk.Canvas:
    c = tk.Canvas(parent, width=size, height=size, bg=bg, highlightthickness=0)
    s = size / 96
    color = {"happy": theme.SUN, "sleep": "#F2D27A", "oops": "#F4B89F"}.get(mood, theme.SUN)
    c.create_oval(10 * s, 10 * s, 86 * s, 86 * s, fill=color, outline="")
    if mood == "sleep":
        c.create_line(30 * s, 42 * s, 42 * s, 42 * s, width=3 * s, fill=theme.INK, capstyle="round")
        c.create_line(54 * s, 42 * s, 66 * s, 42 * s, width=3 * s, fill=theme.INK, capstyle="round")
        c.create_text(76 * s, 18 * s, text="z", font=(theme.TITLE_FONT, int(14 * s), "bold"), fill=theme.PRIMARY)
    else:
        c.create_oval(32 * s, 36 * s, 40 * s, 44 * s, fill=theme.INK, outline="")
        c.create_oval(56 * s, 36 * s, 64 * s, 44 * s, fill=theme.INK, outline="")
    if mood == "oops":
        c.create_oval(42 * s, 58 * s, 54 * s, 68 * s, outline=theme.INK, width=3 * s)
    else:
        c.create_arc(32 * s, 44 * s, 64 * s, 70 * s, start=200, extent=140, style="arc", width=3 * s,
                     outline=theme.INK)
    return c
