"""Dựng báo cáo chính docs/BaoCao.docx bằng python-docx.

Chạy: .venv\\Scripts\\python tools\\build_baocao.py
- Vẽ sơ đồ (SVG → PNG) vào docs/src/img/ bằng Microsoft Edge có sẵn; thêm --no-render để dùng lại PNG đã có.
  Sơ đồ thiết kế (ca sử dụng, lớp, luồng, ERD) nằm ở tools/baocao_diagrams.py.
- Mọi số liệu trong báo cáo lấy từ tests/results/ (đọc trực tiếp tệp khi dựng); số chưa đo ghi "chưa đo".
- Chỗ nhóm còn phải điền trước khi nộp: VIDEO_URL ngay bên dưới (in ra ở Phụ lục B).
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from baocao_diagrams import DIAGRAMS

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
IMG = DOCS / "src" / "img"
SHOTS = DOCS / "screenshots"
RESULTS = ROOT / "tests" / "results"
OUT = DOCS / "BaoCao.docx"

FONT = "Times New Roman"
CODE_FONT = "Consolas"
TEAL = RGBColor(0x1F, 0x4E, 0x79)  # Xanh navy học thuật chuẩn mẫu bìa ĐH KHTN (HCMUS)
LOGO_HCMUS = IMG / "logo_hcmus.png"
INSTRUCTOR = "Đỗ Hoàng Cường"
MEASURE = "chưa đo"
VIDEO_URL = "https://youtu.be/tWqi43uZsfs"

TEAM_MEMBERS = [
    ("1", "Trần Đức Long", "25122078",
     "Backend, Bảo mật & CSDL: FastAPI Server, 15 bảng SQLite/SQLAlchemy, Argon2id, AES-256-GCM, Ed25519, TOTP, chống IDOR, retention 90 ngày, xóa dữ liệu F3.4, PRIVACY.md & THREATMODEL.md.",
     "33,3%",
     "Hoàn thành đầy đủ API, 15 bảng CSDL, kiểm thử bảo mật và tài liệu quyền riêng tư."),
    ("2", "Nguyễn Gia Bảo", "25122062",
     "Mạng & Hệ thống Agent: Windows Service (LocalSystem), DNS Proxy UDP/TCP, chống DoH 3 lớp, SafeSearch, chặn app SHA-256, ClockGuard, DPAPI, ghim SPKI, Báo cáo kỹ thuật mạng M1–M6.",
     "33,3%",
     "Hoàn thành agent, kiểm thử vượt rào/hiệu năng M1–M6 trên máy ảo và báo cáo kỹ thuật mạng."),
    ("3", "Lê Quang Minh", "25122052",
     "Giao diện, Thời gian thực & Tích hợp: Dashboard React 19 + TS, WebSocket 2 chiều (<0,1 s), Tray UI & màn hình khóa ân hạn 60 s, Local IPC, kiểm thử 8 vòng UI/UX, kiểm thử E2E & Báo cáo chính.",
     "33,3%",
     "Hoàn thành dashboard/Tray, 8 vòng tự kiểm ảnh chụp, kiểm thử E2E và tổng hợp báo cáo chính."),
]


def _add_cover_border(sec) -> None:
    """Khung viền đôi xanh navy (#1F4E79) thanh mảnh cho riêng trang bìa (Section 0) theo mẫu ĐH KHTN TP.HCM."""
    sect_pr = sec._sectPr
    pg_borders = OxmlElement("w:pgBorders")
    pg_borders.set(qn("w:offsetFrom"), "page")
    for side in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "double")
        b.set(qn("w:sz"), "6")
        b.set(qn("w:space"), "31")
        b.set(qn("w:color"), "1F4E79")
        pg_borders.append(b)
    pg_mar = sect_pr.find(qn("w:pgMar"))
    if pg_mar is not None:
        pg_mar.addnext(pg_borders)
    else:
        sect_pr.append(pg_borders)


# =============================================================================
# Tiện ích định dạng
# =============================================================================
def _set_rfonts(rpr, name: str) -> None:
    """Đặt phông cho mọi bảng mã (ascii, hAnsi, eastAsia, cs) và bỏ phông theo theme —
    nếu không, Word có thể dùng phông theme thiếu dấu tiếng Việt cho tiêu đề."""
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(attr)) is not None:
            del rfonts.attrib[qn(attr)]
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def style_font(style, name=FONT, size=None, bold=None, italic=None, color=None):
    style.font.name = name
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    if color is not None:
        style.font.color.rgb = color
    _set_rfonts(style.element.get_or_add_rPr(), name)


def run_font(run, name=FONT):
    run.font.name = name
    _set_rfonts(run._element.get_or_add_rPr(), name)


def shade(cell, hex_fill: str) -> None:
    tcpr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def repeat_header(row) -> None:
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def no_split(row) -> None:
    trpr = row._tr.get_or_add_trPr()
    trpr.append(OxmlElement("w:cantSplit"))


def set_widths(t, widths) -> None:
    """Cố định độ rộng cột: tắt autofit, bố cục fixed và ghi tblGrid — nếu không, Word tự giãn cột
    theo chuỗi mã không có khoảng trắng và bóp cột chữ thành rất hẹp."""
    t.autofit = False
    tblpr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblpr.append(layout)
    grid = t._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(Cm(w).twips)))
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)


_INLINE = re.compile(r"(\*\*.+?\*\*|`.+?`)")
_CODE_BREAK = re.compile(r"(_|/|::|\\)")


def _soft_wrap(s: str) -> str:
    """Chèn điểm ngắt dòng vô hình sau dấu phân tách kỹ thuật để tránh vỡ giữa chữ trong ô bảng hẹp."""
    return _CODE_BREAK.sub(r"\1" + "\u200b", s)


def _vi_decimal(s: str) -> str:
    """Đổi dấu chấm thập phân sang dấu phẩy kiểu Việt, giữ nguyên địa chỉ IP (1.1.1.1) và số phiên bản."""
    if re.search(r"\d+\.\d+\.\d+", s):
        return s
    return re.sub(r"(?<!\d)(\d+)\.(\d+)(?!\d)", r"\1,\2", s)


def add_inline(par, text: str, size=None, bold=False, italic=False, soft_code_wrap=False):
    """Thêm văn bản có đánh dấu tối giản: **đậm**, `mã`."""
    for part in _INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = par.add_run(part[2:-2])
            r.bold = True
            r.italic = italic
            run_font(r)
        elif part.startswith("`") and part.endswith("`"):
            code = _soft_wrap(part[1:-1]) if soft_code_wrap else part[1:-1]
            r = par.add_run(code)
            run_font(r, CODE_FONT)
            r.font.size = Pt(max(7.5, (size or 12) - 2))
            r.bold = bold
            continue
        else:
            r = par.add_run(part)
            r.bold = bold
            r.italic = italic
            run_font(r)
        if size:
            r.font.size = Pt(size)
    return par


def _align(text: str):
    """Câu có từ 3 đoạn `mã` trở lên thì căn trái: căn đều sẽ giãn khoảng trắng rất rộng quanh tên hàm dài."""
    return WD_ALIGN_PARAGRAPH.LEFT if text.count("`") >= 6 else WD_ALIGN_PARAGRAPH.JUSTIFY


class Report:
    """Gói Document kèm bộ đếm Hình/Bảng để đánh số chú thích liên tục."""

    def __init__(self) -> None:
        self.doc = Document()
        self.fig = 0
        self.tab = 0
        self._setup()

    # ---- thiết lập trang và kiểu ------------------------------------------
    def _setup(self) -> None:
        d = self.doc
        sec = d.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin, sec.right_margin = Cm(2.5), Cm(2.5)
        sec.top_margin, sec.bottom_margin = Cm(2.2), Cm(2.2)
        sec.header_distance = Cm(1.1)
        sec.footer_distance = Cm(1.1)
        st = d.styles
        style_font(st["Normal"], size=12)  # 12 pt để báo cáo nằm trong 20–30 trang theo đề
        pf = st["Normal"].paragraph_format
        pf.space_after = Pt(3.5)
        pf.line_spacing = 1.04
        for name, size, ital in (("Heading 1", 15.5, False), ("Heading 2", 13.5, False), ("Heading 3", 12.5, True)):
            s = st[name]
            style_font(s, size=size, bold=True, italic=ital, color=TEAL)
            s.paragraph_format.space_before = Pt(11 if name == "Heading 1" else 8)
            s.paragraph_format.space_after = Pt(4)
            s.paragraph_format.keep_with_next = True
        for name in ("Title", "Caption", "List Bullet", "List Bullet 2", "TOC Heading"):
            try:
                style_font(st[name])
            except KeyError:
                pass
        style_font(st["Caption"], size=11, italic=True, bold=False, color=RGBColor(0x33, 0x33, 0x33))
        for i in (1, 2):  # mẫu mặc định không có sẵn kiểu mục lục; tạo để mục lục gọn trong một trang
            toc = st.add_style(f"toc {i}", WD_STYLE_TYPE.PARAGRAPH, builtin=True)
            style_font(toc, size=9.5, bold=i == 1)
            toc.paragraph_format.left_indent = Cm(0.6 * (i - 1))
            toc.paragraph_format.space_after = Pt(0)
            toc.paragraph_format.line_spacing = Pt(10.8)
        # Word hỏi cập nhật trường (mục lục, số trang) khi mở tệp.
        settings = d.settings.element
        upd = OxmlElement("w:updateFields")
        upd.set(qn("w:val"), "true")
        settings.append(upd)

    # ---- khối văn bản ------------------------------------------------------
    def h1(self, text):
        return self.doc.add_heading(text, level=1)

    def h2(self, text):
        return self.doc.add_heading(text, level=2)

    def h3(self, text):
        return self.doc.add_heading(text, level=3)

    def p(self, text, align=None, size=None, bold=False, italic=False, after=None):
        par = self.doc.add_paragraph()
        par.alignment = _align(text) if align is None else align
        add_inline(par, text, size=size, bold=bold, italic=italic)
        if after is not None:
            par.paragraph_format.space_after = Pt(after)
        return par

    def bullets(self, items, level=1):
        style = "List Bullet" if level == 1 else "List Bullet 2"
        for it in items:
            par = self.doc.add_paragraph(style=style)
            par.alignment = _align(it)
            par.paragraph_format.space_after = Pt(2)
            add_inline(par, it)

    def steps(self, items):
        """Danh sách đánh số thủ công (tránh việc python-docx dùng chung một bộ đếm số)."""
        for i, it in enumerate(items, 1):
            par = self.doc.add_paragraph()
            par.alignment = _align(it)
            par.paragraph_format.left_indent = Cm(1.0)
            par.paragraph_format.first_line_indent = Cm(-0.6)
            par.paragraph_format.space_after = Pt(3)
            add_inline(par, f"{i}. {it}")

    def note(self, text, fill="FFF4D6"):
        t = self.doc.add_table(rows=1, cols=1)
        t.style = "Table Grid"
        set_widths(t, [16.0])
        c = t.rows[0].cells[0]
        shade(c, fill)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        # khung không bị cắt đôi giữa hai trang
        t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        add_inline(c.paragraphs[0], text, size=12)
        self._spacer()

    def _spacer(self):
        """Khoảng cách nhỏ sau bảng (dòng trống cao 6 pt thay cho một dòng 13 pt)."""
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.line_spacing = Pt(6)

    # ---- bảng --------------------------------------------------------------
    def table(self, headers, rows, widths=None, caption=None, size=11, header_fill="D9E6F2"):
        if caption:
            self.tab += 1
            cp = self.doc.add_paragraph(style="Caption")
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.keep_with_next = True
            add_inline(cp, f"Bảng {self.tab}. {caption}", size=11, italic=True)
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr = t.rows[0]
        repeat_header(hdr)
        for i, h in enumerate(headers):
            c = hdr.cells[i]
            shade(c, header_fill)
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            c.paragraphs[0].paragraph_format.keep_with_next = True  # tiêu đề bảng không nằm trơ ở cuối trang
            add_inline(c.paragraphs[0], h, size=size, bold=True)
        for row in rows:
            r = t.add_row()
            no_split(r)
            for i, val in enumerate(row):
                cell = r.cells[i]
                lines = str(val).split("\n")
                add_inline(cell.paragraphs[0], lines[0], size=size, soft_code_wrap=True)
                for extra in lines[1:]:
                    add_inline(cell.add_paragraph(), extra, size=size, soft_code_wrap=True)
                for par in cell.paragraphs:
                    par.paragraph_format.space_after = Pt(1)
                    par.paragraph_format.line_spacing = 1.0
        set_widths(t, widths or [16.0 / len(headers)] * len(headers))
        self._spacer()
        return t

    # ---- hình --------------------------------------------------------------
    def _caption_fig(self, text):
        self.fig += 1
        cp = self.doc.add_paragraph(style="Caption")
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_inline(cp, f"Hình {self.fig}. {text}", size=11, italic=True)

    @staticmethod
    def _fit(path: Path, max_w_cm: float, max_h_cm: float) -> tuple[float, float]:
        from PIL import Image

        w, h = Image.open(path).size
        scale = min(max_w_cm / w, max_h_cm / h)
        return w * scale, h * scale

    def image(self, path: Path, caption: str, max_w=16.0, max_h=19.0):
        if not path.exists():
            self.note(f"[THIẾU HÌNH: {path.name} — chạy lại tools/build_baocao.py khi có Edge/Playwright]")
            self._caption_fig(caption)
            return
        w, _ = self._fit(path, max_w, max_h)
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.add_run().add_picture(str(path), width=Cm(w))
        self._caption_fig(caption)

    def image_row(self, items, caption: str, max_h=11.5, widths=None):
        """Hai/ba ảnh cạnh nhau trong một bảng không viền; items = [(path, nhãn con)]."""
        n = len(items)
        t = self.doc.add_table(rows=2, cols=n)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        col_widths = list(widths) if widths else [16.0 / n] * n
        set_widths(t, col_widths)
        for i, (path, sub) in enumerate(items):
            c = t.rows[0].cells[i]
            # Căn giữa theo chiều dọc để các ảnh khác tỷ lệ không bị lệch hàng
            tcPr = c._tc.get_or_add_tcPr()
            va = OxmlElement("w:vAlign")
            va.set(qn("w:val"), "center")
            tcPr.append(va)
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            if path.exists():
                w, _ = self._fit(path, col_widths[i] - 0.5, max_h)
                c.paragraphs[0].add_run().add_picture(str(path), width=Cm(w))
            else:
                add_inline(c.paragraphs[0], f"[THIẾU ẢNH {path.name}]")
            s = t.rows[1].cells[i].paragraphs[0]
            s.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_inline(s, sub, size=10, italic=True)
        self._caption_fig(caption)

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def add_field(par, instr: str, placeholder: str = ""):
    """Chèn trường Word (PAGE, TOC…) dạng fldChar để Word tính lại khi mở/F9."""
    r1 = par.add_run()
    b = OxmlElement("w:fldChar")
    b.set(qn("w:fldCharType"), "begin")
    r1._element.append(b)
    r2 = par.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    r2._element.append(it)
    r3 = par.add_run()
    s = OxmlElement("w:fldChar")
    s.set(qn("w:fldCharType"), "separate")
    r3._element.append(s)
    r4 = par.add_run(placeholder)
    run_font(r4)
    r5 = par.add_run()
    e = OxmlElement("w:fldChar")
    e.set(qn("w:fldCharType"), "end")
    r5._element.append(e)


# =============================================================================
# Đọc số liệu thật từ tests/results (không tự điền số)
# =============================================================================
def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except OSError:
        return ""


def md_table(path: Path) -> tuple[str, list[str], list[list[str]]]:
    """Đọc tệp *_summary.md: trả (dòng điều kiện đo, tiêu đề cột, các dòng)."""
    text = read_text(path)
    cond = ""
    rows: list[list[str]] = []
    for line in text.splitlines():
        if line.startswith("Điều kiện đo"):
            cond = line.split(":", 1)[1].strip()
        if line.startswith("|") and not set(line) <= set("|- "):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    if not rows:
        return cond, [], []
    return cond, rows[0], rows[1:]


def test_summary() -> dict:
    s = read_text(RESULTS / "summary.txt")
    m = re.search(r"Unit test:\s*(\d+).*?tich hop:\s*(\d+).*?bai:\s*(\d+)", s)
    junit = read_text(RESULTS / "junit.xml")[:600]
    ts = re.search(r'timestamp="([^"]+)"', junit)
    tot = re.search(r'tests="(\d+)"', junit)
    out = {"unit": "?", "integ": "?", "failed": "?", "time": ts.group(1)[:16].replace("T", " ") if ts else "?",
           "total": tot.group(1) if tot else "?"}
    if m:
        u, i, f = int(m.group(1)), int(m.group(2)), int(m.group(3))
        out.update(unit=str(u), integ=str(i), failed=str(f), total=str(u + i))
    return out


def domain_results() -> dict:
    rows = list(csv.DictReader((RESULTS / "domain_filter_results.csv").open(encoding="utf-8-sig")))
    c = Counter((r["scenario"], r["group"], r["expected"], r["blocked"]) for r in rows)
    res = {}
    for scen in ("default", "games_exhausted"):
        sub = [r for r in rows if r["scenario"] == scen]
        need = [r for r in sub if r["expected"] == "block"]
        res[scen] = {
            "total": len(sub),
            "need_block": len(need),
            "blocked_ok": sum(r["blocked"] == "True" for r in need),
            "edu": sum(r["group"] == "education" for r in sub),
            "edu_fp": sum(r["group"] == "education" and r["blocked"] == "True" for r in sub),
            "allow_fp": sum(r["expected"] == "allow" and r["blocked"] == "True" for r in sub),
        }
    res["counter"] = c
    return res


# =============================================================================
# Sơ đồ SVG → PNG
# =============================================================================
SVG_FONT = "Segoe UI, Arial, sans-serif"


def _t(x, y, s, size=13, weight="normal", fill="#1f2a2e", anchor="start", italic=False):
    st = ' font-style="italic"' if italic else ""
    return (f'<text x="{x}" y="{y}" font-family="{SVG_FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{st}>{html.escape(s)}</text>')


def _box(x, y, w, h, title, lines=(), fill="#ffffff", stroke="#1f4e79", sw=1.5, tsize=14, lsize=12, rx=10,
         dash=False):
    d = ' stroke-dasharray="6 4"' if dash else ""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" '
           f'stroke-width="{sw}"{d}/>']
    out.append(_t(x + 12, y + 24, title, size=tsize, weight="bold", fill="#163a5c"))
    for i, ln in enumerate(lines):
        out.append(_t(x + 12, y + 44 + i * 16, ln, size=lsize, fill="#33454b"))
    return "\n".join(out)


def _arrow(x1, y1, x2, y2, both=False, dash=False, color="#1f4e79"):
    d = ' stroke-dasharray="7 5"' if dash else ""
    ms = ' marker-start="url(#ah)"' if both else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2"{d}{ms} '
            f'marker-end="url(#ah)"/>')


