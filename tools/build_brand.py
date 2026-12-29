"""Vẽ bộ nhận diện OGK: logo con cú hình khiên ôm trái tim, ba tâm trạng của cú, biểu tượng khay và 12 hình đại diện (mục 8.1, NT1).

Vì sao vẽ bằng mã: hình do nhóm tự tạo, không có nhân vật bản quyền, không tải từ mạng (C3), và sửa màu một chỗ
là dashboard, cửa sổ của trẻ, trang chặn web cùng đổi theo.

Kết quả:
- dashboard/src/img/avatars/*.svg, dashboard/src/img/{logo,mascot-*}.svg, dashboard/public/favicon.svg
- assets/brand/*.png, ogk.ico: cho cửa sổ Tray (Tk không đọc được SVG)

Chạy: python tools/build_brand.py   (cần Microsoft Edge để đổi SVG sang PNG; chỉ người phát triển chạy)
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "dashboard" / "src" / "img"
BRAND = ROOT / "assets" / "brand"
INK = "#2A2440"


# ------------------------------------------------------------------ mảnh dùng chung
def svg(body: str, defs: str = "", box: int = 128) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {box} {box}">'
            f"<defs>{defs}</defs>{body}</svg>\n")


def lin(i: str, a: str, b: str) -> str:
    return (f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/>'
            f'<stop offset="1" stop-color="{b}"/></linearGradient>')


def eyes(xl: float, xr: float, y: float, rx: float = 5.4, ry: float = 6.6) -> str:
    out = ""
    for x in (xl, xr):
        out += (f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{INK}"/>'
                f'<circle cx="{x - 1.7}" cy="{y - 2.5}" r="2.1" fill="#fff"/><circle cx="{x + 1.8}" cy="{y + 2.4}" r="1" fill="#fff"/>')
    return out


def blush(xl: float, xr: float, y: float, c: str = "#FF7E8E", o: float = .5) -> str:
    return "".join(f'<ellipse cx="{x}" cy="{y}" rx="6.4" ry="4" fill="{c}" opacity="{o}"/>' for x in (xl, xr))


def muzzle_mouth(y: float, w: float = 7, c: str = INK) -> str:
    """Miệng hình chữ w dưới mũi, kiểu mèo/gấu."""
    return (f'<path d="M64 {y} v3 M64 {y + 3} q-1 5 -{w} 4.4 M64 {y + 3} q1 5 {w} 4.4" fill="none" stroke="{c}" '
            f'stroke-width="2.6" stroke-linecap="round"/>')


def round_avatar(bg: tuple[str, str], body: str, defs: str = "") -> str:
    d = lin("bg", *bg) + '<clipPath id="c"><circle cx="64" cy="64" r="64"/></clipPath>' + defs
    return svg(f'<g clip-path="url(#c)"><rect width="128" height="128" fill="url(#bg)"/>{body}</g>', d)


# ------------------------------------------------------------------ 12 hình đại diện
def cat() -> str:
    ear = '<path d="M31 62 L30 27 Q30 22 35 25 L60 43Z" fill="url(#f)"/><path d="M37 50 L36.5 34 L49 43Z" fill="#FFB3A7"/>'
    b = (f'<ellipse cx="64" cy="132" rx="34" ry="24" fill="url(#f)"/>{ear}<g transform="matrix(-1 0 0 1 128 0)">{ear}</g>'
         '<ellipse cx="64" cy="73" rx="40" ry="35" fill="url(#f)"/>'
         '<g stroke="#D9701F" stroke-width="4.4" stroke-linecap="round"><path d="M64 42v11M54 44l1.5 8M74 44l-1.5 8M26 68l9 1.5M27 78l8-.6M102 68l-9 1.5M101 78l-8-.6"/></g>'
         '<ellipse cx="64" cy="87" rx="18" ry="13" fill="#FFF4E6"/><path d="M59.5 80h9q1.6 0 .4 1.6l-3.4 4q-1.5 1.6-3 0l-3.4-4q-1.2-1.6.4-1.6z" fill="#F0647A"/>'
         + muzzle_mouth(86) + eyes(47, 81, 72) + blush(37, 91, 84))
    return round_avatar(("#FFE9B8", "#FFC978"), b, lin("f", "#FFB057", "#F58A33"))


def dog() -> str:
    b = ('<ellipse cx="64" cy="134" rx="36" ry="26" fill="url(#f)"/><ellipse cx="64" cy="70" rx="38" ry="36" fill="url(#f)"/>'
         '<path d="M64 34.5 C88 34 103 50 101.5 74 C98 84 86 84 79 78 C70 70 68 50 64 34.5Z" fill="#C98A55" opacity=".95"/>'
         '<path d="M37 40 C20 38 12 58 17 80 C19 91 30 93 34 83 C38 72 40 58 45 45Z" fill="url(#e)"/>'
         '<path d="M91 40 C108 38 116 58 111 80 C109 91 98 93 94 83 C90 72 88 58 83 45Z" fill="url(#e)"/>'
         '<ellipse cx="64" cy="86" rx="20" ry="15" fill="#fff"/>'
         '<path d="M58 95 h12 v7 a6 6 0 0 1-12 0z" fill="#F0647A"/><path d="M64 96v7" stroke="#C9405A" stroke-width="1.8" stroke-linecap="round"/>'
         f'<ellipse cx="64" cy="80" rx="7.4" ry="5.4" fill="{INK}"/><ellipse cx="62" cy="78.3" rx="2.4" ry="1.3" fill="#fff" opacity=".75"/>'
         f'<path d="M64 85v6 M64 91q-2 5-10 3.5 M64 91q2 5 10 3.5" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>'
         + eyes(48, 80, 69) + blush(39, 89, 83, o=.38))
    return round_avatar(("#CFEBFF", "#8FCBFF"), b, lin("f", "#FFF6EA", "#F3DEC4") + lin("e", "#A8683A", "#8A4F28"))


def rabbit() -> str:
    ear = '<ellipse cx="47" cy="34" rx="11.5" ry="29" fill="url(#f)" transform="rotate(-9 47 34)"/><ellipse cx="47" cy="37" rx="5.6" ry="20" fill="#FFB6C8" transform="rotate(-9 47 37)"/>'
    b = (f'{ear}<g transform="matrix(-1 0 0 1 128 0)">{ear}</g><ellipse cx="64" cy="136" rx="32" ry="24" fill="url(#f)"/>'
         '<ellipse cx="64" cy="82" rx="37" ry="33" fill="url(#f)"/>'
         '<path d="M60.5 86h7q1.5 0 .4 1.400l-2.7 3.200q-1.2 1.3-2.4 0l-2.7-3.200q-1.1-1.4.4-1.400z" fill="#F0647A"/>'
         '<rect x="59.8" y="97" width="8.4" height="8" rx="2" fill="#fff" stroke="#D8CFE4" stroke-width="1.2"/><path d="M64 97v8" stroke="#D8CFE4" stroke-width="1.2"/>'
         + muzzle_mouth(90.5, 8) + eyes(48, 80, 80) + blush(38, 90, 92, o=.55))
    return round_avatar(("#E9DCFF", "#C3A6FF"), b, lin("f", "#FFFFFF", "#EFE8F8"))


def bear() -> str:
    b = ('<g fill="url(#f)"><circle cx="34" cy="44" r="16"/><circle cx="94" cy="44" r="16"/><ellipse cx="64" cy="136" rx="38" ry="26"/></g>'
         '<circle cx="34" cy="45" r="8.5" fill="#E9B98A"/><circle cx="94" cy="45" r="8.5" fill="#E9B98A"/>'
         '<ellipse cx="64" cy="74" rx="40" ry="36" fill="url(#f)"/><ellipse cx="64" cy="87" rx="18.5" ry="14.5" fill="#F6D9B4"/>'
         f'<ellipse cx="64" cy="80.5" rx="6.6" ry="4.8" fill="{INK}"/><ellipse cx="62.2" cy="79" rx="2.2" ry="1.2" fill="#fff" opacity=".7"/>'
         + muzzle_mouth(85.5) + eyes(47, 81, 71) + blush(36, 92, 85, "#FF6B6B", .42))
    return round_avatar(("#D9F5DC", "#97DBA3"), b, lin("f", "#B67B4C", "#8F5A33"))


def panda() -> str:
    b = (f'<circle cx="33" cy="41" r="16" fill="{INK}"/><circle cx="95" cy="41" r="16" fill="{INK}"/>'
         f'<ellipse cx="64" cy="138" rx="40" ry="28" fill="{INK}"/><ellipse cx="64" cy="74" rx="41" ry="37" fill="url(#f)"/>'
         f'<ellipse cx="46" cy="73" rx="11.5" ry="14" fill="{INK}" transform="rotate(24 46 73)"/><ellipse cx="82" cy="73" rx="11.5" ry="14" fill="{INK}" transform="rotate(-24 82 73)"/>'
         '<g fill="#fff"><circle cx="48" cy="71" r="5.4"/><circle cx="80" cy="71" r="5.4"/></g>'
         f'<g fill="{INK}"><circle cx="48.6" cy="71.6" r="3.6"/><circle cx="79.4" cy="71.6" r="3.6"/></g><g fill="#fff"><circle cx="47.3" cy="70" r="1.3"/><circle cx="78.1" cy="70" r="1.3"/></g>'
         f'<ellipse cx="64" cy="85" rx="5.8" ry="4.2" fill="{INK}"/>' + muzzle_mouth(89, 6.5) + blush(37, 91, 90, o=.45)
         + '<path d="M92 20c10-9 20-6 24-3-3 7-12 13-22 9z" fill="#4DB56A"/><path d="M93 24c8-2 14-4 20-7" stroke="#2F8F4C" stroke-width="2" fill="none" stroke-linecap="round"/>')
    return round_avatar(("#D3F7EE", "#83DCC8"), b, lin("f", "#FFFFFF", "#E8EBF3"))


def fox() -> str:
    ear = f'<path d="M27 66 L23 24 Q23 18 29 22 L60 46Z" fill="url(#f)"/><path d="M23.3 27 Q23 18 29 22 L37 28.2 Q31 33 25 40Z" fill="{INK}"/><path d="M34 52 L31.5 38 L47 48Z" fill="#FFD9C2"/>'
    b = (f'<ellipse cx="64" cy="138" rx="32" ry="24" fill="url(#f)"/><path d="M64 112 L46 128 H82Z" fill="#fff"/>{ear}<g transform="matrix(-1 0 0 1 128 0)">{ear}</g>'
         '<path d="M64 40 C90 40 108 54 108 71 C108 86 84 108 64 108 C44 108 20 86 20 71 C20 54 38 40 64 40Z" fill="url(#f)"/>'
         '<path d="M20.5 73 C26 68 48 66 56 80 C60 87 62 90 64 90 C66 90 68 87 72 80 C80 66 102 68 107.5 73 C105 88 83 108 64 108 C45 108 23 88 20.5 73Z" fill="#FFF7F0"/>'
         f'<ellipse cx="64" cy="92" rx="6.4" ry="4.9" fill="{INK}"/><ellipse cx="62.2" cy="90.5" rx="2" ry="1.1" fill="#fff" opacity=".75"/>'
         f'<path d="M57.5 99.500q6.5 5 13 0" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>' + eyes(46, 82, 73) + blush(35, 93, 85, o=.5))
    return round_avatar(("#FFE1EC", "#FFAFC9"), b, lin("f", "#FF8A47", "#EE5F25"))


def lion() -> str:
    mane = "".join(f'<circle cx="64" cy="26" r="15.5" transform="rotate({a} 64 70)"/>' for a in range(0, 360, 30))
    b = (f'<g fill="url(#m)">{mane}<circle cx="64" cy="70" r="44"/></g><circle cx="37" cy="45" r="9.5" fill="#FFC95C"/><circle cx="91" cy="45" r="9.5" fill="#FFC95C"/>'
         '<circle cx="37" cy="46" r="5" fill="#F09A55"/><circle cx="91" cy="46" r="5" fill="#F09A55"/>'
         '<ellipse cx="64" cy="73" rx="34" ry="31.5" fill="url(#f)"/><ellipse cx="64" cy="85" rx="16.5" ry="12" fill="#FFF3D9"/>'
         '<path d="M58.5 77.500h11q1.9 0 .5 1.900l-4.1 4.500q-1.9 1.9-3.8 0l-4.1-4.500q-1.4-1.9.5-1.900z" fill="#8A4422"/>'
         + muzzle_mouth(84, 7) + eyes(49, 79, 69) + blush(40, 88, 81, o=.42))
    return round_avatar(("#CDEBFF", "#7FC4F8"), b, lin("f", "#FFDC80", "#FFC14D") + lin("m", "#E07B2E", "#B9531C"))


def penguin() -> str:
    b = ('<ellipse cx="64" cy="84" rx="42" ry="52" fill="url(#f)"/><path d="M59 33 q-5 -13 6 -15 q-2 6 6 8 q-6 1 -5 8z" fill="#2B3A67"/>'
         '<path d="M64 62 C57 46 30 48 30 72 C30 84 34 90 36 96 C36 116 48 134 64 134 C80 134 92 116 92 96 C94 90 98 84 98 72 C98 48 71 46 64 62Z" fill="#fff"/>'
         '<path d="M54 82 Q64 73 74 82 Q71 92 64 93 Q57 92 54 82Z" fill="#FFB02E"/><path d="M54.5 82.5 Q64 87 73.5 82.5" stroke="#D97F0B" stroke-width="2" fill="none" stroke-linecap="round"/>'
         + eyes(46, 82, 72) + blush(39, 89, 85, o=.5)
         + '<path d="M29 105 Q64 119 99 105 L99 114 Q64 128 29 114Z" fill="#F0506E"/><path d="M80 116 l11 -2.5 2 20 -11 1z" fill="#D93A5A"/>')
    return round_avatar(("#DDF3FF", "#A5D8FF"), b, lin("f", "#43568F", "#2B3A67"))


def sun() -> str:
    rays = "".join(f'<path d="M64 6 q9 9 0 24 q-9 -15 0 -24z" transform="rotate({a} 64 64)"/>' for a in range(0, 360, 30))
    b = (f'<g fill="#FFB020">{rays}</g><circle cx="64" cy="64" r="36" fill="url(#f)"/><ellipse cx="52" cy="42" rx="12" ry="5" fill="#fff" opacity=".45" transform="rotate(-24 52 42)"/>'
         + eyes(51, 77, 62) + blush(43, 85, 73, "#FF6F61", .5)
         + f'<path d="M55 72 q9 12 18 0z" fill="{INK}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/><path d="M59.5 77 q4.5 -2.6 9 0 q-4.5 4 -9 0z" fill="#FF7E8E"/>')
    return round_avatar(("#A9DDFF", "#5FB4F8"), b, lin("f", "#FFE371", "#FFC02E"))


def star() -> str:
    b = ('<g fill="#fff" opacity=".85"><circle cx="24" cy="34" r="2"/><circle cx="104" cy="28" r="2.6"/><circle cx="108" cy="92" r="1.8"/><circle cx="20" cy="88" r="2.4"/><circle cx="34" cy="108" r="1.6"/></g>'
         '<path d="M64 21 L76.5 47.5 L105.5 51.5 L84.5 71.8 L89.5 100.5 L64 86.8 L38.5 100.5 L43.5 71.8 L22.5 51.5 L51.5 47.500Z" fill="url(#f)" stroke="url(#f)" stroke-width="13" stroke-linejoin="round"/>'
         '<path d="M57 34 L49.5 48 L36 51" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" opacity=".55"/>'
         + eyes(53, 75, 62) + blush(44, 84, 72, "#FF6F61", .5) + f'<path d="M57.5 71.5 q6.5 7 13 0" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
    return round_avatar(("#7B6CF6", "#4B3BC9"), b, lin("f", "#FFE680", "#FFBE3D"))


def moon() -> str:
    def spark(x, y, k):
        return f'<path d="M0 -7 Q1.2 -1.2 7 0 Q1.2 1.2 0 7 Q-1.2 1.2 -7 0 Q-1.2 -1.2 0 -7Z" fill="#FFE9A8" transform="translate({x} {y}) scale({k})"/>'
    b = (spark(98, 36, 1.1) + spark(106, 66, .7) + spark(110, 94, .7) + spark(24, 26, .7)
         + '<path d="M74 20 C46 14 20 36 20 66 C20 94 44 113 70 109 C84 107 95 99 101 88 C84 94 66 84 62 68 C57 50 62 30 74 20Z" fill="url(#f)"/>'
         f'<g fill="none" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"><path d="M31 63 q4.5 4.5 9 0M49 66 q4 4.5 8.5 0.500M38 77 q5.5 5 10 1"/></g>'
         + blush(31, 58, 74, "#FF7E8E", .5)
         + '<path d="M25 47 C28 26 50 8 78 17 C75 24 68 31 66 38 C50 36 36 40 25 47Z" fill="#7B6CF6"/><path d="M22.5 49 Q42 35 66 38" stroke="#fff" stroke-width="7" stroke-linecap="round" fill="none"/><circle cx="80" cy="17.5" r="7" fill="#fff"/>')
    return round_avatar(("#3E4C9A", "#1E2760"), b, lin("f", "#FFF3C4", "#FFD66B"))


def cloud() -> str:
    arcs = "".join(f'<path d="M{64 - r} 84 a{r} {r} 0 0 1 {2 * r} 0" stroke="{c}"/>' for r, c in ((50, "#FF6B81"), (43, "#FFB02E"), (36, "#FFE066"), (29, "#4CC38A")))
    b = (f'<g fill="none" stroke-width="7.2">{arcs}</g>'
         '<path d="M36 104 a19 19 0 0 1 -1 -38 a29 29 0 0 1 54 -4 a21 21 0 0 1 4 42z" fill="url(#f)"/><path d="M44 58 q7 -12 20 -12" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"/>'
         + eyes(53, 77, 76) + blush(44, 86, 86, o=.5) + f'<path d="M58.5 85 q6.5 7 13 0" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
    return round_avatar(("#C9E9FF", "#86C6FF"), b, lin("f", "#FFFFFF", "#DCEBFA"))


AVATARS = {"cat": cat, "dog": dog, "rabbit": rabbit, "bear": bear, "panda": panda, "fox": fox, "lion": lion,
           "penguin": penguin, "sun": sun, "moon": moon, "star": star, "cloud": cloud}

# ------------------------------------------------------------------ logo và nhân vật: cú hình khiên (theo mẫu nhóm vẽ)
BODY = "M64 15 C52 15 43 4 29.5 4 C20 4 15 12 15 24 V58 C16 86 37 112 64 124 C91 112 112 86 113 58 V24 C113 12 108 4 98.5 4 C85 4 76 15 64 15Z"
NAVY = "#0F172A"
TEAL = ("#0EA5E9", "#0D9488", "#0F766E")  # màu gốc của logo: xanh trời → xanh ngọc → xanh ngọc đậm


def _pupils(dx: float = 0, dy: float = 0) -> str:
    out = ""
    for x in (46.4, 81.6):
        x, y = x + dx, 45.5 + dy
        out += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{NAVY}"/><circle cx="{x + 3.2:.1f}" cy="{y - 3.4:.1f}" r="3.1" fill="#fff"/>'
                f'<circle cx="{x - 3.2:.1f}" cy="{y + 3.9:.1f}" r="1.5" fill="#fff"/>')
    return out


def owl(mood: str = "happy", colors: tuple[str, str, str] = TEAL, wing: str = "#45C9B0") -> str:
    """Con cú canh giữ ôm trái tim, thân hình chiếc khiên. happy là logo chính; sleep và oops chỉ đổi mắt."""
    a, b, c = colors
    defs = (f'<linearGradient id="o" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/><stop offset=".55" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient>'
            + lin("k", "#FDC92F", "#F99B16") + lin("v", "#FFFFFF", "#E2FBF5") + '<linearGradient id="h" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FB7185"/><stop offset="1" stop-color="#F43F5E"/></linearGradient>')
    out = (f'<path d="{BODY}" fill="url(#o)"/><path d="M39 16.5 Q64 32 88.5 17.500 Q64 26.500 39 16.500Z" fill="#fff" opacity=".35"/>'
           f'<g fill="none" stroke="{wing}" stroke-width="3.4" stroke-linecap="round"><path d="M18.800 58.500 C26 64 31 77 32 91"/><path d="M109.200 58.500 C102 64 97 77 96 91"/></g>'
           '<path d="M33 71 Q64 66 95 71 C93 91 80 107 64 114.500 C48 107 35 91 33 71Z" fill="url(#v)"/>'
           '<path d="M64 101.500 C57 96 51.700 91.500 51.700 86 C51.700 82 54.600 79.700 58 79.700 C60.600 79.700 62.900 81 64 83 C65.100 81 67.400 79.700 70 79.700 C73.400 79.700 76.300 82 76.300 86 C76.300 91.500 71 96 64 101.500Z" fill="url(#h)"/>')
    if mood == "sleep":
        out += (f'<circle cx="45.2" cy="45.5" r="18.3" fill="{b}"/><circle cx="82.8" cy="45.5" r="18.3" fill="{b}"/><g fill="#fff" opacity=".2"><circle cx="45.2" cy="45.5" r="18.3"/><circle cx="82.8" cy="45.5" r="18.3"/></g>'
                '<g fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"><path d="M35.500 46 Q45.200 55 55 46"/><path d="M73 46 Q82.800 55 92.500 46"/></g>')
    else:
        out += '<circle cx="45.2" cy="45.5" r="18.3" fill="#fff"/><circle cx="82.8" cy="45.5" r="18.3" fill="#fff"/>' + (_pupils() if mood == "happy" else _pupils(0, -5))
    out += '<path d="M64 52.600 C68.500 52.600 71 56.500 71 60 C71 64 66.500 69.800 64 69.800 C61.500 69.800 57 64 57 60 C57 56.500 59.500 52.600 64 52.600Z" fill="url(#k)"/>'
    if mood == "sleep":
        out += '<g fill="none" stroke="#38BDF8" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><path d="M117 20h8.500l-8.500 10.500h8.500M113.500 3h6l-6 7.500h6"/></g>'
    elif mood == "oops":
        out += '<path d="M118 14 q8 11.500 0 16 q-8 -4.500 0 -16z" fill="#7DD3FC"/>'
    return svg(re.sub(r"(\d\.\d)00\b", r"\1", out), defs)


def logo() -> str:
    return owl()


def mascot(mood: str) -> str:
    return owl(mood)


# Biểu tượng khay: cùng con cú, đổi màu thân theo trạng thái (STATE_COLORS trong tray_app.py)
TRAY = {"normal": (TEAL, "#45C9B0"), "yellow": (("#FFD24A", "#F5A40C", "#D97F06"), "#FFE59A"), "red": (("#FF7A8A", "#E3203F", "#B80F2C"), "#FFB3BD"),
        "grey": (("#B4C0C5", "#83949A", "#66777D"), "#D3DCDF")}


# ------------------------------------------------------------------ đổi SVG sang PNG
def find_edge() -> Path | None:
    for base in (r"C:\Program Files (x86)", r"C:\Program Files"):
        exe = Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"
        if exe.exists():
            return exe
    found = shutil.which("msedge")
    return Path(found) if found else None


def rasterize(items: list[tuple[str, int, Path]]) -> None:
    """Chụp từng SVG trên nền trong suốt bằng Edge không giao diện, cùng một trang để chỉ mở Edge một lần."""
    from PIL import Image

    edge = find_edge()
    if edge is None:
        raise SystemExit("Cần Microsoft Edge để đổi SVG sang PNG.")
    big = 512
    with tempfile.TemporaryDirectory(prefix="ogk_brand_", ignore_cleanup_errors=True) as tmp:
        t = Path(tmp)
        cells = []
        for i, (code, _s, _p) in enumerate(items):
            (t / f"{i}.svg").write_text(code, encoding="utf-8")
            cells.append(f'<img src="{i}.svg" width="{big}" height="{big}" style="display:block">')
        (t / "p.html").write_text(f'<body style="margin:0;width:{big}px">{"".join(cells)}</body>', encoding="utf-8")
        subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", f"--user-data-dir={t / 'u'}",
                        "--default-background-color=00000000", f"--window-size={big},{big * len(items)}", "--allow-file-access-from-files",
                        "--force-device-scale-factor=1", f"--screenshot={t / 'o.png'}", (t / "p.html").as_uri()], check=True, capture_output=True, timeout=120)
        # Edge có thể trả về trước khi ghi xong ảnh: chờ tới khi kích thước tệp đứng yên (tối đa 30 giây)
        last = -1
        for _ in range(150):
            size = (t / "o.png").stat().st_size if (t / "o.png").exists() else 0
            if size and size == last:
                break
            last = size
            time.sleep(0.2)
        sheet = Image.open(t / "o.png").convert("RGBA")
        for i, (_c, size, path) in enumerate(items):
            path.parent.mkdir(parents=True, exist_ok=True)
            sheet.crop((0, i * big, big, (i + 1) * big)).resize((size, size), Image.LANCZOS).save(path, optimize=True)


def main() -> None:
    from PIL import Image
    (WEB / "avatars").mkdir(parents=True, exist_ok=True)
    for name, fn in AVATARS.items():
        (WEB / "avatars" / f"{name}.svg").write_text(fn(), encoding="utf-8", newline="\n")
    (WEB / "logo.svg").write_text(logo(), encoding="utf-8", newline="\n")
    (ROOT / "dashboard" / "public" / "favicon.svg").write_text(logo(), encoding="utf-8", newline="\n")
    moods = ("happy", "sleep", "oops")
    for m in moods:
        (WEB / f"mascot-{m}.svg").write_text(mascot(m), encoding="utf-8", newline="\n")
    rasterize([(mascot(m), 256, BRAND / f"mascot_{m}.png") for m in moods]
              + [(owl("happy", c, w), 128, BRAND / f"tray_{n}.png") for n, (c, w) in TRAY.items()] + [(logo(), 256, BRAND / "logo.png")])
    Image.open(BRAND / "logo.png").save(BRAND / "ogk.ico", sizes=[(s, s) for s in (16, 20, 24, 32, 48, 64, 128, 256)])
    print(f"Đã vẽ {len(AVATARS)} hình đại diện, logo, nhân vật và biểu tượng khay.")


if __name__ == "__main__":
    main()
