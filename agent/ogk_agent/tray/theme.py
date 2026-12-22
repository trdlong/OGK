"""Màu, phông chữ dùng chung cho các cửa sổ Tray (cùng hệ thống thiết kế với dashboard — mục 8.1).

Phông Nunito/Be Vietnam Pro được nạp RIÊNG cho tiến trình (FR_PRIVATE) từ assets/fonts trong repo,
không cài vào hệ thống, không tải từ mạng (C3).
"""
from __future__ import annotations

import ctypes
from pathlib import Path

# Cùng bảng màu với dashboard (dashboard/src/styles/tokens.css, QĐ21): nền xám nhạt, thẻ trắng, xanh dương
# chủ đạo, nút phụ xám trung tính. Cửa sổ Tray chỉ có giao diện sáng (customtkinter vẽ màu cố định).
BG = "#F0F2F5"
SURFACE = "#FFFFFF"
PRIMARY = "#0866FF"
PRIMARY_HOVER = "#0759DB"
PRIMARY_SOFT = "#E7F0FF"
NEUTRAL = "#E4E6EB"
NEUTRAL_HOVER = "#D8DADF"
SUN = "#F7B928"
SUN_HOVER = "#E0A61F"
SUN_SOFT = "#FFF3D6"
CORAL = "#E41E3F"
CORAL_SOFT = "#FDE7EA"
CORAL_INK = "#C8102E"
GREEN = "#1A7430"
INK = "#050505"
MUTED = "#65676B"

ASSETS = Path(__file__).resolve().parents[3] / "assets"
FONT_DIR = ASSETS / "fonts"
BRAND_DIR = ASSETS / "brand"  # logo, nhân vật, biểu tượng khay (vẽ bằng tools/build_brand.py)
TITLE_FONT = "Nunito"
BODY_FONT = "Be Vietnam Pro"
_loaded = False


def load_fonts() -> None:
    """Nạp phông riêng cho tiến trình; nếu lỗi thì Tk tự dùng phông mặc định có dấu (Segoe UI)."""
    global _loaded, TITLE_FONT, BODY_FONT
    if _loaded:
        return
    FR_PRIVATE = 0x10
    ok = 0
    for f in ("Nunito-Variable.ttf", "BeVietnamPro-Regular.ttf", "BeVietnamPro-SemiBold.ttf", "BeVietnamPro-Bold.ttf"):
        p = FONT_DIR / f
        if p.exists():
            try:
                ok += ctypes.windll.gdi32.AddFontResourceExW(str(p), FR_PRIVATE, 0)
            except (OSError, AttributeError):
                pass
    if ok == 0:
        TITLE_FONT = BODY_FONT = "Segoe UI"
    _loaded = True


def brand_image(name: str):
    """Ảnh trong assets/brand dạng RGBA, hoặc None nếu thiếu/hỏng tệp.

    Vì sao không ném lỗi: thiếu một tấm hình không được làm Tray sập, vì mất biểu tượng khay là agent phải tự dừng (F5.9).
    """
    from PIL import Image
    try:
        with Image.open(BRAND_DIR / name) as img:
            return img.convert("RGBA")
    except (OSError, ValueError):
        return None


def set_window_icon(win) -> None:
    """Đặt logo OGK cho thanh tiêu đề và thanh tác vụ (mặc định là biểu tượng của thư viện customtkinter)."""
    ico = BRAND_DIR / "ogk.ico"

    def apply() -> None:
        try:
            if win.winfo_exists():
                win.iconbitmap(str(ico))
        except Exception:  # noqa: BLE001 — chỉ là trang trí, lỗi thì giữ biểu tượng mặc định
            pass

    if ico.exists():
        win.after(300, apply)  # customtkinter tự đặt biểu tượng của nó sau 200 ms, nên phải đặt sau đó


def fmt_minutes(seconds: int | None) -> str:
    if seconds is None:
        return "—"
    m = max(0, int(seconds)) // 60
    if m >= 60:
        return f"{m // 60} giờ" + (f" {m % 60} phút" if m % 60 else "")
    return f"{m} phút"