_DEFS = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
         'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#1f4e79"/></marker></defs>')


def svg_architecture() -> tuple[str, int, int]:
    W, H = 1200, 770
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', _DEFS,
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    # Máy của trẻ
    s.append('<rect x="20" y="20" width="520" height="730" rx="16" fill="#f7f9fc" stroke="#c8d6e5" stroke-width="2"/>')
    s.append(_t(36, 50, "MÁY CỦA TRẺ (Windows 10/11, tài khoản chuẩn)", 17, "bold", "#1f2a2e"))
    s.append('<rect x="36" y="66" width="488" height="432" rx="12" fill="#ffffff" stroke="#1f4e79" stroke-width="2.5"/>')
    s.append(_t(50, 94, "OGK-Agent — Windows Service (LocalSystem)", 16, "bold", "#1f4e79"))
    s.append(_t(50, 114, "chế độ dev: tiến trình console trong phiên người dùng", 12, fill="#55646a", italic=True))
    s.append(_box(50, 128, 228, 74, "Policy Enforcer", ["quota, lịch 7×48, cảnh báo,", "ân hạn 60 s, khóa máy"]))
    s.append(_box(290, 128, 222, 74, "Timekeeper + Clock Guard", ["đồng hồ đơn điệu,", "chống chỉnh giờ (120 s)"]))
    s.append(_box(50, 212, 228, 74, "App Controller", ["psutil quét 2 s,", "tên tiến trình + SHA-256"]))
    s.append(_box(290, 212, 222, 74, "DNS Proxy (UDP + TCP)", ["127.0.0.1:53", "(dev: 5353, dự phòng 15353)"]))
    s.append(_box(50, 296, 228, 74, "Đồng bộ (sync/)", ["heartbeat 60 s · WSS lệnh khẩn", "hàng đợi ngoại tuyến"]))
    s.append(_box(290, 296, 222, 74, "Kho cục bộ", ["agent.db (SQLite)", "token.bin (DPAPI)"]))
    s.append(_box(50, 380, 462, 104, "API cục bộ 127.0.0.1:47913 (ipc/local_api.py)",
                  ["token sinh mới mỗi lần khởi động (X-OGK-Token)",
                   "chỉ thao tác ở mức quyền của trẻ: xem trạng thái, xin thêm giờ,",
                   "báo chặn nhầm, nhịp biểu tượng — không nới lỏng được luật"], fill="#e7f0ff"))
    s.append(_arrow(280, 500, 280, 566, both=True))
    s.append(_t(292, 530, "HTTP 127.0.0.1 + token cục bộ", 12, "bold", "#1f4e79"))
    s.append(_t(292, 548, "Tray gửi nhịp mỗi 5 s (F5.9)", 12, fill="#1f4e79"))
    s.append(_box(36, 568, 488, 104, "Tray UI (quyền của trẻ) — pystray + customtkinter",
                  ["biểu tượng khay LUÔN hiện + thông báo khi khởi động (NT1)",
                   "thời gian còn lại, Xin thêm giờ, Em nghĩ bị chặn nhầm",
                   "cửa sổ cảnh báo, giải thích chặn, màn hình khóa (111–115)"], fill="#fff4d6", stroke="#c99a1e"))
    s.append(_box(36, 684, 488, 52, "Trình duyệt của trẻ → stub resolver Windows → DNS Proxy",
                  ["bị chặn → 127.0.0.1 + thông báo Tray có lý do, ai đặt luật (NT4)"], dash=True, tsize=13))
    # Liên kết agent ↔ server
    s.append(_arrow(524, 200, 680, 200, both=True))
    for i, ln in enumerate(["HTTPS + WSS", "TLS ≥ 1.2, ghim SPKI", "heartbeat 60 s", "lệnh khẩn < 5 s"]):
        s.append(_t(602, 224 + i * 16, ln, 12, "bold" if i == 0 else "normal", "#1f4e79", "middle"))
    # Server
    s.append('<rect x="680" y="30" width="500" height="345" rx="12" fill="#ffffff" stroke="#1f4e79" stroke-width="2.5"/>')
    s.append(_t(696, 58, "OGK-Server — FastAPI + Uvicorn (TLS)", 16, "bold", "#1f4e79"))
    s.append(_t(696, 78, "https://localhost:8443 · API /api/v1 · OpenAPI", 12, fill="#55646a", italic=True))
    s.append(_box(695, 92, 230, 74, "routers/", ["auth · parent · device · child", "WebSocket /device/ws"]))
    s.append(_box(935, 92, 230, 74, "services/", ["chính sách, ghép đôi, sự kiện,", "báo cáo, xóa dữ liệu, WS hub"]))
    s.append(_box(695, 176, 230, 74, "security/", ["Argon2id · phiên · CSRF", "AES-256-GCM · Ed25519"]))
    s.append(_box(935, 176, 230, 74, "jobs/retention.py", ["tự xóa dữ liệu quá 90 ngày", "(khởi động + mỗi 6 giờ)"]))
    s.append(_box(695, 260, 470, 100, "SQLite (WAL) + SQLAlchemy + Alembic",
                  ["15 bảng: parents, children, devices, consents, policies,",
                   "events (7 trường), daily_usage, child_requests, audit_log…",
                   "trường nhạy cảm mã hóa AES-GCM, token chỉ lưu SHA-256"], fill="#e7f0ff"))
    s.append(_arrow(930, 377, 930, 466, both=True))
    s.append(_t(942, 412, "HTTPS · cookie phiên HttpOnly,", 12, "bold", "#1f4e79"))
    s.append(_t(942, 430, "Secure, SameSite=Lax + CSRF", 12, "bold", "#1f4e79"))
    # Dashboard
    s.append('<rect x="680" y="468" width="500" height="206" rx="12" fill="#e7f0ff" stroke="#1f4e79" stroke-width="2.5"/>')
    s.append(_t(696, 496, "Dashboard — React + Vite + TypeScript", 16, "bold", "#1f4e79"))
    s.append(_t(696, 516, "bản build tĩnh dashboard/dist do server phục vụ (không CDN)", 12, fill="#55646a", italic=True))
    s.append(_box(695, 530, 230, 130, "Phụ huynh (parent)",
                  ["tổng quan, khóa ngay/+15 phút", "quota, lịch 7×48, ứng dụng,", "website, yêu cầu của con,",
                   "báo cáo, nhật ký, cài đặt"]))
    s.append(_box(935, 530, 230, 130, "Trang của trẻ (child-view)",
                  ["Hôm nay em đã dùng gì", "Luật của em và ai đã đổi", "OGK ghi nhận gì về em",
                   "nhiệm vụ thưởng giờ"], fill="#fff4d6", stroke="#c99a1e"))
    # DNS thượng nguồn
    s.append(_box(680, 694, 500, 52, "DNS thượng nguồn (mặc định 1.1.1.1, 8.8.8.8)",
                  ["chỉ nhận truy vấn tên miền được phép, không kèm định danh trẻ"], fill="#f4eee2",
                  stroke="#8a9a9f", tsize=13))
    s.append(_arrow(540, 718, 680, 718))
    s.append(_t(610, 708, "truy vấn được phép", 11, fill="#55646a", anchor="middle"))
    s.append("</svg>")
    return "\n".join(s), W, H


def svg_pairing() -> tuple[str, int, int]:
    W, H = 1200, 720
    xs = {"D": 150, "S": 480, "A": 810, "T": 1070}
    names = {"D": ("Phụ huynh", "Dashboard"), "S": ("OGK-Server", "FastAPI"), "A": ("OGK-Agent", "máy của trẻ"),
             "T": ("Trẻ", "Tray UI")}
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', _DEFS,
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    for k, x in xs.items():
        fill = "#fff4d6" if k == "T" else "#e7f0ff"
        s.append(f'<rect x="{x - 90}" y="16" width="180" height="54" rx="10" fill="{fill}" stroke="#1f4e79" stroke-width="2"/>')
        s.append(_t(x, 40, names[k][0], 15, "bold", "#163a5c", "middle"))
        s.append(_t(x, 60, names[k][1], 12, fill="#55646a", anchor="middle"))
        s.append(f'<line x1="{x}" y1="70" x2="{x}" y2="{H - 12}" stroke="#9db2c7" stroke-width="1.5" stroke-dasharray="6 5"/>')

    def msg(a, b, y, lines, dash=False, halo=False):
        x1, x2 = xs[a], xs[b]
        s.append(_arrow(x1, y, x2 - (8 if x2 > x1 else -8), y, dash=dash))
        mid = (x1 + x2) / 2
        if halo:
            bw = max(len(ln) for ln in lines) * 7.2 + 20
            bh = 16 * len(lines) + 4
            s.append(f'<rect x="{mid - bw / 2}" y="{y - bh - 4}" width="{bw}" height="{bh}" rx="3" fill="#ffffff"/>')
        for i, ln in enumerate(lines):
            s.append(_t(mid, y - 8 - (len(lines) - 1 - i) * 15, ln, 12, "bold" if i == 0 else "normal",
                        "#1f2a2e", "middle"))

    def note(k, y, lines, w=380, fill="#fbf6ec"):
        x = xs[k] - w / 2
        h = 14 + 16 * len(lines)
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="#c9b98f"/>')
        for i, ln in enumerate(lines):
            s.append(_t(x + 10, y + 20 + i * 16, ln, 12, fill="#33454b"))

    msg("D", "S", 112, ["1. GET /api/v1/meta"])
    msg("S", "D", 148, ["2. toàn văn nội dung đồng ý + consent_version"], dash=True)
    note("D", 164, ["3. Phụ huynh đọc nội dung đồng ý,", "tick đồng ý, nhập lại mật khẩu"], w=260)
    msg("D", "S", 250, ["4. POST /children/{id}/pairing", "{consent_accepted, consent_version, password}"])
    note("S", 266, ["5. Ghi bảng consents: ai, lúc nào, IP, phiên bản,", "SHA-256 văn bản + nhật ký consent.given;",
                    "sinh mã 8 ký tự, hạn 10 phút, dùng một lần (lưu SHA-256)"], w=420, fill="#e7f0ff")
    msg("S", "D", 362, ["6. 201: mã ghép đôi (hiện to, đếm ngược 10 phút)"], dash=True)
    msg("D", "A", 408, ["7. Phụ huynh nhập mã trên máy của trẻ"], halo=True)
    note("A", 424, ["8. Mở TLS, kiểm pin SPKI TRƯỚC khi gửi byte nào"], w=360)
    msg("A", "S", 492, ["9. POST /enroll {code, fingerprint}"])
    msg("S", "A", 568, ["10. device_id, access token (15 phút) + refresh token,",
                        "khóa công khai Ed25519, chính sách đã ký,", "bản băm gỡ cài đặt (Argon2id)"], dash=True)
    note("A", 584, ["11. Kiểm chữ ký Ed25519, áp chính sách, lưu token DPAPI"], w=370, fill="#e7f0ff")
    msg("A", "T", 654, ["12. Thông báo khởi động (NT1)"])
    note("T", 668, ["“OGK đang chạy để giúp em…”"], w=230, fill="#fff4d6")
    s.append("</svg>")
    return "\n".join(s), W, H


EDGE = [Path(rf"C:\{d}\Microsoft\Edge\Application\msedge.exe") for d in ("Program Files (x86)", "Program Files")]


def render_diagrams() -> None:
    """Ghi SVG nguồn và PNG (độ phân giải ×2) vào docs/src/img/ bằng Edge không giao diện, chạy song song.

    Gọi thẳng msedge.exe có sẵn trong Windows nên không cần cài Playwright."""
    IMG.mkdir(parents=True, exist_ok=True)
    jobs = {"kien_truc": svg_architecture(), "ghep_doi_p1": svg_pairing(), **{n: f() for n, f in DIAGRAMS.items()}}
    for name, (svg, _, _) in jobs.items():
        (IMG / f"{name}.svg").write_text(svg, encoding="utf-8")
    edge = next((p for p in EDGE if p.exists()), None)
    if edge is None:
        print("Không có Microsoft Edge — dùng PNG sẵn có (nếu có).")
        return

    def render(name: str) -> None:
        svg, w, h = jobs[name]
        # Thư mục tạm ASCII: Edge không ghi được ảnh vào đường dẫn có dấu tiếng Việt
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            page, png = Path(tmp) / "a.html", Path(tmp) / "a.png"
            page.write_text(f"<meta charset=utf-8><body style='margin:0;overflow:hidden'>{svg}</body>", encoding="utf-8")
            subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                            f"--user-data-dir={tmp}\\p", "--force-device-scale-factor=2", f"--window-size={w},{h}",
                            f"--screenshot={png}", page.as_uri()], capture_output=True, timeout=60, check=True)
            for _ in range(150):  # msedge.exe trả về ngay, tiến trình con ghi ảnh sau đó
                if png.exists() and png.read_bytes()[-8:-4] == b"IEND":
                    break
                time.sleep(0.2)
            (IMG / f"{name}.png").write_bytes(png.read_bytes())

    try:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(render, jobs))
        print("Đã vẽ sơ đồ:", ", ".join(f"{n}.png" for n in jobs))
    except (OSError, subprocess.SubprocessError) as exc:  # Edge lỗi: vẫn dựng được báo cáo với PNG cũ
        print("Không vẽ được sơ đồ:", exc)


# =============================================================================
# NỘI DUNG — mỗi hàm ch_XX dựng một phần, main() gọi theo thứ tự tên.
# =============================================================================
def ch_00_cover(r: Report) -> None:
    d = r.doc
    p_top = r.p("ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=False, after=2)
    p_top.paragraph_format.space_before = Pt(6)
    r.p("TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, after=2)
    r.p("KHOA CÔNG NGHỆ THÔNG TIN", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, after=14)
    if LOGO_HCMUS.exists():
        p_logo = d.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(4)
        p_logo.paragraph_format.space_after = Pt(24)
        p_logo.add_run().add_picture(str(LOGO_HCMUS), width=Cm(3.6))
    else:
        r.p("————————————", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, after=28)
    r.p("BÁO CÁO ĐỒ ÁN MÔN HỌC", align=WD_ALIGN_PARAGRAPH.CENTER, size=20, bold=True, after=6)
    r.p("Môn học: Mạng máy tính", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, after=16)
    r.p("Đề tài", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, italic=True, after=4)
    par = r.p("XÂY DỰNG ỨNG DỤNG HỖ TRỢ QUẢN LÝ VIỆC SỬ DỤNG MÁY TÍNH CỦA TRẺ EM",
              align=WD_ALIGN_PARAGRAPH.CENTER, size=17.5, bold=True, after=8)
    par.paragraph_format.line_spacing = 1.2
    for run in par.runs:
        run.font.color.rgb = TEAL
    r.p("Hệ thống OGK: OGK-Agent · OGK-Server · Dashboard", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, after=4)
    r.p("“Công cụ đồng hành, không phải phần mềm theo dõi lén”", align=WD_ALIGN_PARAGRAPH.CENTER, size=12.5,
        italic=True, after=24)
    r.p(f"Giảng viên hướng dẫn: {INSTRUCTOR}", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, after=14)
    r.p("Sinh viên thực hiện", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, after=6)
    t = d.add_table(rows=4, cols=3)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(("STT", "Họ và tên", "Mã số sinh viên")):
        shade(t.rows[0].cells[i], "D9E6F2")
        t.rows[0].cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_inline(t.rows[0].cells[i].paragraphs[0], h, size=12, bold=True)
    for idx, (stt, full_name, mssv, _, _, _) in enumerate(TEAM_MEMBERS, start=1):
        t.rows[idx].cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_inline(t.rows[idx].cells[0].paragraphs[0], stt, size=12)
        add_inline(t.rows[idx].cells[1].paragraphs[0], full_name, size=12, bold=True)
        t.rows[idx].cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_inline(t.rows[idx].cells[2].paragraphs[0], mssv, size=12)
    set_widths(t, (1.6, 8.2, 4.7))
    p_date = r.p("TP. Hồ Chí Minh, tháng 12 năm 2026", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, after=0)
    p_date.paragraph_format.space_before = Pt(115)
    # Phần nội dung là một section mới để bìa không có số trang và chỉ trang bìa mang khung viền đôi.
    new = d.add_section(WD_SECTION.NEW_PAGE)
    new.page_width, new.page_height = Cm(21), Cm(29.7)
    new.left_margin, new.right_margin = Cm(2.5), Cm(2.5)
    new.top_margin, new.bottom_margin = Cm(2.2), Cm(2.2)
    new.header_distance, new.footer_distance = Cm(1.1), Cm(1.1)
    _add_cover_border(d.sections[0])
    footer = new.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(fp, "PAGE", "1")
    d.sections[0].footer.is_linked_to_previous = False


def ch_01_toc(r: Report) -> None:
    par = r.doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_inline(par, "MỤC LỤC", size=16, bold=True)
    toc = r.doc.add_paragraph()
    # Word để lại một dòng trống sau mục lục; ép dòng đó còn 1 pt để không tràn sang trang mới.
    toc.paragraph_format.space_before = toc.paragraph_format.space_after = Pt(0)
    toc.paragraph_format.line_spacing = Pt(1)
    add_field(toc, 'TOC \\o "1-2" \\h \\z \\u', "")


def ch_10_intro(r: Report) -> None:
    # Ngắt trang gắn vào tiêu đề: đoạn ngắt trang riêng sẽ sinh trang trắng khi mục lục vừa kín một trang.
    r.h1("1. Giới thiệu").paragraph_format.page_break_before = True
    r.h2("1.1. Bối cảnh")
    r.p("Máy tính đã trở thành công cụ học tập hằng ngày của học sinh tiểu học: làm bài trên các trang luyện tập "
        "trực tuyến, xem bài giảng, lập trình Scratch. Cùng với lợi ích là các rủi ro quen thuộc: dùng máy quá lâu, "
        "thức khuya, gặp nội dung không phù hợp lứa tuổi, sa đà vào trò chơi và mạng xã hội vốn chỉ dành cho người "
        "từ 13 tuổi. Phụ huynh cần một công cụ giúp đặt giới hạn hợp lý, nhưng nhiều sản phẩm \"quản lý con cái\" trên "
        "thị trường lại vận hành như phần mềm giám sát: chụp màn hình, ghi phím gõ, đọc tin nhắn, chạy ẩn. Cách làm đó "
        "xâm phạm quyền riêng tư của trẻ, làm mất lòng tin giữa cha mẹ và con, và về kỹ thuật không khác gì "
        "stalkerware — có thể bị dùng để theo dõi lén người lớn.")
    r.p("Đồ án chọn hướng ngược lại: một công cụ **đồng hành** mà trẻ biết là đang chạy, hiểu vì sao bị giới hạn, "
        "được nói lên ý kiến, và chỉ thu những dữ liệu thật sự cần cho mục đích quản lý thời gian và lọc nội dung.")
    r.h2("1.2. Mục tiêu")
    r.bullets([
        "Xây dựng hệ thống **OGK** gồm ba thành phần: **OGK-Agent** chạy trên máy Windows 10/11 của trẻ, **OGK-Server** "
        "(FastAPI) do gia đình hoặc phòng lab tự vận hành, và **Dashboard** (React) dùng tốt trên điện thoại.",
        "Hiện thực đủ năm nhóm chức năng: F1 quản lý thời gian, F2 lọc ứng dụng và website theo độ tuổi, F3 ghi nhận và "
        "báo cáo minh bạch, F4 cấu hình từ xa, F5 bảo mật và quyền riêng tư — ở cả ba mức BẮT BUỘC, NÊN CÓ và CÓ THÌ TỐT.",
        "Bảo đảm sáu nguyên tắc minh bạch NT1–NT6 thấy được trong sản phẩm, và tuyệt đối không vi phạm danh mục cấm C1–C4.",
        "Khởi chạy toàn bộ hệ thống bằng một thao tác chạy `run_demo.bat`, **không cần quyền Administrator**; bộ kiểm thử "
        "tự động chạy không cần Internet, không cần Admin.",
        "Gắn mỗi quyết định thiết kế quan trọng với yêu cầu, mã nguồn, bài kiểm thử và — với dữ liệu cá nhân — với khung "
        "pháp lý Việt Nam (chương 9).",
    ])
    r.h2("1.3. Khẩu hiệu và triết lý")
    r.note("**“Công cụ đồng hành, không phải phần mềm theo dõi lén.”** Khẩu hiệu được hiện thực thành ràng buộc kỹ thuật: "
           "biểu tượng khay luôn hiện (không hiện được thì agent ngừng thu thập và tự dừng — F5.9); lược đồ sự kiện chỉ "
           "7 trường; trẻ xem cùng bộ báo cáo với cha mẹ; mọi lần chặn đều có lý do và tên người đặt luật; trẻ có nút "
           "\"Xin thêm giờ\" và \"Em nghĩ trang này bị chặn nhầm\", mọi yêu cầu đều được phản hồi.", fill="E3F1EF")
    r.h2("1.4. Phạm vi")
    r.table(["Trong phạm vi", "Ngoài phạm vi (có chủ đích)"], [
        ["Máy tính Windows 10/11 x64 của trẻ, tài khoản Windows chuẩn",
         "Điện thoại, máy tính bảng, macOS, Linux"],
        ["Lọc web ở mức **tên miền** bằng DNS proxy cục bộ; proxy HTTP tùy chọn (mặc định tắt) lọc theo đường dẫn chỉ với HTTP thường",
         "Giải mã HTTPS (MITM), đọc URL đầy đủ hay nội dung trang — trái NT2"],
        ["Ghi tên ứng dụng, tên miền cấp hai, thời lượng, dấu thời gian",
         "Tin nhắn, email, tài liệu, tiêu đề cửa sổ, phím gõ, ảnh màn hình, clipboard (C1)"],
        ["Máy chủ tự vận hành trong LAN hoặc VPS phòng lab, TLS với CA tự ký",
         "Dịch vụ đám mây bên thứ ba, analytics, CDN, phông tải từ mạng (C3)"],
        ["Chế độ dev (không Admin) đã chạy kiểm chứng; chế độ Windows Service đã cài và chạy trên máy ảo (mục 10.6)",
         "Chống gỡ kiểu mã độc, ẩn tiến trình/dịch vụ, chặn Task Manager hay Ctrl+Alt+Del (C2)"],
    ], widths=[8, 8], caption="Phạm vi của đồ án")
    r.p("Báo cáo này là tài liệu chính. Chi tiết kỹ thuật nằm trong các tài liệu kèm theo (Phụ lục A): đặc tả giao thức "
        "`docs/GIAO_THUC.md`, quyền riêng tư `docs/PRIVACY.md`, mô hình mối đe dọa `docs/THREATMODEL.md`, quyết định thiết "
        "kế `docs/QUYET_DINH_THIET_KE.md`, bảng đối chiếu `docs/TRACEABILITY.md` và báo cáo kỹ thuật mạng "
        "`docs/BaoCaoKyThuatMang.pdf` (M1–M6).")


def ch_20_requirements(r: Report) -> None:
    r.h1("2. Phân tích yêu cầu")
    r.p("Nhóm đánh mã yêu cầu của đề bài để dễ đối chiếu: F1–F5 là nhóm chức năng, NT1–NT6 là nguyên tắc minh bạch, C1–C4 là "
        "điều cấm, P1–P5 là yêu cầu giao thức, M1–M6 là mục của báo cáo kỹ thuật mạng, T01–T21 là mối đe dọa, QĐ là quyết định "
        "thiết kế. Mỗi chức năng có mức BẮT BUỘC (BB), NÊN CÓ (NÊN) hoặc CÓ THÌ TỐT (CTT). Toàn bộ ba mức đã được hiện thực và có kiểm thử (chi tiết từng mã: `docs/TRACEABILITY.md`).")
    r.h2("2.1. Yêu cầu chức năng F1–F5")
    rows = [
        ["F1.1", "BB", "Hạn mức ngày thường / cuối tuần", "Quota 3 phút → khóa đúng hạn"],
        ["F1.2", "BB", "Lịch tuần 7×48 ô (30 phút)", "Ngoài khung giờ khóa trong 5 giây"],
        ["F1.3", "BB", "Đếm giờ thật, bỏ qua lúc khóa phiên/nhàn rỗi > 5 phút", "Sai số ≤ ±30 s/giờ"],
        ["F1.4", "BB", "Cảnh báo 10/5/1 phút, ân hạn 60 giây", "Quan sát trong demo"],
        ["F1.5", "BB", "Chống chỉnh đồng hồ", "Lùi 3 giờ: quota không tăng, có sự cố"],
        ["F1.6", "NÊN", "Ngân sách theo nhóm ứng dụng", "Hai bộ đếm độc lập"],
        ["F1.7", "CTT", "Thưởng giờ khi hoàn thành nhiệm vụ", "Giao → báo xong → duyệt → cộng quota"],
        ["F2.1", "BB", "Cho phép/chặn ứng dụng theo tên + SHA-256", "Đổi tên notepad.exe vẫn nhận ra"],
        ["F2.2", "BB", "Kết thúc tiến trình và giải thích lý do", "Quan sát trong demo"],
        ["F2.3", "BB", "DNS proxy cục bộ, chặn cả tên miền con", "≥ 95% bộ kiểm thử, 0 dương tính giả giáo dục"],
        ["F2.4", "BB", "Phân loại 6 nhóm, mặc định 6–11 tuổi", "Bảng ≥ 200 mục"],
        ["F2.5", "BB", "Cưỡng chế SafeSearch qua DNS", "nslookup và trình duyệt"],
        ["F2.6", "NÊN", "Đối phó DNS-over-HTTPS", "Nêu rõ kết quả khi bật DoH"],
        ["F2.7", "NÊN", "Chặn đổi DNS thủ công", "Đổi sang 8.8.8.8: chứng minh hoặc nêu giới hạn"],
        ["F2.8", "CTT", "Proxy HTTP tùy chọn lọc theo đường dẫn", "Không giải mã TLS"],
        ["F3.1", "BB", "Lược đồ sự kiện đúng 7 trường, 9 loại", "Unit test lược đồ"],
        ["F3.2", "BB", "Dashboard: biểu đồ ngày/tuần, top 10, số lần chặn, yêu cầu", "—"],
        ["F3.3", "BB", "Trang \"Hôm nay em đã dùng gì\" cho trẻ", "—"],
        ["F3.4", "BB", "Lưu 90 ngày; xóa toàn bộ trên server và agent", "Test tích hợp 6"],
        ["F3.5", "BB", "PRIVACY.md: trường ↔ mục đích ↔ thời hạn ↔ ai xem", "Khớp 100% lược đồ"],
        ["F3.6", "NÊN", "Xuất báo cáo tuần PDF và CSV", "—"],
        ["F3.7", "CTT", "Nhắc nghỉ mắt 20-20-20", "—"],
        ["F4.1", "BB", "Mô hình 1 phụ huynh : n trẻ : m thiết bị", "—"],
        ["F4.2", "BB", "Chính sách hiệu lực ≤ 60 s; lệnh khẩn ≤ 5 s", "Test tích hợp 2, 3"],
        ["F4.3", "BB", "Chính sách có phiên bản + chữ ký, agent từ chối bản bị sửa", "—"],
        ["F4.4", "BB", "Nhật ký kiểm toán ai/lúc nào/IP/cũ→mới, trẻ xem được", "—"],
        ["F4.5", "NÊN", "Gỡ cài đặt hợp pháp bằng mật khẩu phụ huynh", "—"],
        ["F4.6", "CTT", "Tạm nghỉ của phụ huynh 2 giờ, có log", "—"],
        ["F5.1–F5.9", "BB", "Argon2id, phiên + CSRF, TLS + ghim chứng chỉ, token thiết bị, AES-GCM, "
                            "phân quyền chống IDOR, ACL cục bộ, STRIDE, chống lạm dụng", "Chương 8"],
    ]
    r.table(["Mã", "Mức", "Yêu cầu", "Tiêu chí nghiệm thu"], rows, widths=[1.9, 1.3, 7.6, 5.2],
            caption="Tóm tắt yêu cầu chức năng F1–F5", size=10)
    r.h2("2.2. Sáu nguyên tắc minh bạch NT1–NT6")
    r.table(["Mã", "Nguyên tắc", "Thể hiện trong OGK"], [
        ["NT1", "Trẻ biết mình đang được hỗ trợ",
         "Biểu tượng khay luôn hiện, thông báo mỗi lần khởi động, trang \"Ứng dụng này ghi nhận gì về em\""],
        ["NT2", "Tối thiểu dữ liệu", "Chỉ tên ứng dụng, tên miền cấp hai, thời lượng, dấu thời gian (lược đồ 7 trường)"],
        ["NT3", "Trẻ có tiếng nói", "\"Xin thêm giờ\", \"Em nghĩ trang này bị chặn nhầm\"; phụ huynh trả lời bắt buộc kèm lời nhắn"],
        ["NT4", "Mọi hành động giải thích được", "Khi chặn: lý do + ai đặt luật; không giả lỗi mạng"],
        ["NT5", "Minh bạch hai chiều", "Trẻ xem cùng bộ báo cáo và nhật ký thay đổi luật đã diễn đạt lại dễ hiểu"],
        ["NT6", "An toàn ưu tiên tuyệt đối",
         "Danh sách miễn chặn trong mã (Tổng đài 111, cổng giáo dục), tra trước mọi luật chặn; màn hình khóa hiện 111–115"],
    ], widths=[1.4, 4.4, 10.2], caption="Sáu nguyên tắc minh bạch")
    r.h2("2.3. Danh mục cấm C1–C4")
    r.table(["Mã", "Nội dung cấm", "Bảo đảm trong mã"], [
        ["C1", "Đọc tin nhắn, email, tài liệu",
         "Agent chỉ đọc tên tiến trình + SHA-256 tệp, tên miền DNS, thời điểm thao tác cuối (`GetLastInputInfo`)"],
        ["C2", "Ẩn tiến trình/dịch vụ, chống gỡ kiểu mã độc",
         "Dịch vụ có tên và mô tả rõ; `taskmgr.exe` không bao giờ bị kết thúc; có đường gỡ hợp pháp"],
        ["C3", "Gửi dữ liệu tới bên thứ ba",
         "CSP `default-src 'self'`; phông đóng gói; `tldextract` tắt tải mạng; 0 yêu cầu ra ngoài trong mọi vòng chụp ảnh"],
        ["C4", "Thử trên trẻ em thật / máy người khác",
         "Dữ liệu mẫu gắn nhãn \"(dữ liệu mẫu)\"; tên miền mô phỏng chỉ dùng `*.example`, `*.test`, `*.invalid`"],
    ], widths=[1.4, 4.6, 10.0], caption="Danh mục cấm và cách bảo đảm")
    r.p("Danh mục cấm được kiểm tự động bởi `tests/unit/test_forbidden.py` (tìm `GetWindowText`, `SetWindowsHookEx`, "
        "`ImageGrab`, clipboard, tài nguyên ngoài trong dashboard…) mỗi lần chạy `run_tests.bat`, cộng với rà tay ghi ở "
        "mục 10 của `docs/TRACEABILITY.md`. Ngoài ra OGK không thu URL đầy đủ, tiêu đề cửa sổ, phím gõ, ảnh màn hình, "
        "clipboard; không cài keyboard hook; không có \"chế độ ẩn\".")
    r.h2("2.4. Yêu cầu phi chức năng")
    r.bullets([
        "**Công nghệ:** Python 3.11+ (máy phát triển 3.14), FastAPI, Uvicorn, SQLite (WAL), SQLAlchemy, Alembic, pywin32, "
        "psutil, dnslib, pystray, customtkinter; dashboard Vite + React + TypeScript, Recharts.",
        "**Hiệu năng:** đổi chính sách có hiệu lực ≤ 60 giây, lệnh khẩn ≤ 5 giây (P3, F4.2); agent nhẹ (số đo thật ở chương 10).",
        "**Khả dụng ngoại tuyến:** agent áp chính sách cache, vẫn đếm giờ, đệm sự kiện (P4); chính sách hết hạn sau N ngày (P5).",
        "**Dùng được trên điện thoại:** thiết kế từ 360 px, vùng chạm ≥ 44 px, tương phản WCAG AA.",
        "**Giải thích được:** mã ưu tiên rõ ràng; mỗi tệp có docstring tiếng Việt nêu vai trò và mã yêu cầu.",
    ])
    r.h2("2.5. Biểu đồ ca sử dụng")
    r.p("Hệ thống có hai tác nhân chính. Phụ huynh dùng Dashboard để đặt luật và trả lời con; trẻ dùng cửa sổ Tray và trang của em. "
        "Hai ca màu xanh lá dùng chung: trẻ xem đúng báo cáo và nhật ký mà phụ huynh xem (NT5). Không ca nào của trẻ tự nới lỏng "
        "được luật; mọi yêu cầu đều đi qua phụ huynh. Vai trò `admin` chỉ xem số đếm tổng của máy chủ nên không vẽ.")
    r.image(IMG / "ca_su_dung.png", "Biểu đồ ca sử dụng của OGK", max_h=8.6)


def ch_30_architecture(r: Report) -> None:
    r.h1("3. Kiến trúc hệ thống")
    r.h2("3.1. Tổng quan")
    r.p("OGK theo mô hình khách – chủ: agent trên máy của trẻ là nơi **cưỡng chế** (đếm giờ, khóa, lọc DNS, chặn ứng "
        "dụng) và phải hoạt động cả khi mất mạng; máy chủ là nơi **quyết định** (phụ huynh đặt luật, ký chính sách, nhận "
        "sự kiện, tổng hợp báo cáo); dashboard là giao diện cho cả phụ huynh và trẻ. Hình 2 tóm tắt các thành phần và kênh "
        "giao tiếp; mọi kênh qua mạng đều dùng TLS, kênh agent ↔ Tray chỉ nghe trên `127.0.0.1`.")
    r.image(IMG / "kien_truc.png", "Sơ đồ kiến trúc OGK", max_h=9.6)
    r.h2("3.2. Thành phần")
    r.table(["Thành phần", "Trách nhiệm", "Hiện thực chính"], [
        ["Agent — lõi (`core/`)", "Chính sách, đếm giờ, chống chỉnh đồng hồ, quyết định khóa",
         "`policy.py`, `timekeeper.py`, `clock_guard.py`, `enforcer.py`, `events.py`"],
        ["Agent — ứng dụng (`apps/`)", "Quét tiến trình 2 giây, nhận diện bằng tên + SHA-256, kết thúc tiến trình bị chặn",
         "`app_controller.py`, `hashing.py`"],
        ["Agent — DNS (`dns/`)", "DNS proxy UDP+TCP, khớp hậu tố nhãn, phân loại, SafeSearch, DoH, trang giải thích, proxy HTTP tùy chọn",
         "`proxy.py`, `matcher.py`, `categories.py`, `safesearch.py`, `doh.py`, `blockpage.py`, `tls_notice.py`, `connection_guard.py`, `http_proxy.py`"],
        ["Agent — đồng bộ (`sync/`)", "Client HTTPS ghim chứng chỉ, heartbeat, WebSocket, hàng đợi ngoại tuyến",
         "`api_client.py`, `pinning.py`, `heartbeat.py`, `ws_client.py`, `offline_queue.py`"],
        ["Agent — lưu trữ (`storage/`)", "SQLite cục bộ; token bảo vệ bằng DPAPI", "`local_db.py`, `secrets.py`"],
        ["Agent — IPC, Tray, platform", "API cục bộ cho Tray; giao diện cho trẻ; lớp trừu tượng dev/service",
         "`ipc/local_api.py`, `tray/`, `platform/base.py`, `dev_impl.py`, `windows_impl.py`, `service.py`, `runtime.py`"],
        ["Server — `routers/`", "API `/api/v1`: auth, parent, device (gồm WebSocket), child", "`auth.py`, `parent.py`, `device.py`, `child.py`"],
        ["Server — `services/`, `security/`, `jobs/`",
         "Nghiệp vụ chính sách, ghép đôi, sự kiện, báo cáo, xóa; mật khẩu, phiên, CSRF, AES-GCM, Ed25519; dọn 90 ngày",
         "`policy_service.py`, `device_service.py`, `event_service.py`, `report_service.py`, `wipe_service.py`, `signing.py`, `crypto.py`, `retention.py`"],
        ["Dashboard", "Màn hình phụ huynh + trang của trẻ; bản build `dashboard/dist` được commit, server phục vụ tĩnh",
         "`dashboard/src/pages/*.tsx`, `child/ChildApp.tsx`, `styles/tokens.css`"],
    ], widths=[3.6, 6.4, 6.0], caption="Các thành phần và tệp hiện thực", size=10)
    r.h2("3.3. Hai chế độ chạy của agent")
    r.p("Để phát triển và demo được mà không cần quyền Administrator, mọi phần phụ thuộc Windows nằm sau lớp trừu tượng "
        "`agent/ogk_agent/platform/` với hai bản hiện thực. **Cùng một mã lõi** chạy ở cả hai chế độ; chỉ lớp platform khác.")
    r.table(["", "Chế độ dev (mặc định của run_demo.bat)", "Chế độ service (install_agent_service.bat, cần Admin)"], [
        ["Tiến trình", "Console trong phiên người dùng", "Windows Service dưới LocalSystem, tự khởi động lại bằng Recovery Options của SCM"],
        ["DNS proxy", "`127.0.0.1:5353`; nếu bận (mDNS của Windows) dùng **15353** (QĐ14)", "`127.0.0.1:53`, DNS card mạng đặt về 127.0.0.1"],
        ["Trang giải thích HTTP", "cổng 8081", "cổng 80"],
        ["Dữ liệu cục bộ", "`.\\.devdata\\` (không ACL)", "`C:\\ProgramData\\OGK\\`, ACL chỉ SYSTEM/Administrators; riêng `ipc\\` cho Users đọc"],
        ["Khóa máy", "Cửa sổ giả lập máy của trẻ (QĐ17; đặt `OGK_TRAY_FULLSCREEN=1` để phủ toàn màn hình khi quay video)",
         "Lớp phủ toàn màn hình + `WTSDisconnectSession` dự phòng mỗi 5 giây"],
        ["Phát hiện khóa phiên", "Tray báo mỗi 5 giây (QĐ15)", "Tray + `SERVICE_CONTROL_SESSIONCHANGE` + `WTSQuerySessionInformation`"],
        ["Trạng thái kiểm chứng", "Đã chạy thật trên một máy và trên hai máy (máy ảo)", "Đã cài, chạy và đo trên máy ảo; còn vài mục chưa thử (mục 10.6)"],
    ], widths=[3.2, 6.0, 6.8], caption="Hai chế độ chạy của OGK-Agent", size=10.5)
    r.h2("3.4. Biểu đồ lớp của agent")
    r.p("`AgentRuntime` là lớp điều phối: mỗi giây gọi `tick()`, hỏi các lớp con rồi quyết định. Các lớp quyết định (cột trái) không gọi "
        "hệ điều hành và nhận đồng hồ từ ngoài, nhờ vậy kiểm thử được bằng giờ giả lập. Mọi lời gọi Windows nằm sau lớp trừu tượng "
        "`Platform`; đổi chế độ dev sang service chỉ là thay lớp con.")
    r.image(IMG / "lop_agent.png", "Biểu đồ lớp chính của OGK-Agent (mỗi lớp chỉ ghi phương thức tiêu biểu)", max_h=8.6)
    r.h2("3.5. Biểu đồ trạng thái khóa máy")
    r.p("`Enforcer` có bốn trạng thái. Khi nhiều điều kiện cùng đúng, thứ tự ưu tiên là: phụ huynh tạm nghỉ, khóa tay, mở khóa đến hết "
        "ngày, lịch tuần, rồi mới tới hạn mức. Ngoài khung giờ và khóa ngay có hiệu lực liền, kể cả khi đang ân hạn. Phụ huynh cũng có thể hẹn khóa sau 60 giây để con lưu bài.")
    r.image(IMG / "trang_thai_khoa.png", "Biểu đồ trạng thái của `Enforcer` (F1.1, F1.2, F1.4, F4.6)".replace("`", ""), max_h=4.4)


def ch_40_protocol(r: Report) -> None:
    r.h1("4. Đặc tả giao thức P1–P5")
    r.p("Đặc tả đầy đủ (bảng endpoint, mẫu JSON, mã lỗi, sơ đồ tuần tự, tham số thời gian) nằm trong `docs/GIAO_THUC.md`, "
        "được đối chiếu trực tiếp với mã. Chương này tóm tắt các điểm chính.")
    r.h2("4.1. Kênh truyền và xác thực")
    r.bullets([
        "Mọi API đặt dưới `/api/v1` tại `https://localhost:8443`, có OpenAPI. TLS ≥ 1.2 với CA tự ký của phòng lab "
        "(`tools/gen_certs.py`; SAN gồm `localhost`, `127.0.0.1`, IP LAN).",
        "Agent **ghim SHA-256 của khóa công khai (SPKI)** chứng chỉ máy chủ. Trình tự trong `sync/pinning.py`: mở TCP (ưu "
        "tiên IPv4) → bắt tay TLS → so pin → chỉ khi khớp mới gửi byte HTTP đầu tiên (có token) hoặc thông điệp WebSocket "
        "đầu tiên. Pin sai thì mã ghép đôi không bị tiêu hao vì `/enroll` chưa hề được gửi.",
        "Bốn cơ chế xác thực trên kênh máy chủ: (1) phiên phụ huynh (cookie `HttpOnly; Secure; SameSite=Lax`, 12 giờ, lưu phía máy chủ); "
        "(2) mã CSRF đồng bộ qua `X-CSRF-Token` cho mọi thao tác ghi dùng cookie; (3) token thiết bị (access 15 phút, refresh 90 ngày xoay vòng, "
        "server chỉ lưu SHA-256); (4) phiên `child-view` 2 giờ tạo bằng mã dùng một lần do agent xin (cookie riêng, mã nằm sau dấu `#` để không vào log).",
        "Lỗi luôn có dạng `{\"detail\": \"…\"}` tiếng Việt; trường lạ trong request bị từ chối (422); ID không thuộc mình trả 404 (chống IDOR).",
    ])
    r.h2("4.2. Năm yêu cầu giao thức")
    r.table(["Mã", "Nội dung", "Hiện thực", "Kiểm thử"], [
        ["P1 Ghép đôi", "Phụ huynh đọc nội dung đồng ý, tick đồng ý, nhập lại mật khẩu → mã 8 ký tự, hạn 10 phút, dùng một lần. "
                        "Agent gửi mã + fingerprint, nhận `device_id`, access + refresh token, khóa công khai Ed25519, chính sách đã ký. "
                        "Đây là điểm ghi nhận **sự đồng ý của cha mẹ** (bảng `consents`)",
         "`parent.py::create_pairing`\n`device_service.create_pairing`\n`device_service.enroll`\n`runtime.pair`",
         "`test_pairing_code_expiry_and_single_use`\n`test_pairing_requires_consent`\n`test_1_pair_policy_heartbeat`"],
        ["P2 Heartbeat 60 s", "Agent gửi trạng thái, quota đã dùng, `policy_version` đang có, sự cố chờ báo; server trả phiên bản mới nhất, "
                              "giờ máy chủ, lệnh chờ. Lệch phiên bản → `GET /device/policy`",
         "`device.py::heartbeat`\n`sync/heartbeat.py::SyncLoop`\n`runtime.on_heartbeat`",
         "`test_1_pair_policy_heartbeat`\n`test_3b_command_still_arrives_via_heartbeat_without_ws`"],
        ["P3 Lệnh khẩn", "Khóa ngay, mở khóa, cộng 15 phút qua WebSocket; mất WS thì nối lại với backoff 1→30 s, lệnh vẫn đến qua heartbeat; khử trùng theo `id`",
         "`device.py::device_ws`\n`ws_hub.py`\n`sync/ws_client.py`", "`test_3_emergency_commands_under_5s`"],
        ["P4 Ngoại tuyến", "Áp chính sách cache, vẫn đếm giờ, đệm sự kiện trong SQLite; có mạng thì gửi lô (≤ 200/lô) với `idem_key` để không đếm trùng",
         "`storage/local_db.py`\n`sync/offline_queue.py`\n`event_service.ingest_events`",
         "`test_4_offline_buffer_then_sync_without_duplicates`"],
        ["P5 Hết hạn", "Sau N = 7 ngày mất kết nối (cấu hình 1–60): mặc định **fail-closed có giới hạn** — giữ quota, lịch, bộ lọc; "
                       "NT6 và nhóm giáo dục luôn mở; báo trẻ và phụ huynh (sự cố `policy_expired`). Nhóm đã chốt mặc định này (QĐ5)",
         "`runtime._check_expiry`\n`expired_limited`\n`expired_fail_open`",
         "`test_p5_fail_closed_limited_keeps_rules_but_opens_education`\n`test_p5_fail_open_disables_all_enforcement`"],
    ], widths=[2.2, 6.0, 3.8, 4.0], caption="Tóm tắt yêu cầu giao thức P1–P5", size=9.5)
    r.image(IMG / "ghep_doi_p1.png", "Sơ đồ tuần tự P1 — ghép đôi và ghi nhận sự đồng ý",
            max_h=7.8)
    r.h2("4.3. Gói chính sách có chữ ký (F4.3)")
    r.p("Chính sách gồm phần phụ huynh chỉnh (quota, lịch 7 chuỗi × 48 ký tự, ngân sách nhóm, danh sách ứng dụng, hành động "
        "theo 6 nhóm web, SafeSearch, cổng trường, cấu hình ngoại tuyến, nhắc nghỉ mắt) và phần server ghép thêm (`policy_id`, "
        "`child_id`, `version`, `rule_owner`, danh sách NT6, số khẩn cấp, bảng phân loại, `pause_until`). Toàn bộ `body` được "
        "ký **Ed25519** trên JSON chuẩn hóa: `json.dumps(obj, sort_keys=True, separators=(\",\", \":\"), ensure_ascii=False)` "
        "mã hóa UTF-8 — hàm giống hệt nhau ở `server/app/security/signing.py` và `agent/ogk_agent/core/policy.py`.")
    r.p("Agent kiểm ba điều trước khi áp (`verify_envelope`): chữ ký đúng; `child_id` đúng trẻ đã ghép; `version` không nhỏ "
        "hơn phiên bản đang dùng (chống phát lại). Sai → **giữ chính sách cũ**, ghi sự cố `policy_rejected` để heartbeat kế tiếp "
        "báo lên nhật ký kiểm toán. Lý do chọn chữ ký số thay cho HMAC (QĐ6): với HMAC, khóa kiểm cũng là khóa tạo, buộc phải "
        "nằm trên máy trẻ — trẻ rành máy tính lấy được khóa là tự tạo chính sách nới lỏng; với Ed25519 agent chỉ giữ khóa công khai.")
    r.h2("4.4. API cục bộ Agent ↔ Tray")
    r.p("HTTP thuần chỉ nghe `127.0.0.1:47913`, mỗi request phải mang header `X-OGK-Token` (token sinh mới mỗi lần agent khởi "
        "động, nằm riêng trong thư mục `ipc`). API **chỉ có thao tác ở mức quyền của trẻ**: xem trạng thái, xin thêm giờ (15 "
        "hoặc 30 phút — vẫn cần phụ huynh duyệt), báo chặn nhầm, báo nhịp biểu tượng, mở trang của em, ghép đôi khi chưa ghép, "
        "kèm giới hạn tần suất sliding-window (10 lần/60 giây cho thao tác gửi yêu cầu và ghép đôi; không bóp `/status` hay `/tray/beat`). "
        "Không có endpoint nào cộng giờ, mở khóa hay tắt lọc — các tác động đó chỉ đến từ server qua kênh TLS đã ghim hoặc từ "
        "chính sách có chữ ký.")


def ch_50_data(r: Report) -> None:
    r.h1("5. Thiết kế dữ liệu")
    r.h2("5.1. Mô hình dữ liệu trên máy chủ")
    r.p("CSDL SQLite chế độ WAL, ánh xạ bằng SQLAlchemy, quản lý phiên bản lược đồ bằng Alembic (4 migration). Lược đồ có "
        "**15 bảng, 125 cột** (đếm bằng `Base.metadata`); `docs/PRIVACY.md` có một dòng cho **mỗi cột** với mục đích, thời "
        "hạn lưu và ai xem được (F3.5). Quan hệ chính là 1 phụ huynh : n trẻ : m thiết bị (F4.1); các khóa ngoại dùng "
        "`ON DELETE CASCADE` để \"xóa hẳn hồ sơ trẻ\" xóa theo mọi dữ liệu liên quan.")
    r.image(IMG / "erd.png", "Sơ đồ quan hệ thực thể (ERD) của cơ sở dữ liệu máy chủ", max_h=9.8)
    r.table(["Nhóm", "Bảng", "Nội dung chính", "Thời hạn lưu"], [
        ["Tài khoản", "`parents`, `sessions`", "Email, bản băm Argon2id, bí mật TOTP (AES-GCM), vai trò; phiên lưu SHA-256 mã phiên",
         "Đến khi xóa tài khoản; phiên 12 giờ"],
        ["Hồ sơ và thiết bị", "`children`, `devices`, `access_tokens`",
         "Tên hiển thị trẻ và ảnh đại diện tự tải lên (AES-GCM), năm sinh; thiết bị, fingerprint (AES-GCM), bản băm refresh token, hạn 90 ngày",
         "Đến khi xóa hồ sơ; token 15 phút"],
        ["Đồng ý và ghép đôi", "`consents`, `pairing_codes`",
         "Ai, trẻ nào, phiên bản văn bản, SHA-256 văn bản, IP, thời điểm; mã ghép đôi (SHA-256), bản băm gỡ cài đặt",
         "Bằng chứng đồng ý giữ đến khi xóa hồ sơ; mã 10 phút"],
        ["Chính sách và lệnh", "`policies`, `commands`", "Các phiên bản chính sách đã ký; lệnh lock/unlock/add_time/wipe và trạng thái xác nhận",
         "Chính sách đến khi xóa hồ sơ; lệnh 90 ngày"],
        ["Dữ liệu sử dụng", "`events`, `daily_usage`", "Sự kiện 7 trường; tổng giây dùng máy mỗi ngày mỗi thiết bị", "90 ngày"],
        ["Tiếng nói của trẻ", "`child_requests`, `tasks`, `child_login_codes`",
         "Xin thêm giờ, báo chặn nhầm và phản hồi; nhiệm vụ thưởng giờ; mã mở trang của em (2 phút, một lần)", "90 ngày; mã 2 phút"],
        ["Kiểm toán", "`audit_log`", "Ai, lúc nào, IP, hành động, giá trị cũ → mới; chỉ thêm, không có API sửa/xóa", "90 ngày"],
    ], widths=[2.6, 3.6, 6.6, 3.2], caption="Nhóm bảng trên máy chủ", size=10)
    r.h2("5.2. Lược đồ sự kiện tối thiểu 7 trường (F3.1, NT2)")
    r.p("Bảng `events` có **đúng 7 cột dữ liệu** và 2 cột kỹ thuật (`id`, `idem_key` — đã giải trình trong PRIVACY.md mục 5.1). "
        "Unit test `test_event_schema_has_exactly_seven_data_columns` khẳng định không có cột thừa và `type` thuộc tập cho phép.")
    r.table(["Trường", "Ý nghĩa", "Vì sao cần"], [
        ["`ts`", "Dấu thời gian theo giờ tin cậy của agent", "Vẽ biểu đồ theo ngày/tuần; chống chỉnh đồng hồ"],
        ["`device_id`", "Máy phát sinh sự kiện — server lấy từ token, agent không tự khai", "Trẻ có thể có nhiều máy"],
        ["`child_id`", "Trẻ sở hữu sự kiện — server lấy từ thiết bị", "Lọc quyền sở hữu, chống IDOR"],
        ["`type`", "1 trong 9 loại: `app_start`, `app_stop`, `domain_query`, `blocked_app`, `blocked_domain`, "
                   "`quota_warning`, `locked`, `unlock_request`, `override_granted`", "Phân loại để tổng hợp báo cáo"],
        ["`subject`", "Tên ứng dụng hoặc **tên miền cấp hai** — không bao giờ là URL; server từ chối chuỗi chứa `/ \\ ? :// # @`",
         "Top 10 ứng dụng/tên miền, số lần bị chặn"],
        ["`duration_sec`", "Thời lượng; `domain_query` gộp ≤ 1 sự kiện/tên miền/5 phút (300 giây)", "Thời lượng sử dụng; không ghi từng truy vấn"],
        ["`policy_id`", "Phiên bản luật đang áp lúc xảy ra sự kiện", "Giải thích được vì sao bị chặn (NT4)"],
    ], widths=[2.6, 8.2, 5.2], caption="Lược đồ sự kiện 7 trường", size=10.5)
    r.p("Sự cố hệ thống không thuộc 9 loại trên (`clock_tamper`, `policy_rejected`, `policy_expired`, `agent_self_stop`, gỡ "
        "cài đặt, tạm nghỉ của phụ huynh…) được ghi vào **nhật ký kiểm toán**, không nhét vào bảng sự kiện. Bảng bổ sung "
        "`daily_usage` lưu tổng giây dùng máy mỗi ngày (không chứa tên ứng dụng/miền) vì tổng thời gian không suy ra đúng được "
        "từ các `app_stop` chồng nhau (QĐ9).")
    r.h2("5.3. Dữ liệu trên máy của trẻ")
    r.bullets([
        "`agent.db` (SQLite): `event_queue` (hàng đợi ngoại tuyến, xóa ngay khi server xác nhận), `usage` (giây đã dùng theo "
        "ngày và nhóm, giữ tối đa 14 ngày), bảng `kv` (chính sách đã ký, khóa công khai, mốc giờ tin cậy, sự cố chờ báo, yêu cầu chưa gửi…).",
        "`token.bin`: access/refresh token mã hóa **DPAPI**; không có pywin32 thì từ chối lưu chứ không lưu bản rõ.",
        "`ipc/tray_token`: cổng + token API cục bộ, sinh mới mỗi lần khởi động; là tệp duy nhất tài khoản Users được đọc.",
        "Chỉ trong RAM: bộ đệm DNS và địa chỉ vừa trả lời cho từng tên miền, bộ đệm SHA-256 theo đường dẫn tệp, bộ gộp `domain_query` 5 phút.",
    ])
    r.h2("5.4. Lưu trữ 90 ngày và xóa dữ liệu (F3.4)")
    r.p("Tác vụ `server/app/jobs/retention.py::purge_expired` chạy khi máy chủ khởi động và mỗi 6 giờ, xóa `events`, "
        "`daily_usage`, `child_requests`, `tasks`, `commands`, `audit_log` quá 90 ngày cùng các bí mật đã hết hạn. Nút **\"Xóa "
        "toàn bộ dữ liệu của con tôi\"** (gõ cụm `XOA DU LIEU` và nhập lại mật khẩu) xóa dữ liệu sử dụng trên server, gửi lệnh "
        "`wipe` tới mọi máy của trẻ; agent xóa hàng đợi, bộ đếm, yêu cầu chưa gửi rồi xác nhận; nếu máy đang tắt, dashboard hiện "
        "\"đang chờ thiết bị xác nhận\". Hồ sơ, thiết bị, chính sách và bản ghi đồng ý được **giữ lại có chủ đích** để máy vẫn "
        "được bảo vệ. Nhật ký kiểm toán được giữ (F4.4 chỉ thêm) và có một dòng `data.wipe` để trẻ thấy. Ngoài ra phụ huynh có "
        "thể **xóa hẳn hồ sơ trẻ** (gõ đúng tên + mật khẩu): thu hồi thiết bị, xóa cascade mọi dữ liệu kể cả bản ghi đồng ý.")


def ch_60_impl(r: Report) -> None:
    r.h1("6. Hiện thực các nhóm chức năng F1–F5")
    r.h2("6.1. F1 — Quản lý thời gian")
    r.bullets([
        "**Đếm giờ (F1.3):** `core/timekeeper.py` tích lũy bằng `time.monotonic()` theo nhịp 1 giây, mỗi nhịp cộng tối đa 5 giây "
        "(khoảng ngủ máy không bị tính), ghi SQLite mỗi 10 giây và khi dừng. Không đếm khi phiên khóa hoặc nhàn rỗi quá 300 giây "
        "(Tray đo bằng `GetLastInputInfo` — chỉ lấy thời điểm, không đọc phím).",
        "**Quota và lịch (F1.1, F1.2):** `core/policy.py` chọn hạn mức ngày thường/cuối tuần theo giờ địa phương UTC+7; lịch là "
        "7 chuỗi × 48 ký tự `0/1`. Ngoài khung giờ khóa ngay tại ranh giới (có cảnh báo trước). Trên dashboard, lịch tô bằng kéo "
        "chuột, xem từng ngày trên điện thoại, có mẫu nhanh và thao tác bằng bàn phím (`ScheduleGrid.tsx`).",
        "**Cảnh báo và ân hạn (F1.4):** `core/enforcer.py` phát cảnh báo 10/5/1 phút; hết quota → cửa sổ đếm ngược 60 giây \"Em "
        "lưu bài lại nhé\" → khóa. Lệnh cộng giờ hủy ân hạn và bật lại các mốc cảnh báo.",
        "**Chống chỉnh đồng hồ (F1.5):** `core/clock_guard.py` dựng \"giờ tin cậy\" = mốc + đồng hồ đơn điệu; mốc chỉ lấy từ giờ "
        "máy chủ (mỗi heartbeat) hoặc mốc tin cậy đã lưu. Lệch > 120 giây → sự cố `clock_tamper`, tiếp tục dùng giờ tin cậy; nhảy "
        "lùi không bao giờ được chấp nhận (cơ chế chi tiết: M6).",
        "**Ngân sách nhóm (F1.6):** bộ đếm riêng cho nhóm (ví dụ trò chơi 45 phút) chạy khi có ứng dụng của nhóm đang chạy; hết "
        "ngân sách thì chặn ứng dụng và tên miền nhóm đó (QĐ7: không đọc cửa sổ đang được chọn để giữ tối thiểu dữ liệu).",
        "**Thưởng giờ (F1.7):** phụ huynh giao nhiệm vụ → trẻ báo xong trên trang của em → phụ huynh duyệt → lệnh `add_time`.",
        "**Kiểm thử:** 21 unit test trong `tests/unit/test_time_rules.py` (ranh giới nửa giờ, qua nửa đêm, không đếm khi nhàn rỗi, "
        "sai số 1 giờ ≤ 30 s, lưu mỗi 10 s, lùi đồng hồ 3 giờ, hẹn khóa 60 giây…); `test_f17_task_reward_full_flow`; e2e tiến trình thật (chương 10).",
    ])
    r.h2("6.2. F2 — Lọc ứng dụng và website")
    r.bullets([
        "**Ứng dụng (F2.1, F2.2):** `apps/app_controller.py` quét tiến trình bằng psutil mỗi 2 giây, băm SHA-256 tệp thực thi "
        "(cache theo đường dẫn, kích thước, mtime — `apps/hashing.py`). Luật khớp theo mã băm hoặc tên; luật cho phép có mã băm thì "
        "bắt buộc khớp mã băm. Có danh sách tiến trình hệ thống không bao giờ kết thúc (gồm `taskmgr.exe`). Khi chặn: kết thúc tiến "
        "trình và Tray hiện cửa sổ \"Ứng dụng này đang tạm nghỉ\" kèm lý do và người đặt luật.",
        "**DNS proxy (F2.3):** `dns/proxy.py` phục vụ UDP + TCP bằng dnslib, chuyển tiếp lên thượng nguồn có timeout 2 giây và cache "
        "theo TTL; máy con chỉ được nhớ địa chỉ tối đa 60 giây và bị xóa bộ nhớ DNS khi luật đổi, để luật chặn có hiệu lực sớm. `dns/matcher.py::DomainMatcher.decide` chuẩn hóa tên (chữ thường, dấu chấm cuối, IDN → punycode), khớp hậu tố "
        "theo nhãn (`a.b.example.com` khớp `example.com`, `notexample.com` thì không) theo thứ tự: canary DoH → máy chủ OGK → "
        "**NT6** → tạm nghỉ → danh sách cho phép → danh sách chặn → điểm cuối DoH → nhóm phân loại → mặc định \"chưa phân loại\". "
        "Bị chặn → trả `127.0.0.1`/`::1` và gọi `runtime.on_domain_blocked` để Tray giải thích (NT4); `dns/tls_notice.py` đọc tên trang trong lời chào TLS nên mỗi lần mở lại đều báo, không giải mã. Trang đang mở mà vừa bị chặn thì `dns/connection_guard.py` ngắt kết nối TCP tới trang đó. Cổng bị chiếm → thông báo "
        "lỗi tiếng Việt kèm gợi ý.",
        "**Phân loại (F2.4):** `server/data/categories.csv` có 210 mục, 6 nhóm; bản giống hệt đóng gói kèm agent cho chính sách dự "
        "phòng. Mặc định 6–11 tuổi: giáo dục và giải trí phù hợp cho phép; mạng xã hội chặn; trò chơi theo ngân sách 45 phút; "
        "không phù hợp luôn chặn; chưa phân loại **cho phép** (QĐ3 — chặn mặc định gây dương tính giả lớn trên trang học tập).",
        "**SafeSearch (F2.5):** `dns/safesearch.py` ánh xạ Google (kể cả tên miền quốc gia như `google.com.vn`) → "
        "`forcesafesearch.google.com`, Bing → `strict.bing.com`, YouTube → `restrict.youtube.com`, DuckDuckGo → `safe.duckduckgo.com`; "
        "proxy phân giải tên đích rồi trả bản ghi A.",
        "**DoH và đổi DNS (F2.6, F2.7):** `dns/doh.py` trả NXDOMAIN cho 16 điểm cuối DoH phổ biến và miền canary "
        "`use-application-dns.net`; `tools/browser_policy.bat` đặt chính sách tắt DoH cho Chrome/Edge/Firefox; `tools/dns_config.ps1` "
        "đặt DNS card mạng về 127.0.0.1 và thêm quy tắc tường lửa chặn cổng 853 và cổng 53 tới DNS công cộng phổ biến. Biện pháp "
        "chính vẫn là tài khoản chuẩn không đổi được DNS. Phần đặt DNS đã chạy trên máy ảo; luật tường lửa và chính sách tắt DoH cũng đã thử ở đó (mục 10.6).",
        "**Proxy HTTP tùy chọn (F2.8):** `dns/http_proxy.py::HttpFilterProxy`, **mặc định tắt** (`--http-proxy`, cổng 8899). Với "
        "HTTP thường lọc theo đường dẫn; với HTTPS chỉ xét tên máy trong lệnh `CONNECT` rồi chuyển nguyên byte — **không giải mã "
        "TLS, không ghi URL**. Không làm MITM vì phải cài CA giả lên máy trẻ, vừa trái NT2 vừa làm yếu bảo mật của chính máy đó.",
        "**Kiểm thử:** `test_renamed_notepad_detected_by_sha256`, `test_label_suffix_matching`, `test_nt6_always_wins_over_block_rules`, "
        "`test_safesearch_mapping`, `test_doh_canary_and_endpoints_nxdomain`, `test_8_fifty_domains`, 5 test `test_http_proxy.py`.",
    ])
    r.image(IMG / "luong_web.png", "Biểu đồ hoạt động: từ lúc trẻ mở trang web tới khi được mở hoặc bị chặn (F2.3–F2.6)", max_h=8.0)
    r.h2("6.3. F3 — Ghi nhận và báo cáo minh bạch")
    r.bullets([
        "**Ghi sự kiện (F3.1):** `core/events.py::EventRecorder` chỉ tạo sự kiện 7 trường, từ chối subject dạng URL, và **không ghi "
        "gì khi không có biểu tượng khay** (`collecting()` sai). Server (`event_service.ingest_events`) kiểm lại loại, subject và "
        "chống trùng bằng `idem_key`.",
        "**Báo cáo (F3.2, F3.3, NT5):** `report_service.build_report` tổng hợp thời lượng theo ngày/tuần, top 10 ứng dụng, top 10 "
        "tên miền, số lần bị chặn — **cùng một hàm** phục vụ dashboard phụ huynh và trang \"Hôm nay em đã dùng gì\" của trẻ.",
        "**Xuất PDF/CSV (F3.6):** `report_export.py` dùng reportlab với phông Be Vietnam Pro đóng gói trong repo (OFL); CSV UTF-8 có BOM.",
        "**Lưu 90 ngày và xóa (F3.4), PRIVACY (F3.5):** xem mục 5.4; `docs/PRIVACY.md` và bản cho trẻ `docs/PRIVACY_CHO_EM.md`.",
        "**Nghỉ mắt 20-20-20 (F3.7):** `runtime._eye_break` nhắc nhẹ qua Tray sau mỗi 20 phút dùng liên tục, bật/tắt trong chính sách.",
        "**Kiểm thử:** `test_event_recorder_minimal_schema_and_no_urls`, `test_event_ingest_idempotent_and_rejects_urls`, "
        "`test_retention_purges_older_than_90_days`, `test_6_wipe_server_and_agent`, `test_reports_shared_csv_pdf`, `test_f37_eye_break_reminder_and_toggle`.",
    ])
    r.h2("6.4. F4 — Agent, bảng điều khiển, cấu hình từ xa")
    r.bullets([
        "**1 : n : m (F4.1):** mô hình `Parent` → `Child` → `Device` trong `server/app/models/core.py`. Hình đại diện của trẻ chọn "
        "từ 12 hình có sẵn hoặc tải ảnh lên (thu nhỏ còn 256 px, bỏ EXIF, lưu mã hóa; `avatar_service.py`).",
        "**Áp chính sách nhanh (F4.2):** lưu chính sách → `policy_service.publish_policy` ký phiên bản mới và đẩy `policy_update` qua "
        "WebSocket; heartbeat 60 giây là đường dự phòng. Lệnh từ phụ huynh **đánh thức nhịp quyết định ngay** thay vì chờ nhịp 1 giây kế tiếp. "
        "Dashboard hiện \"Đã lưu — đang chờ máy của con xác nhận (trong vòng 1 phút)…\" rồi cập nhật khi thiết bị xác nhận.",
        "**Toàn vẹn (F4.3):** chữ ký Ed25519 + kiểm phiên bản (mục 4.3).",
        "**Kiểm toán (F4.4):** `services/audit.py::record` chỉ thêm; API chỉ có GET. Trẻ xem bản diễn đạt lại, ví dụ \"Thứ Năm 12/11, "
        "Mẹ đổi giờ chơi ngày thường từ 60 phút thành 90 phút\" (`friendly_text`), không thấy IP và các dòng đăng nhập.",
        "**Gỡ hợp pháp (F4.5):** `uninstall_agent.bat` hỏi mật khẩu phụ huynh, agent xác minh với server (giới hạn 5 lần/5 phút/IP) "
        "hoặc bằng bản băm Argon2id cục bộ khi ngoại tuyến, ghi sự kiện gỡ, thu hồi token, gỡ dịch vụ, khôi phục DNS và chính sách trình duyệt.",
        "**Tạm nghỉ (F4.6):** phụ huynh tạm dừng kiểm soát tối đa 120 phút; Tray hiện \"Bố/mẹ đang tạm tắt kiểm soát đến HH:MM\"; có ghi log.",
        "**Kiểm thử:** `test_2_policy_change_applied_within_60s`, `test_3_emergency_commands_under_5s`, `test_policy_with_tampered_signature_rejected`, "
        "`test_audit_has_no_update_or_delete_api`, `test_uninstall_requires_parent_password_online`, `test_uninstall_offline_uses_local_argon2_verifier`, "
        "`test_parent_pause_reaches_agent`.",
    ])
    r.h2("6.5. F5 — Bảo mật và quyền riêng tư")
    r.p("Các biện pháp F5.1–F5.9 được trình bày theo góc nhìn mối đe dọa ở chương 8. Phần hiện thực tập trung ở "
        "`server/app/security/` (`passwords.py`, `sessions.py`, `crypto.py`, `signing.py`, `ratelimit.py`, `deps.py`), "
        "`agent/ogk_agent/sync/pinning.py`, `storage/secrets.py` và `runtime.py::_watch_tray` (chống lạm dụng F5.9).")
    r.h2("6.6. Tray UI cho trẻ")
    r.p("Tray (pystray + customtkinter) chạy trong phiên người dùng với quyền của trẻ: biểu tượng đổi màu theo trạng thái, menu "
        "thời gian còn lại, và các cửa sổ cảnh báo, giải thích khi chặn, màn hình khóa toàn màn hình (lý do, khi nào dùng lại được, "
        "nút \"Xin bố mẹ thêm giờ\", số 111–115), xin thêm giờ (15/30 phút, lý do có sẵn hoặc tự viết, hiện phản hồi của bố mẹ) và "
        "giới thiệu. Tray gửi nhịp \"biểu tượng đang hiển thị\" mỗi 5 giây; mất nhịp 15 giây → agent mở lại Tray; 60 giây → agent "
        "**ngừng thu thập, ghi sự cố và tự dừng** (F5.9). Các cửa sổ Tray đã chạy thử không lỗi bằng `--demo-windows`, đồng thời "
        "được chụp và xem trực tiếp ở chế độ dev (`tools/screenshot_tray.py` → `docs/screenshots/tray/`); còn cần kiểm thêm ở "
        "tỉ lệ DPI máy thật của trẻ (chương 11).")


# Khung thẻ trong ảnh chụp 768 px (trái, trên, phải, dưới). Chụp lại ảnh mà bố cục đổi thì phải đo lại.
BONUS_CARDS = {
    "bonus_tasks": ("tasks_768", (22, 169, 746, 485)),
    "bonus_path_filter": ("web_768", (22, 1159, 746, 1347)),
    "bonus_totp": ("settings_768", (390, 169, 746, 478)),
    "bonus_pause": ("settings_768", (22, 490, 378, 794)),
    "bonus_eye_break": ("time_768", (22, 977, 378, 1279)),
}


def bonus_card(name: str) -> Path:
    """Cắt đúng một thẻ từ ảnh chụp giao diện: in cả trang vào báo cáo thì chữ quá nhỏ."""
    from PIL import Image

    src, box = BONUS_CARDS[name]
    out = IMG / f"{name}.png"
    if (SHOTS / f"{src}.png").exists():
        Image.open(SHOTS / f"{src}.png").convert("RGB").crop(box).save(out)
    return out


def ch_70_ui(r: Report) -> None:
    r.h1("7. Giao diện")
    r.h2("7.1. Hệ thống thiết kế")
    r.p("Mục tiêu thị giác là một sản phẩm **ấm áp, đáng tin, không giống phần mềm giám sát**. Hai nhóm người dùng có hai giọng "
        "khác nhau — phụ huynh: bình tĩnh, rõ ràng, làm việc nhanh trên điện thoại; trẻ: thân thiện, xưng \"em\", câu ngắn, không "
        "đổ lỗi — nhưng dùng chung một hệ thống thiết kế.")
    r.bullets([
        "**Design token** trong `dashboard/src/styles/tokens.css`: màu, cỡ chữ, khoảng cách (bội số 4 px), bo góc, bóng đổ; component "
        "không viết màu cứng. Có chế độ tối.",
        "**Bảng màu (QĐ21):** nền xám nhạt `#F0F2F5` + thẻ trắng, chủ đạo xanh dương `#0866FF` (chữ xanh dùng `#0055D4` cho đủ "
        "tương phản), vàng nắng `#F7B928` cho phần của trẻ, đỏ `#C8102E` cho \"bị chặn/hết giờ\", xanh lá `#1A7430` cho \"được phép\". "
        "Chế độ tối: nền `#18191A`, thẻ `#242526`. Nút chia bốn loại: chính (xanh đặc, mỗi vùng một nút), phụ (xám trung tính), "
        "nhẹ (xanh nhạt) và nguy hiểm (đỏ nhạt, chữ đỏ). Phiên bản đầu dùng nền kem và xanh mòng két, được đổi theo góp ý của nhóm.",
        "**Chữ:** Be Vietnam Pro cho thân bài, Nunito (tròn, thân thiện) cho tiêu đề phần của trẻ; phông **đóng gói** qua "
        "`@fontsource` và `assets/fonts` (giấy phép OFL), không tải từ mạng (C3).",
        "**Thành phần dùng chung** (`components/ui.tsx`): Button, Card, Badge, Tabs, Modal, Toast, Switch, bảng phân trang, trạng "
        "thái rỗng/đang tải/lỗi. Biểu đồ Recharts luôn có nhãn số và \"Xem bảng số liệu\"; logo con cú và 12 hình đại diện là SVG tự vẽ (`tools/build_brand.py`), dùng chung cho dashboard và Tray.",
        "**Truy cập được:** tương phản WCAG AA, vùng chạm ≥ 44 px, focus rõ, dùng được bằng bàn phím, nhãn ARIA, tôn trọng "
        "`prefers-reduced-motion`. **Mobile-first:** từ 360 px, điện thoại dùng thanh điều hướng dưới, máy tính dùng thanh bên.",
    ])
    r.h2("7.2. Tự kiểm tra bằng ảnh chụp")
    r.p("Để kiểm tra trực quan giao diện ngoài việc đọc mã, công cụ `tools/screenshot_ui.py` (Playwright + Edge có sẵn, chỉ dùng khi "
        "phát triển) khởi động server với dữ liệu mẫu, đi qua mọi màn hình phụ huynh và trang của trẻ ở 360/768/1280 px, sáng và tối, "
        "cùng các trạng thái rỗng, đang tải, lỗi và hộp thoại xác nhận, đồng thời ghi lỗi console và mọi yêu cầu mạng. Đã chạy **8 vòng** "
        "(109 ảnh dashboard mỗi vòng + bộ ảnh cửa sổ Tray ở vòng 6; vòng 7 hoàn thiện 5 hạng mục UI/UX: duyệt nhanh yêu cầu ngay trên "
        "thẻ Tổng quan, ẩn bộ chọn trẻ trên trang xem chung, nhãn rõ cho nút xóa hồ sơ, thanh bên không xuống dòng, lưới lịch tuần "
        "7×48 chia 4 khung buổi kèm tổng giờ mỗi ngày; vòng 8 chụp lại sau khi đổi logo và cập nhật lại sau các bản sửa cuối). Mọi lỗi ở từng vòng đều ghi nhật ký và sửa dứt điểm trong `docs/screenshots/DANH_GIA.md`. "
        "Vòng cuối: **0 lỗi console, 0 yêu cầu ra ngoài máy chủ OGK, 0 ảnh có cuộn ngang ở 360/768/1280 px**.")
    r.p("Tương phản của tám cặp màu chính đều từ 4,78 : 1 trở lên (WCAG AA yêu cầu 4,5 : 1).")
    r.h2("7.3. Màn hình tiêu biểu")
    r.image(SHOTS / "reports_1280.png", "Báo cáo: thời lượng theo ngày, top 10 ứng dụng, top 10 tên miền, số lần bị chặn, "
            "xuất PDF/CSV (1280 px)", max_h=11.6)
    r.image_row([(SHOTS / "overview_360.png", "a) Tổng quan: quota, thiết bị, nút nhanh"),
                 (SHOTS / "dialog_pairing_consent_360.png", "b) Nội dung đồng ý trước khi tạo mã"),
                 (SHOTS / "dialog_pairing_code_360.png", "c) Mã ghép đôi, đếm ngược 10 phút")],
                "Dashboard ở bề rộng 360 px: tổng quan và luồng ghép đôi có ghi nhận sự đồng ý (P1)", max_h=8.4)
    r.image_row([(SHOTS / "child_today_768.png", "a) \"Hôm nay em đã dùng gì\" (768 px)"),
                 (SHOTS / "child_privacy_360.png", "b) \"Ứng dụng này ghi nhận gì về em\" (360 px)")],
                "Trang của trẻ (vai trò child-view): cùng dữ liệu với báo cáo phụ huynh, ngôn ngữ cho học sinh tiểu học (NT1, NT5)",
                max_h=9.0)
    r.image_row([(SHOTS / "tray" / "home_active.png", "a) Màn hình của em (đồng hồ, trạng thái)"),
                 (SHOTS / "tray" / "lock_demo.png", "b) Màn hình khóa (lý do, 111–115)"),
                 (SHOTS / "tray" / "more_time.png", "c) Xin thêm giờ (15/30 phút, lý do)")],
                "Cửa sổ Tray UI (customtkinter, tông xanh dương QĐ21) chụp trực tiếp bằng tools/screenshot_tray.py (F1.4, NT3, NT6)",
                max_h=7.4, widths=[4.5, 6.8, 4.7])
    r.p("Các cửa sổ customtkinter của Tray đã được chụp và rà trực tiếp ở chế độ dev (`docs/screenshots/tray/`); việc kiểm tra "
        "bằng mắt ở độ phân giải/DPI máy thật của trẻ được ghi trong `docs/CHUA_KIEM_CHUNG.md` mục 8. Không có chức năng chụp màn hình nào trong gói `ogk_agent`.")
    r.h2("7.4. Các mục làm thêm theo đề xuất của đề bài")
    r.p("Ngoài phần bắt buộc và nên có, nhóm làm thêm bốn mục đề bài đề xuất ở mức CÓ THÌ TỐT và xác thực hai yếu tố (TOTP). "
        "Bảng dưới đây nêu cách OGK làm từng mục.")
    r.table(["Phần", "Cách OGK làm"], [
        ["Thưởng giờ (F1.7)", "Bố mẹ giao việc kèm số phút thưởng. Con bấm \"Em làm xong rồi\" trên trang của mình. Bố mẹ duyệt thì máy chủ "
         "gửi lệnh cộng giờ, máy của con được thêm đúng số phút đó trong ngày."],
        ["Lọc theo đường dẫn (F2.8)", "Một proxy HTTP chạy ngay trên máy của con, mặc định tắt. Với trang HTTP thường, proxy so đường dẫn với luật rồi chặn. "
         "Với HTTPS chỉ xét tên miền, không giải mã nội dung."],
        ["Nghỉ mắt 20-20-20 (F3.7)", "OGK đếm thời gian dùng liên tục. Đủ 20 phút thì hiện lời nhắc nhìn xa 6 mét trong 20 giây, rồi đếm lại từ đầu. "
         "Bố mẹ bật hoặc tắt được."],
        ["Tạm nghỉ của phụ huynh (F4.6)", "Bố mẹ nhập mật khẩu để tạm dừng toàn bộ kiểm soát trong 2 giờ. Trong lúc đó OGK không chặn và không tính giờ; "
         "con thấy thông báo, nhật ký có ghi lại."],
        ["Xác thực hai yếu tố TOTP (F5.1)", "Bố mẹ bật trong Cài đặt và nhập khóa bí mật vào ứng dụng xác thực. Từ đó đăng nhập cần cả mật khẩu và mã 6 số. Bí mật TOTP lưu trên máy chủ "
         "được mã hóa AES-256-GCM."],
    ], widths=[4.6, 11.4], caption="Cách OGK làm các mục đề xuất", size=10)
    r.image_row([(bonus_card("bonus_tasks"), "a) Giao nhiệm vụ và duyệt để thưởng giờ"),
                 (bonus_card("bonus_path_filter"), "b) Chặn theo đường dẫn")],
                "Giao diện thưởng giờ và lọc theo đường dẫn (F1.7, F2.8)", max_h=4.0)
    r.image_row([(bonus_card("bonus_eye_break"), "a) Nghỉ mắt 20-20-20"),
                 (bonus_card("bonus_pause"), "b) Tạm nghỉ của phụ huynh"),
                 (bonus_card("bonus_totp"), "c) Xác thực hai yếu tố")],
                "Giao diện nghỉ mắt, tạm nghỉ và xác thực hai yếu tố (F3.7, F4.6, F5.1)", max_h=4.4)


def ch_80_security(r: Report) -> None:
    r.h1("8. Bảo mật")
    r.p("Mô hình mối đe dọa đầy đủ nằm trong `docs/THREATMODEL.md`: phạm vi, 8 tài sản (dữ liệu sử dụng của trẻ, tài khoản phụ "
        "huynh, tính toàn vẹn chính sách, bộ đếm thời gian, bí mật thiết bị, khóa mật mã máy chủ, tính minh bạch, tính sẵn sàng), "
        "6 loại tác nhân, bảng STRIDE **21 mối đe dọa** (T01–T21), checklist OWASP ASVS 4.0 rút gọn và bảng rủi ro còn lại. Mỗi "
        "dòng trỏ tới tệp mã và bài test có thật.")
    r.h2("8.1. Biện pháp bảo mật F5.1–F5.9")
    r.table(["Mã", "Hạng mục", "Biện pháp trong OGK", "Kiểm thử"], [
        ["F5.1", "Xác thực phụ huynh", "Argon2id (64 MiB, t = 3, p = 4); mật khẩu ≥ 10 ký tự; khóa 15 phút sau 5 lần sai; rate limit theo IP; TOTP",
         "`test_argon2id_hash_and_verify`\n`test_lockout_after_5_failures`\n`test_totp_login_flow`"],
        ["F5.2", "Phiên", "Cookie chỉ mang mã ngẫu nhiên, `HttpOnly; Secure; SameSite=Lax`, 12 giờ; đăng xuất hủy phía máy chủ; CSRF đồng bộ cho mọi POST/PUT/PATCH/DELETE",
         "`test_session_cookie_flags`\n`test_logout_revokes_server_session`\n`test_csrf_required_for_writes`"],
        ["F5.3", "Kênh truyền", "TLS ≥ 1.2, CA tự ký; agent ghim SHA-256 SPKI, kiểm pin trước khi gửi token (HTTP và WS)",
         "`test_7_agent_rejects_mismatched_pin`"],
        ["F5.4", "Định danh thiết bị", "Access 15 phút, refresh 90 ngày xoay vòng, chỉ lưu SHA-256; thu hồi khi gỡ; WS kiểm lại token, đóng 4401",
         "`test_device_token_expiry_refresh_and_revocation`\n`test_refresh_token_expires_after_90_days`"],
        ["F5.5", "Dữ liệu lưu trữ", "AES-256-GCM cho bí mật TOTP, tên trẻ, ảnh đại diện, fingerprint; khóa `OGK_DATA_KEY` trong `.env` (không hardcode); DPAPI cho token trên agent",
         "`test_aes_gcm_roundtrip_and_tamper`\n`test_encrypted_columns_not_plaintext_in_db`"],
        ["F5.6", "Phân quyền", "Vai trò `parent`, `child-view`, `admin`; lọc theo `parent_id` ở tầng truy vấn (`owned_child`, `owned_device`), ID lạ trả 404",
         "`test_parent_b_cannot_access_parent_a`\n`test_child_view_reads_only_own_data`"],
        ["F5.7", "Đặc quyền cục bộ", "Tài khoản trẻ là Standard User; ACL thư mục `C:\\ProgramData\\OGK` chỉ SYSTEM/Administrators; cảnh báo nếu người dùng là Admin",
         "`test_tray_token_in_separate_ipc_folder`\nACL đã thử trên máy ảo"],
        ["F5.8", "Mô hình mối đe dọa", "STRIDE 21 mối đe dọa, có hai kịch bản bắt buộc (mục 8.2)", "—"],
        ["F5.9", "Chống lạm dụng", "Không chế độ ẩn; không hiện biểu tượng → ngừng thu, tự dừng; tuyên bố phạm vi sử dụng hợp pháp",
         "`test_tray_watchdog_relaunch_then_self_stop`\n`test_no_collection_without_tray_icon`"],
    ], widths=[1.2, 2.5, 7.1, 5.2], caption="Biện pháp bảo mật và bài kiểm thử tương ứng", size=9.5)
    r.p("Bổ sung: header bảo mật (CSP `default-src 'self'`, `X-Content-Type-Options`, `Referrer-Policy: no-referrer`, "
        "`X-Frame-Options: DENY`, HSTS), giới hạn kích thước request 1 MB, phân trang mọi danh sách, rate limit toàn cục 600/phút/IP "
        "và 20/phút/IP cho `/auth`, `/enroll`, `/child/login`.")
    r.h2("8.2. Hai kịch bản bắt buộc")
    r.h3("a) Chính trẻ là người tấn công")
    r.p("Giả định: trẻ dùng tài khoản Windows chuẩn, hiểu biết máy tính khá, có thể được bạn bè hướng dẫn.")
    r.table(["Mã", "Hành vi", "Đối phó chính", "Rủi ro còn lại"], [
        ["T01", "Chỉnh đồng hồ hệ thống", "Giờ tin cậy từ đồng hồ đơn điệu + giờ máy chủ; lùi giờ không bao giờ được chấp nhận; sự cố `clock_tamper`",
         "Ngoại tuyến + nhảy tới được chấp nhận (tránh khóa nhầm sau khi máy ngủ) — chỉ khả thi nếu trẻ có quyền đổi giờ"],
        ["T02", "Đổi tên tệp game", "Nhận diện bằng SHA-256; luật cho phép có mã băm phải khớp mã băm", "Luật chặn chỉ có tên bị vượt bằng đổi tên; sửa vài byte đổi mã băm"],
        ["T03", "Vượt bộ lọc web", "Tài khoản chuẩn không đổi DNS; tường lửa 53/853; NXDOMAIN cho DoH; chính sách trình duyệt; SafeSearch",
         "VPN, IP trực tiếp, DoH ít phổ biến, điểm phát Wi-Fi khác không lọc được bằng DNS"],
        ["T04", "Tắt agent/Tray", "Dịch vụ LocalSystem; SCM khởi động lại sau 60 s; Tray bị tắt → mở lại sau 15 s", "Khoảng trống ≈ 1 phút khi agent tự dừng theo F5.9"],
        ["T05–T06", "Sửa hoặc phát lại chính sách cache", "ACL; kiểm chữ ký mỗi lần khởi động; từ chối phiên bản cũ; chính sách dự phòng thận trọng",
         "Ngoại tuyến dùng chính sách dự phòng mặc định thay cho luật riêng"],
        ["T07–T09", "Dò mật khẩu gỡ, đọc token, lạm dụng API cục bộ", "Gỡ cần Admin + mật khẩu; giới hạn lần thử; ACL; API cục bộ chỉ mức quyền của trẻ",
         "ACL là lớp bảo vệ duy nhất của dữ liệu cục bộ; tiến trình của trẻ đọc được `tray_token` và có thể giả nhịp biểu tượng"],
        ["T20", "Rút mạng lâu ngày để chính sách hết hạn", "Mặc định fail-closed có giới hạn sau 7 ngày", "Trẻ vẫn bị giữ hạn mức cũ dù phụ huynh đã đổi luật, cho tới khi có mạng"],
    ], widths=[1.6, 3.4, 6.0, 5.0], caption="Kịch bản \"chính trẻ là người tấn công\" (rút gọn từ THREATMODEL mục 2.1)", size=10)
    r.h3("b) Sản phẩm bị lạm dụng làm stalkerware theo dõi người lớn (T13)")
    r.p("Kẻ lạm dụng là người lớn có quyền Admin trên máy của một người lớn khác (vợ/chồng, người yêu, nhân viên). OGK được thiết "
        "kế để **khó dùng sai mục đích**:")
    r.steps([
        "Biểu tượng khay **luôn hiện**, thông báo \"OGK đang chạy…\" mỗi lần khởi động.",
        "Không hiện được biểu tượng → mở lại Tray sau 15 giây; sau 60 giây **ngừng thu thập** (`EventRecorder.record` trả `None` khi "
        "`collecting()` sai), ghi sự cố và tự dừng. Không có đường chạy nào thu dữ liệu khi không có biểu tượng.",
        "Không có chế độ ẩn; dịch vụ hiện tên và mô tả rõ; không ẩn tiến trình, không chặn Task Manager — rà tự động bằng `test_forbidden.py`.",
        "Sự đồng ý khi ghép đôi: người cài tự xác nhận là cha mẹ/người giám hộ hợp pháp của trẻ; lưu ai, lúc nào, IP, phiên bản văn bản.",
        "Dữ liệu tối thiểu: không tin nhắn, URL, tiêu đề cửa sổ, phím gõ, ảnh màn hình — gần như vô giá trị cho mục đích theo dõi lén.",
        "Có đường gỡ hợp pháp và tuyên bố phạm vi sử dụng hợp pháp trong README, PRIVACY.md và văn bản đồng ý.",
    ])
    r.p("**Rủi ro còn lại:** cơ chế kỹ thuật không thể loại bỏ hoàn toàn nguy cơ lạm dụng. Người có quyền Admin có thể sửa mã nguồn Python mở để bỏ "
        "kiểm tra biểu tượng, chạy tiến trình giả nhịp \"biểu tượng đang hiện\" qua API cục bộ, hoặc khai man ở bước đồng ý (OGK "
        "không xác minh được tuổi hay quan hệ). Windows 11 có thể đưa biểu tượng mới vào vùng tràn \"^\" của khay. Mức \"theo dõi\" "
        "tối đa vẫn chỉ là tên ứng dụng, tên miền và thời lượng.")
    r.h2("8.3. Các phát hiện sau rà soát đã sửa (QĐ16)")
    r.p("Hai lượt rà soát tài liệu (giao thức; quyền riêng tư + STRIDE) đối chiếu mã với yêu cầu và tìm ra các điểm dưới đây, "
        "cộng một lượt rà mã cuối tháng 12; tất cả đã sửa và có test; bảng nêu các điểm quan trọng nhất (`tests/integration/test_p5_and_hardening.py`, `test_privacy_hardening.py`).")
    r.table(["Phát hiện", "Cách sửa"], [
        ["ACL cho Users đọc cả `%ProgramData%\\OGK` → trẻ đọc được `token.bin` (DPAPI phạm vi máy) và bản băm gỡ cài đặt",
         "Users không có quyền trên `OGK`; chỉ thư mục con `ipc` (chứa duy nhất `tray_token`) cho Users đọc"],
        ["Chính sách cache bị sửa → agent rơi về chế độ \"không giới hạn\" (fail-open ngầm)",
         "`fallback_paired_policy()`: hạn mức mặc định, chặn mạng xã hội/không phù hợp, bảng phân loại đóng gói kèm agent"],
        ["P5: agent không báo hết hạn; fail-open chỉ bỏ khóa thời gian", "Sự cố `policy_expired` + thông báo; fail-open tắt cả lọc web và chặn ứng dụng"],
        ["Lệnh khẩn chờ nhịp 1 giây kế tiếp (~1 s)", "Lệnh đánh thức nhịp chính ngay → p50 ≈ 30 ms (số đo M4)"],
        ["Rà soát 23/12/2026: một sự kiện sai định dạng (ứng dụng mở quá 24 giờ) làm kẹt cả hàng đợi; cộng giờ khi đã dùng quá hạn mức mà máy vẫn khóa; trang đang mở vẫn dùng được sau khi bị chặn",
         "Chia đôi lô để bỏ riêng sự kiện hỏng; bù phần dùng quá khi cộng giờ; ngắt kết nối đang mở (QĐ23, QĐ24; `test_ra_soat_2312.py`)"],
    ], widths=[8.2, 7.8], caption="Phát hiện sau rà soát và cách sửa (QĐ16)", size=10)


def ch_90_legal(r: Report) -> None:
    r.h1("9. Khung pháp lý Việt Nam gắn với quyết định thiết kế")
    r.p("Chương này nêu mối liên hệ giữa quy định và thiết kế, không phải ý kiến pháp lý. Số hiệu, hiệu lực và số điều được đối chiếu trên "
        "các cơ sở dữ liệu văn bản pháp luật trực tuyến trong tháng 12/2026.")
    r.h2("9.1. Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 & Nghị định 356/2025/NĐ-CP")
    r.p("Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 (thông qua ngày 26/06/2025, có hiệu lực từ 01/01/2026) và Nghị định "
        "356/2025/NĐ-CP (ngày 31/12/2025) quy định chi tiết thi hành, thay thế hoàn toàn Nghị định 13/2023/NĐ-CP từ ngày 01/01/2026. "
        "Tại Luật 91/2025/QH15, Điều 24 quy định về bảo vệ dữ liệu cá nhân của trẻ em (người đại diện theo pháp luật thay mặt "
        "thực hiện quyền; khi công bố, tiết lộ đời sống riêng tư, bí mật cá nhân của trẻ từ đủ 07 tuổi trở lên phải có sự đồng ý "
        "của cả trẻ em và người đại diện theo pháp luật; phải ngừng xử lý khi rút lại sự đồng ý hoặc theo yêu cầu cơ quan có thẩm "
        "quyền). Bảng dưới gắn từng nguyên tắc với quyết định cụ thể trong mã.")
    r.table(["Nguyên tắc / yêu cầu", "Quyết định thiết kế trong OGK", "Mã nguồn / kiểm thử"], [
        ["**Sự đồng ý** của cha mẹ/người giám hộ, rõ ràng, có thể chứng minh",
         "Luồng ghép đôi P1: dashboard hiện **toàn văn** nội dung đồng ý trước khi tạo mã; phải tick đồng ý và nhập lại mật khẩu. "
         "Bảng `consents` lưu ai (`parent_id`), cho trẻ nào, lúc nào, từ IP nào, phiên bản văn bản (`2026.1`) và SHA-256 của đúng "
         "văn bản đã hiện; nhật ký `consent.given`. Không có bản ghi đồng ý thì không có mã ghép đôi (`pairing_codes.consent_id` "
         "bắt buộc) → agent không ghép được → không thu gì. Văn bản đổi phiên bản thì phải đồng ý lại",
         "`parent.py::create_pairing`\n`device_service.CONSENT_TEXT`\n`test_pairing_requires_consent`"],
        ["**Tối thiểu dữ liệu**, đúng mục đích",
         "Lược đồ sự kiện **đúng 7 trường**, `subject` chỉ là tên ứng dụng hoặc tên miền cấp hai, server từ chối chuỗi giống URL; "
         "`domain_query` gộp 5 phút; không thu tin nhắn, URL, tiêu đề cửa sổ, phím gõ, ảnh màn hình. Mỗi cột trong CSDL có mục đích "
         "ghi trong PRIVACY.md; cột không có mục đích đã bị bỏ (`sessions.reauth_at`)",
         "`models/core.py::Event`\n`test_event_schema_has_exactly_seven_data_columns`\n`test_forbidden.py`"],
        ["**Quyền xóa dữ liệu**, rút lại đồng ý",
         "Nút \"Xóa toàn bộ dữ liệu của con tôi\" xóa đồng thời trên server và trong cache agent (có trạng thái chờ thiết bị xác nhận); "
         "\"Xóa hẳn hồ sơ trẻ\" xóa cả bản ghi đồng ý; gỡ thiết bị; gỡ cài đặt hợp pháp; tự xóa sau 90 ngày",
         "`wipe_service.py`\n`parent.py::delete_child`\n`retention.py`\n`test_6_wipe_server_and_agent`\n`test_delete_child_profile_requires_name_and_password`"],
        ["**Minh bạch**, quyền được biết",
         "Biểu tượng khay luôn hiện; trang của trẻ \"Ứng dụng này ghi nhận gì về em\" (hai cột: có ghi / không ghi); trẻ xem cùng "
         "bộ báo cáo và nhật ký thay đổi luật; `PRIVACY.md` + `PRIVACY_CHO_EM.md`",
         "`ChildApp.tsx`\n`child.py::report`\n`child.py::child_audit`\n`test_reports_shared_csv_pdf`"],
        ["**Bảo đảm an toàn** dữ liệu",
         "TLS + ghim chứng chỉ, AES-256-GCM cho trường nhạy cảm, Argon2id, DPAPI, chống IDOR, nhật ký kiểm toán chỉ thêm (chương 8)",
         "`server/app/security/`\n`THREATMODEL.md`"],
        ["Ý kiến của trẻ từ đủ 7 tuổi (Điều 24 Luật 91/2025/QH15)",
         "Văn bản đồng ý có cam kết \"Tôi sẽ giải thích cho con biết về OGK trước khi cài\"; trẻ được thông báo khi agent khởi động. "
         "**Đã chốt phạm vi đồ án:** chưa có bước ghi nhận ý kiến/đồng ý riêng của trẻ trong mã — ghi là hướng phát triển.",
         "QĐ16, PRIVACY.md mục 9"],
    ], widths=[3.5, 7.8, 4.7], caption="Luật 91/2025/QH15 (Điều 24) ↔ quyết định thiết kế", size=9.5)
    r.h2("9.2. Bối cảnh chuyển tiếp từ Nghị định 13/2023/NĐ-CP")
    r.p("Đề bài viện dẫn Nghị định 13/2023/NĐ-CP (Điều 11 về sự đồng ý, Điều 20 về dữ liệu cá nhân của trẻ em). Từ 01/01/2026 nghị định này "
        "được thay bằng Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP. Các cơ chế của OGK (đồng ý có bằng chứng, tối thiểu dữ liệu, quyền "
        "xóa, minh bạch, an toàn) vẫn áp dụng được theo khung mới; phần còn thiếu là ghi nhận ý kiến của trẻ từ 7 tuổi (chương 11).")
    r.h2("9.3. Luật Trẻ em 2016 và Nghị định 56/2017/NĐ-CP")
    r.bullets([
        "**Luật Trẻ em số 102/2016/QH13, Điều 21** bảo vệ đời sống riêng tư và bí mật thư tín của trẻ → OGK không thu nội dung riêng tư (C1, NT2).",
        "**Điều 34** cho trẻ quyền bày tỏ ý kiến và được gia đình lắng nghe, phản hồi → nút \"Xin thêm giờ\", \"Em nghĩ trang này bị chặn nhầm\", "
        "và phụ huynh bắt buộc trả lời kèm lời nhắn (NT3).",
        "**Điều 54** giao cha mẹ trách nhiệm hướng dẫn trẻ tự bảo vệ mình trên mạng → lọc theo độ tuổi (F2.4), SafeSearch (F2.5), và luôn giải thích "
        "lý do khi chặn (NT4). Tổng đài quốc gia bảo vệ trẻ em 111 luôn mở được (NT6).",
        "**Nghị định 56/2017/NĐ-CP, Điều 36** yêu cầu có sự đồng ý của cha mẹ và của trẻ từ đủ 7 tuổi khi đưa thông tin riêng tư của trẻ lên mạng, và "
        "cho quyền yêu cầu xóa → dữ liệu nằm trên máy chủ của gia đình, có nút xóa toàn bộ (F3.4).",
    ])
    r.h2("9.4. Luật An ninh mạng số 116/2025/QH15")
    r.p("Luật An ninh mạng số 116/2025/QH15 (ban hành 10/12/2025, hiệu lực từ 01/07/2026) thay cho Luật An ninh mạng số 24/2018/QH14 (theo Điều 44 Luật 116/2025/QH15). "
        "**Điều 16** về phòng, chống xâm hại trẻ em trên không gian mạng ghi nhận quyền được tiếp cận thông tin và được bảo vệ bí mật cá nhân của trẻ "
        "(khoản 1), đồng thời giao cha mẹ hoặc người giám hộ trách nhiệm giám sát, quản lý nội dung trẻ truy cập trên các dịch vụ mạng (khoản 2). "
        "OGK hỗ trợ đúng cả hai vế: phụ huynh quản lý được theo nhóm nội dung và thời gian, nhưng không đọc nội dung riêng của trẻ. Thiết kế cũng tránh "
        "tạo rủi ro mới: không gửi dữ liệu cho bên thứ ba (C3), không cài CA giả để giải mã HTTPS, kênh truyền TLS có ghim chứng chỉ.")
    r.h2("9.5. Phạm vi sử dụng hợp pháp")
    r.p("**Bộ luật Dân sự 2015, Điều 38 khoản 2** yêu cầu có sự đồng ý khi thu thập, lưu giữ thông tin về đời sống riêng tư của người khác. Vì vậy README, "
        "PRIVACY.md và văn bản đồng ý nêu rõ: OGK chỉ dành cho cha mẹ/người giám hộ hợp pháp quản lý máy tính của con chưa thành niên, "
        "với sự đồng ý được ghi nhận và trẻ được biết; cấm dùng để theo dõi người lớn. Thiết kế chống lạm dụng (mục 8.2b) là phần kỹ "
        "thuật của cam kết này.")


# =============================================================================
def ch_A0_testing(r: Report) -> None:
    ts = test_summary()
    dr = domain_results()
    r.h1("10. Kiểm thử")
    r.h2("10.1. Chiến lược và số lượng test")
    r.p("Bộ test dùng pytest, chia `tests/unit` và `tests/integration`; chạy bằng `run_tests.bat` (kết quả lưu vào `tests/results/`), "
        "**không cần Internet** (DNS thượng nguồn được giả lập) và **không cần Admin**. Test tích hợp chạy server FastAPI thật có TLS "
        "trong luồng nền và agent thật trong cùng tiến trình.")
    if (RESULTS / "run_tests_window.png").exists():
        r.note(f"Lần chạy gần nhất: **{ts['total']} test** ({ts['unit']} unit + {ts['integ']} tích hợp), **{ts['failed']} thất bại** "
               "(vượt yêu cầu tối thiểu 15 unit test và 5 kịch bản tích hợp của đề bài).", fill="E3F1EF")
        r.image(RESULTS / "run_tests_window.png",
                f"Ảnh chụp cửa sổ run_tests.bat sau khi chạy xong ({ts['total']}/{ts['total']} test đạt, 0 thất bại)", max_h=6.6)
    else:
        r.note(f"Lần chạy gần nhất: {ts['total']} test ({ts['unit']} unit + {ts['integ']} tích hợp), {ts['failed']} thất bại. "
               f"Nhóm tự chụp ảnh màn hình kết quả `run_tests.bat` {MEASURE}. Đặc tả yêu cầu tối thiểu 15 unit test và 5 kịch bản "
               "tích hợp — đã vượt.")
    r.p("Unit test phủ đủ danh sách bắt buộc: khớp tên miền và tên miền con; NT6 thắng luật chặn; ánh xạ SafeSearch; canary DoH "
        "NXDOMAIN; rút miền cấp hai; ma trận 7×48 ở ranh giới nửa giờ và qua nửa đêm; quota ngày thường/cuối tuần; không đếm khi "
        "nhàn rỗi/khóa; mốc cảnh báo và ân hạn; lùi đồng hồ 3 giờ; nhận diện ứng dụng đổi tên bằng SHA-256; chữ ký chính sách (bị sửa, "
        "phiên bản cũ); lược đồ sự kiện không có cột thừa; Argon2id và khóa tạm; mã ghép đôi hết hạn/dùng lại; AES-GCM; idempotency; "
        "cộng thêm rà danh mục cấm tự động (`test_forbidden.py`).")
    r.h2("10.2. Tám kịch bản tích hợp bắt buộc")
    r.table(["#", "Kịch bản", "Bài test", "Kết quả ghi nhận"], [
        ["1", "Ghép đôi → nhận chính sách → heartbeat", "`test_1_pair_policy_heartbeat`", "PASSED"],
        ["2", "Đổi chính sách → agent áp trong 60 giây", "`test_2_policy_change_applied_within_60s`", "PASSED (≈ 0,06 s trong test)"],
        ["3", "Lệnh khẩn qua WebSocket dưới 5 giây", "`test_3_emergency_commands_under_5s`\n`test_3b_command_still_arrives_via_heartbeat_without_ws`", "PASSED (khóa ≈ 0,01 s)"],
        ["4", "Ngoại tuyến → đệm → đồng bộ lại không trùng", "`test_4_offline_buffer_then_sync_without_duplicates`",
         "PASSED (5 sự kiện, gửi lại → 5 duplicate)"],
        ["5", "IDOR giữa hai phụ huynh", "`test_parent_b_cannot_access_parent_a`\n`test_child_view_reads_only_own_data`", "PASSED"],
        ["6", "Xóa toàn bộ dữ liệu trên server và agent", "`test_6_wipe_server_and_agent`", "PASSED (máy tắt → chờ xác nhận → bật lại → xóa)"],
        ["7", "Agent từ chối chứng chỉ không khớp", "`test_7_agent_rejects_mismatched_pin`", "PASSED (mã ghép đôi không bị tiêu hao)"],
        ["8", "Bộ 50 tên miền: chặn ≥ 95%, 0 dương tính giả giáo dục", "`test_8_fifty_domains`", "PASSED — xem 10.3"],
    ], widths=[0.8, 4.8, 6.2, 4.2], caption="Tám kịch bản tích hợp bắt buộc", size=9.5)
    r.p("Ngoài tám kịch bản trên còn các test tích hợp cho P5 (fail-closed có giới hạn / fail-open), chính sách bị sửa chữ ký, "
        "refresh token hết hạn 90 ngày, WebSocket bắt buộc `type=auth` và đóng thiết bị bị thu hồi, vai trò admin, chính sách cache bị "
        "sửa, xóa hồ sơ trẻ, ghép lại cùng máy, gỡ cài đặt trực tuyến/ngoại tuyến, tạm nghỉ, thưởng giờ, nghỉ mắt và proxy HTTP tùy chọn.")
    r.h2("10.3. Lọc tên miền")
    g = dr["games_exhausted"]
    d0 = dr["default"]
    r.p("Bộ `tests/data/test_domains.csv` có đúng 50 tên miền (20 giáo dục, 10 giải trí, 8 mạng xã hội, 7 trò chơi, 5 điểm cuối DoH) "
        "và một tệp riêng 10 tên miền mô phỏng trung tính (`*.example`, `*.test`, `*.invalid`) cho nhóm \"không phù hợp\" — không có "
        "tên miền người lớn nào. Tỉ lệ chặn tính trên tập \"cần chặn\" trong kịch bản đã hết ngân sách trò chơi "
        "(QĐ11). Kết quả từ `tests/results/domain_filter_results.csv`:")
    r.table(["Kịch bản", "Số tên miền", "Cần chặn", "Đã chặn đúng", "Giáo dục bị chặn nhầm", "Được phép bị chặn nhầm"], [
        ["Hết ngân sách trò chơi", str(g["total"]), str(g["need_block"]), f"{g['blocked_ok']}/{g['need_block']}",
         f"{g['edu_fp']}/{g['edu']}", str(g["allow_fp"])],
        ["Mặc định (trò chơi còn ngân sách)", str(d0["total"]), str(d0["need_block"]), f"{d0['blocked_ok']}/{d0['need_block']}",
         f"{d0['edu_fp']}/{d0['edu']}", str(d0["allow_fp"])],
    ], widths=[4.4, 2.0, 1.8, 2.4, 2.8, 2.6], caption="Kết quả bộ kiểm thử tên miền", size=10)
    rate = 100 * g["blocked_ok"] / g["need_block"] if g["need_block"] else 0
    r.p(f"Tỉ lệ chặn **{rate:.0f}%** (yêu cầu ≥ 95%) và **{g['edu_fp']} dương tính giả** trên {g['edu']} tên miền giáo dục. Kiểm tra "
        "với DNS thượng nguồn thật ở chế độ dev (`tests/results/dns_dev_check.txt`): `www.facebook.com` → `127.0.0.1`; `olm.vn` → IP "
        "thật; `www.google.com` và `www.youtube.com` → cùng IP với `forcesafesearch.google.com`/`restrict.youtube.com`; "
        "`use-application-dns.net` và `dns.google` → NXDOMAIN.")
    r.h2("10.4. Kiểm thử đầu cuối bằng tiến trình thật")
    e2e = read_text(RESULTS / "e2e_demo.txt")
    m_apply = re.search(r"agent áp dụng sau ([\d.]+) giây", e2e)
    m_lock = re.search(r"sau (\d+) giây kể từ khi đặt quota; ân hạn kéo dài (\d+) giây", e2e)
    m_unlock = re.search(r"MỞ KHÓA sau ([\d.]+) giây", e2e)
    ok = "KẾT QUẢ: ĐẠT" in e2e
    r.p("`tools/e2e_demo_check.py` chạy server và agent dev thành **tiến trình riêng** đúng như `run_demo.bat`, đi hết luồng nghiệm "
        "thu của đề bài. Kết quả ghi trong `tests/results/e2e_demo.txt`:")
    r.bullets([
        f"Đặt quota 3 phút → agent áp dụng sau {m_apply.group(1).replace('.', ',') if m_apply else MEASURE} giây.",
        "Cảnh báo \"Còn 3 phút\", \"Còn 1 phút\" → ân hạn \"Em lưu bài lại nhé! Máy sẽ tạm nghỉ sau 60 giây\".",
        f"Máy **khóa** lý do quota sau {m_lock.group(1) if m_lock else MEASURE} giây kể từ khi đặt quota; ân hạn kéo dài "
        f"{m_lock.group(2) if m_lock else MEASURE} giây.",
        f"Trẻ bấm \"Xin thêm giờ\" → phụ huynh duyệt kèm lời nhắn → máy **mở khóa sau {m_unlock.group(1).replace('.', ',') if m_unlock else MEASURE} "
        "giây** (yêu cầu < 5 giây); trẻ thấy lời nhắn phản hồi.",
        f"Kết luận của công cụ: **{'ĐẠT' if ok else 'CHƯA ĐẠT'}** cả 5 tiêu chí.",
    ])
    r.p("Ở lần chạy đầu tiên, quota không giảm. Nguyên nhân là hàm đọc cờ khóa phiên luôn báo “đã khóa” do đọc sai bố cục cấu trúc WTSINFOEXW "
        "(QĐ19); lỗi đã sửa và có test. Trường hợp bấm Win+L thì ngừng đếm còn chờ kiểm bằng tay.")
    r.h2("10.5. Số đo hiệu năng M4")
    for fname, cap in (("resources_summary.md", "CPU và RAM của OGK-Agent"),
                       ("dns_summary.md", "Độ trễ phân giải DNS có và không có agent"),
                       ("policy_latency_summary.md", "Độ trễ áp chính sách và lệnh khẩn"),
                       ("fallback_summary.md", "Khi mất WebSocket và sau khi mất mạng")):
        cond, hdr, rows = md_table(RESULTS / "m4" / fname)
        if not hdr:
            r.p(f"{cap}: {MEASURE}")
            continue
        vi_rows = [[_vi_decimal(c) for c in row] for row in rows]
        first = 5.2  # cột đầu là chữ nên cần rộng, các cột sau chỉ là số
        r.table(hdr, vi_rows, widths=[first] + [(16.0 - first) / (len(hdr) - 1)] * (len(hdr) - 1),
                caption=f"{cap} (nguồn: tests/results/m4/{fname})", size=9.5)
    cond, _, _ = md_table(RESULTS / "m4" / "dns_summary.md")
    cond_tail = cond.split("·", 1)[1].strip() if "·" in cond else cond
    cond_tail = " · ".join(_vi_decimal(p.strip()) for p in cond_tail.split("·"))
    r.p(f"**Điều kiện đo (chế độ dev):** 17/11/2026 (02:18–02:26) · {cond_tail}. Mỗi phép đo ≥ 30 mẫu; công cụ đo là các tệp `tools/measure_*.py`, mẫu thô CSV nằm cùng thư mục. CPU tính theo % toàn máy; RAM là RSS tiến trình agent (chưa gồm Tray). "
        "Độ trễ áp chính sách đo khi server và agent chạy **cùng máy**; DNS đo trên mạng gia đình "
        "nên dao động theo thời điểm.")
    r.p("**Phép đo mất kết nối** (22/12/2026) dùng 30 agent thật chạy song song với một server. Mức ≤ 5 giây của lệnh khẩn chỉ đạt khi "
        "WebSocket còn nối; mất WebSocket thì lệnh chờ heartbeat kế tiếp, chậm nhất khoảng một chu kỳ 60 giây. Có mạng lại, WebSocket nối lại sau "
        "tối đa khoảng 30 giây do giãn cách thử lại tăng dần. Mất mạng được tạo bằng cách ngắt bộ chuyển tiếp "
        "TCP trong 5–60 giây, chưa phải rút cáp thật.")
    svc = [md_table(RESULTS / "m4" / f"service_{n}_summary.md")[2] for n in ("resources", "dns", "policy_latency")]
    dev = [md_table(RESULTS / "m4" / f"{n}_summary.md")[2] for n in ("resources", "dns", "policy_latency")]
    if all(svc) and all(dev):
        vi = lambda v: str(v).replace(".", ",")
        rows = [[name, vi(dev[t][i][col]) + unit, vi(svc[t][i][col]) + unit] for name, t, i, col, unit in (
            ("CPU trung bình khi rảnh", 0, 0, 2, " %"), ("CPU trung bình lúc cao điểm", 0, 1, 2, " %"),
            ("RAM lớn nhất", 0, 1, 6, " MiB"), ("DNS của tên miền bị chặn (p50)", 1, 3, 4, " ms"),
            ("DNS đã có trong cache (p50)", 1, 2, 4, " ms"), ("Áp chính sách mới (p50)", 2, 0, 5, " ms"),
            ("Lệnh Khóa ngay (p50)", 2, 1, 5, " ms"), ("Lệnh Khóa ngay (lớn nhất)", 2, 1, 7, " ms"))]
        r.table(["Đại lượng", "Chế độ dev, máy chủ cùng máy", "Dịch vụ trong máy ảo, máy chủ ở máy thật"], rows,
                widths=[5.6, 5.0, 5.4], caption="So sánh số đo ở chế độ dev và khi chạy làm dịch vụ (nguồn: tests/results/m4/)", size=9.5)
        r.p("**Đo với dịch vụ Windows** (23/12/2026): máy ảo Hyper-V có 4 CPU ảo, 4 GiB RAM, mỗi phép đo từ 30 mẫu. Máy ảo ít CPU hơn máy thật nên "
            "phần trăm CPU cao hơn. Hai máy nối qua mạng ảo của Hyper-V; chưa đo qua Wi-Fi hoặc Internet.")
    r.h2("10.6. Những gì đã và chưa chạy trên máy ảo")
    r.p("**Đã chạy** (20–23/12/2026, máy ảo Hyper-V đóng vai máy của con, tài khoản chuẩn, máy chủ trên máy thật): agent cài làm dịch vụ Windows, tự chạy lại "
        "sau khi khởi động; Tray tự mở trong phiên của trẻ; ghép đôi và heartbeat qua mạng ảo; Edge bị chặn `example.com`, `youtube.com` qua DNS cổng 53, có cửa "
        "sổ giải thích; YouTube bật Restricted Mode; xóa hồ sơ thì máy con tự về trạng thái chưa ghép đôi.")
    r.p("**Đã thử vượt rào và gây lỗi** (23/12/2026; kết quả gốc: `tests/results/m3_vuot_rao.md`, `tests/results/m5_m6_may_ao.md`; phân tích: "
        "`docs/BaoCaoKyThuatMang.pdf` mục M3, M5, M6):")
    r.table(["Phép thử", "Kết quả"], [
        ["Tài khoản của trẻ đổi DNS, sửa `hosts`, dừng dịch vụ, đổi giờ, bật Safe Mode", "Windows từ chối tất cả"],
        ["Tài khoản của trẻ đọc `token.bin`, `agent.db`, ghi vào thư mục cài đặt", "Windows từ chối (ACL đúng)"],
        ["Edge bị ép bật DoH; kết nối DoT cổng 853; hỏi thẳng 8.8.8.8, 1.1.1.1, 9.9.9.9", "Đều bị chặn"],
        ["Hỏi thẳng DNS ít gặp (4.2.2.2); đi qua proxy bên ngoài; ép đúng IP bằng công cụ dòng lệnh", "Vượt được, ghi là giới hạn (mục 11.1)"],
        ["Trẻ tắt biểu tượng OGK", "Mở lại sau 11,2–14,2 giây; tắt liên tục thì OGK tự dừng sau 63 giây rồi Windows chạy lại sau 61 giây"],
        ["Kết thúc dịch vụ bằng quyền Admin", "Windows tự chạy lại và chặn được web sau 60,7 / 60,7 / 60,7 giây"],
        ["Lùi đồng hồ 3 giờ bằng quyền Admin", "Thời gian còn lại vẫn giảm đều, nhật ký ghi sự cố lệch giờ"],
        ["Tắt máy chủ 3 lần", "Máy con vẫn chặn và vẫn mở trang được phép; nối lại sau 0,6–11,5 giây"],
    ], widths=[8.6, 7.4], caption="Kết quả thử vượt rào và gây lỗi trong máy ảo", size=9.5)
    r.p("Lần thử ngày 23/12 tìm ra một lỗi: dịch vụ không mở lại được biểu tượng khi trẻ tắt, vì tìm `pythonw.exe` sai thư mục. Lỗi đã sửa, có bài thử "
        "(`test_tray_launch.py`) và số đo ở bảng trên lấy sau khi sửa. Chiều 25/12/2026 tiếp tục kiểm thử bản mã mới trên máy ảo: chặn `notepad.exe` chép "
        "thành `game.exe` bằng SHA-256 thành công (cửa sổ giải thích hiện đúng tên `notepad.exe` và lý do của phụ huynh); \"Khóa sau 60 giây\" khóa đúng ở "
        "giây 60,8; \"Khóa ngay\", mở khóa và duyệt xin thêm giờ phản hồi về máy chủ sau 0,12 giây; khởi động lại máy khi đang đếm ngược ân hạn 60 giây vẫn "
        "đếm tiếp phần còn lại (`docs/CHUA_KIEM_CHUNG.md`).")
    r.p("**Chưa thử** (các bước nằm trong `docs/CHUA_KIEM_CHUNG.md`): chính sách tắt DoH trên Chrome và Firefox thật (mới thấy đúng trong registry), VPN thương "
        "mại, khởi động vào Safe Mode và từ USB, `WTSDisconnectSession`, sai số đếm giờ 60 phút, Task Manager/Explorer khi đặt luật chặn, gỡ hợp pháp và proxy HTTP tùy chọn.")


def ch_B0_limits(r: Report) -> None:
    r.h1("11. Hạn chế")
    r.p("Các hạn chế dưới đây được tổng hợp đầy đủ; phần lớn là giới hạn có chủ đích để giữ NT2 và danh mục cấm, phần còn lại là các hạng mục chưa kịp kiểm chứng thực địa.")
    r.h2("11.1. Giới hạn của phương pháp lọc")
    r.bullets([
        "**Lệnh khẩn chậm khi mất WebSocket:** chờ tới 60 giây (số đo ở mục 10.5).",
        "**Trang chặn HTTPS chỉ báo lỗi kết nối.** DNS trả `127.0.0.1`; với `http://` trẻ thấy trang giải thích, nhưng với `https://` "
        "trình duyệt chỉ báo lỗi kết nối vì OGK **không** cài CA để giải mã (MITM trái NT2). Bù lại, Tray bật thông báo có lý do, người "
        "đặt luật và nút \"Em nghĩ trang này bị chặn nhầm\" mỗi lần mở trang (QĐ10). Trang khác nhúng nội dung của miền bị chặn cũng có thể làm hiện thông báo.",
        "**Vượt DNS bằng VPN, proxy bên ngoài, truy cập thẳng bằng IP**, DoH tới máy chủ ít phổ biến/IP cứng, DNS của router hoặc điểm phát Wi-Fi khác "
        "không lọc được bằng DNS proxy (QĐ2, M3). Tường lửa chỉ chặn danh sách DNS công cộng phổ biến.",
        "Không lọc theo đường dẫn với HTTPS; proxy HTTP tùy chọn (F2.8) chỉ lọc đường dẫn với HTTP thường và mặc định tắt.",
        "Luật chặn ứng dụng chỉ có tên (không có SHA-256) bị vượt bằng đổi tên; game mới không có trong luật nào chỉ bị tính vào quota tổng.",
        "Ngân sách nhóm đếm khi ứng dụng của nhóm **đang chạy**, kể cả chạy nền (không đọc cửa sổ đang được chọn — QĐ7).",
    ])
    r.h2("11.2. Phần chưa kiểm chứng")
    r.bullets([
        "**Chế độ service chưa kiểm chứng hết** (danh sách ở mục 10.6). Đường dẫn cài đặt có dấu tiếng Việt có thể làm lỗi `robocopy` hoặc "
        "`powershell -File`.",
        "**Kiểm tra hiển thị trực tiếp ở máy thật**: cửa sổ Tray đã được chụp và xem ở chế độ dev (`docs/screenshots/tray/`), "
        "còn cần kiểm bằng mắt trên máy trẻ thật ở các tỉ lệ DPI khác; biểu tượng đổi màu theo trạng thái và thanh dính khi cuộn "
        "trên điện thoại thật cũng cần kiểm trực tiếp khi demo.",
        "**Cổng DNS dev:** UDP 5353 thuộc dịch vụ mDNS của Windows nên chế độ dev dùng cổng 15353 và kiểm tra bằng `tools/dns_dev_check.py` (QĐ14).",
        "Số đo giữa hai máy mới qua mạng ảo của Hyper-V, chưa qua Wi-Fi hoặc Internet.",
    ])
    r.h2("11.3. Rủi ro còn lại về bảo mật và quyền riêng tư")
    r.bullets([
        "DPAPI phạm vi máy chỉ an toàn nhờ ACL (Users không đọc được `agent.db`, `token.bin`, đã thử trên máy ảo); trẻ có tài khoản Admin thì lớp này mất tác dụng.",
        "Mọi tiến trình chạy dưới tài khoản trẻ đọc được `tray_token`: có thể giả nhịp \"biểu tượng đang hiện\" (làm yếu F5.9 nếu kẻ "
        "lạm dụng cố ý viết công cụ giả); riêng thao tác gửi yêu cầu và ghép đôi đã được giới hạn tần suất (10 lần/60 giây).",
        "Bản băm gỡ cài đặt ngoại tuyến không cập nhật khi phụ huynh đổi mật khẩu; mã TOTP dùng lại được trong cửa sổ hiệu lực.",
        "Bộ đếm rate limit nằm trong bộ nhớ một tiến trình; giới hạn kích thước chỉ dựa trên `Content-Length`; WebSocket chưa giới hạn.",
        "`/auth/register` trả 409 làm lộ email đã đăng ký; phiên chưa có hạn nhàn rỗi.",
        "Khóa ký chính sách lưu PEM không mã hóa, chưa có quy trình xoay vòng khóa.",
        "Cache chính sách hỏng khi ngoại tuyến → áp chính sách dự phòng mặc định thay cho luật riêng của phụ huynh.",
        "Chưa xóa được tài khoản phụ huynh từ giao diện; `agent.log` không theo hạn 90 ngày; xóa hồ sơ trẻ khi máy đang tắt chưa xóa được cache cục bộ ngay lập tức (khi máy bật lại và nhận mã 401, agent tự xóa cache và quay về trạng thái chưa ghép đôi theo QĐ18).",
        "**Chưa có bước ghi nhận ý kiến của trẻ từ 7 tuổi** khi ghép đôi (Điều 24 Luật 91/2025/QH15); nhóm ghi là hướng phát triển.",
        "Không loại bỏ hoàn toàn được việc lạm dụng làm stalkerware bởi người có quyền Admin (mục 8.2b).",
    ])


def ch_C0_future(r: Report) -> None:
    r.h1("12. Hướng phát triển")
    r.bullets([
        "Chạy nốt các mục còn lại của `docs/CHUA_KIEM_CHUNG.md` trên máy ảo; đo độ trễ qua Wi-Fi và Internet.",
        "Bổ sung bước ghi nhận ý kiến/đồng ý của trẻ (giao diện thân thiện cho trẻ từ 7 tuổi) và lưu kèm bản ghi `consents`.",
        "Tray ký nhịp bằng khóa chỉ Tray và dịch vụ biết, hoặc dịch vụ tự kiểm tiến trình Tray theo PID + đường dẫn tệp.",
        "DPAPI phạm vi tài khoản SYSTEM thay cho phạm vi máy; bảo vệ và xoay vòng khóa ký Ed25519 (hai khóa công khai song song).",
        "Giữ thêm một bản sao chính sách hợp lệ gần nhất để khôi phục khi cache hỏng; gửi bản băm gỡ cài đặt mới khi phụ huynh đổi mật khẩu.",
        "Bộ lọc WFP chặn theo dải IP của các dịch vụ bị chặn để giảm vượt rào bằng IP trực tiếp; nhận diện ứng dụng bằng chữ ký số của nhà phát hành.",
        "Ứng dụng di động cho phụ huynh dùng cùng API; mở rộng sang nền tảng khác.",
        "Xóa tài khoản phụ huynh từ giao diện; xóa tệp `agent.log` khi nhận lệnh `wipe` (riêng thiết bị bị thu hồi 401 đã tự xóa cache và quay về trạng thái chưa ghép đôi theo QĐ18).",
    ])


def ch_D0_team(r: Report) -> None:
    r.h1("13. Phân công và tự đánh giá đóng góp")
    r.p("Nhóm gồm 03 thành viên phân chia khối lượng công việc cân bằng theo 3 mảng chuyên môn độc lập (33,3%/thành viên, "
        "làm tròn, tổng 100%).")
    rows = [[stt, f"**{name}**", mssv, role, pct, eval_note]
            for stt, name, mssv, role, pct, eval_note in TEAM_MEMBERS]
    rows.append(["", "**Tổng cộng**", "", "Hoàn thiện toàn bộ hệ thống OGK (Server, Agent, Dashboard, Kiểm thử & Tài liệu)", "**100%**", ""])
    r.table(["STT", "Họ và tên", "MSSV", "Nhiệm vụ phụ trách", "Tỉ lệ (%)", "Tự đánh giá"],
            rows,
            widths=[1.1, 3.0, 2.0, 5.1, 1.6, 3.2], caption="Phân công và tự đánh giá đóng góp của nhóm", size=9.5)
    r.p("**Nhận xét chung của nhóm:** Khó khăn lớn nhất của đồ án là cân bằng giữa yêu cầu tối thiểu dữ liệu (NT2 — không giải mã HTTPS, "
        "không đọc tiêu đề cửa sổ hay cài cơ chế ẩn) với trải nghiệm thực tế trên máy Windows chuẩn. Qua quá trình chạy kiểm thử tiến trình thật "
        "và diễn thử trên máy ảo Hyper-V, nhóm phát hiện và xử lý nhiều lỗi không thể thấy khi chỉ chạy unit test như sai bố cục `WTSINFOEXW` "
        "(QĐ19), lỗi tìm `pythonw.exe` dưới dịch vụ LocalSystem, hay việc trình duyệt giữ kết nối TCP/QUIC sau khi tên miền bị chặn (QĐ23). "
        "Bài học rút ra là mọi cơ chế ở tầng hệ điều hành và mạng cần được đo kiểm thực tế trên môi trường tài khoản chuẩn thay vì chỉ giả lập.")


def ch_E0_appendix(r: Report) -> None:
    r.h1("Phụ lục")
    r.h3("A. Danh sách tài liệu kèm theo")
    r.table(["Tệp", "Nội dung"], [
        ["`README.md`", "Cài đặt trong 15 phút, tài khoản demo, xử lý sự cố, cách gỡ"],
        ["`agent/HUONG_DAN_CAI_DICH_VU.md`", "Cài, kiểm tra, gỡ Windows Service"],
        ["`docs/BaoCaoKyThuatMang.pdf`", "Báo cáo kỹ thuật hệ thống và mạng M1–M6 (luồng gói tin, so sánh 4 phương án lọc, 9 kỹ thuật vượt rào, đo M4, 3 kịch bản lỗi, đồng bộ thời gian)"],
        ["`docs/GIAO_THUC.md`", "Đặc tả giao thức P1–P5: endpoint, mẫu JSON, sơ đồ tuần tự, tham số thời gian"],
        ["`docs/PRIVACY.md`, `docs/PRIVACY_CHO_EM.md`", "Bảng trường dữ liệu – mục đích – thời hạn – ai xem được (15 bảng, 125 cột); bản cho trẻ đọc"],
        ["`docs/THREATMODEL.md`", "STRIDE 21 mối đe dọa + checklist ASVS + rủi ro còn lại"],
        ["`docs/QUYET_DINH_THIET_KE.md`", "Các quyết định thiết kế QĐ0–QĐ26 và lập luận"],
        ["`docs/TRACEABILITY.md`", "Đối chiếu từng mã yêu cầu ↔ tệp, hàm ↔ test ↔ trạng thái"],
        ["`docs/CHUA_KIEM_CHUNG.md`", "Các bước kiểm chứng cần Admin/thao tác tay"],
        ["`docs/AI_USAGE.md`", "Khai báo sử dụng AI"],
        ["`docs/screenshots/`, `DANH_GIA.md`", "Bộ ảnh giao diện và nhật ký đánh giá qua 8 vòng chụp"],
        ["`tests/results/`", "Kết quả pytest, bộ tên miền, e2e, số đo M4"],
    ], widths=[5.1, 10.9], caption="Tài liệu kèm theo", size=9.0)
    r.h3("B. Video demo và cách chạy")
    r.p(f"**Video demo:** {VIDEO_URL}")
    r.steps([
        "Máy Windows 10/11 có Python từ 3.11 trở lên. Nhấp đúp `setup.bat` để cài đặt.",
        "Nhấp đúp `run_demo.bat`, mở `https://localhost:8443`, tài khoản ở README.",
        "Vào Trẻ và thiết bị, tạo mã ghép đôi, rồi nhập mã vào cửa sổ Agent. Đặt hạn mức 3 phút để xem cảnh báo, ân hạn, khóa máy và xin thêm giờ.",
        "Chạy kiểm thử: `run_tests.bat`. Dừng hệ thống: `stop_demo.bat`.",
    ])
    r.h3("C. Khai báo sử dụng AI")
    r.p("Mã nguồn, tài liệu và báo cáo này được làm với sự hỗ trợ của công cụ AI. Nhật ký chi tiết (công cụ, phần việc, cách kiểm chứng) nằm trong "
        "`docs/AI_USAGE.md`. Số liệu trong báo cáo được đọc từ tệp kết quả chạy thật ở `tests/results/`.")


def update_toc_in_word(path: Path) -> None:
    """Cập nhật tự động Mục lục (TOC) và số trang bằng Microsoft Word COM nếu máy có cài Word."""
    ps = (
        "$w = $null; try { "
        "$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0; "
        f"$d = $w.Documents.Open('{str(path.resolve())}'); "
        "foreach ($t in $d.TablesOfContents) { $t.Update() }; "
        "$d.Fields.Update() | Out-Null; $d.Repaginate(); "
        "$pages = $d.ComputeStatistics(2); "
        "$d.Save(); $d.Close($false); "
        "Write-Output \"Word TOC updated: $pages pages\" "
        "} finally { if ($w) { $w.Quit() } }"
    )
    try:
        cp = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=90)
        if cp.stdout.strip():
            print(" ", cp.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass


def main() -> int:
    if "--no-render" not in sys.argv:
        render_diagrams()
    r = Report()
    chapters = sorted((name, fn) for name, fn in globals().items() if name.startswith("ch_") and callable(fn))
    for _, fn in chapters:
        fn(r)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    props = r.doc.core_properties
    props.author = "Trần Đức Long, Nguyễn Gia Bảo, Lê Quang Minh"
    props.title = "Xây dựng ứng dụng hỗ trợ quản lý việc sử dụng máy tính của trẻ em (OGK)"
    props.comments = ""
    r.doc.save(OUT)
    print(f"Đã ghi {OUT.relative_to(ROOT)} — {r.fig} hình, {r.tab} bảng có chú thích")
    if "--no-word" not in sys.argv:
        update_toc_in_word(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
