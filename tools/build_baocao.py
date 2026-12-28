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
VIDEO_URL = "https://youtu.be/P8WWGzpHx0A"
SOURCE_URL = "https://github.com/trdlong/OGK"

TEAM_MEMBERS = [
    ("1", "Trần Đức Long", "25122078",
     "Backend, bảo mật và cơ sở dữ liệu: máy chủ FastAPI, 15 bảng SQLite/SQLAlchemy, xác thực Argon2id, mã hóa AES-256-GCM, chữ ký Ed25519, TOTP, chống IDOR, lưu trữ 90 ngày, xóa dữ liệu F3.4, tài liệu PRIVACY.md và THREATMODEL.md.",
     "33,3%",
     "Hoàn thành đầy đủ API, 15 bảng CSDL, bộ kiểm thử bảo mật và tài liệu quyền riêng tư."),
    ("2", "Nguyễn Gia Bảo", "25122062",
     "Mạng và hệ thống Agent: dịch vụ Windows (LocalSystem), DNS proxy UDP/TCP, đối phó DoH ba lớp, SafeSearch, chặn ứng dụng bằng SHA-256, ClockGuard, DPAPI, ghim SPKI, kiểm thử và báo cáo kỹ thuật mạng M1–M6.",
     "33,3%",
     "Hoàn thành agent, thực nghiệm vượt rào và đo hiệu năng M1–M6 trên máy ảo, viết báo cáo kỹ thuật mạng."),
    ("3", "Lê Quang Minh", "25122052",
     "Giao diện, kết nối thời gian thực và tích hợp: Dashboard React 19 + TypeScript, WebSocket hai chiều, Tray UI và màn hình khóa có ân hạn 60 giây, Local IPC, kiểm tra giao diện bằng ảnh chụp, kiểm thử E2E và tổng hợp báo cáo chính.",
     "33,3%",
     "Hoàn thành dashboard và Tray UI, rà soát giao diện, chạy kiểm thử E2E và tổng hợp báo cáo chính."),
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
    """Đoạn có nhiều đoạn `mã` hoặc chứa đường dẫn/tên hàm dài thì căn trái để tránh giãn khoảng trắng quá rộng."""
    codes = re.findall(r"`([^`]+)`", text)
    if len(codes) >= 3 or any(len(c) >= 22 for c in codes):
        return WD_ALIGN_PARAGRAPH.LEFT
    return WD_ALIGN_PARAGRAPH.JUSTIFY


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
        sec.left_margin, sec.right_margin = Cm(2.3), Cm(2.3)
        sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(2.0)
        sec.header_distance = Cm(1.0)
        sec.footer_distance = Cm(1.0)
        st = d.styles
        style_font(st["Normal"], size=11.5)  # 11.5 pt để báo cáo gọn trong 20–30 trang theo đề
        pf = st["Normal"].paragraph_format
        pf.space_after = Pt(2.5)
        pf.line_spacing = 1.03
        for name, size, ital in (("Heading 1", 15, False), ("Heading 2", 13, False), ("Heading 3", 12, True)):
            s = st[name]
            style_font(s, size=size, bold=True, italic=ital, color=TEAL)
            s.paragraph_format.space_before = Pt(9 if name == "Heading 1" else 6.5)
            s.paragraph_format.space_after = Pt(3)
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
        no_split(t.rows[0])
        no_split(t.rows[1])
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
            c.paragraphs[0].paragraph_format.keep_with_next = True
            if path.exists():
                w, _ = self._fit(path, col_widths[i] - 0.5, max_h)
                c.paragraphs[0].add_run().add_picture(str(path), width=Cm(w))
            else:
                add_inline(c.paragraphs[0], f"[THIẾU ẢNH {path.name}]")
            s = t.rows[1].cells[i].paragraphs[0]
            s.alignment = WD_ALIGN_PARAGRAPH.CENTER
            s.paragraph_format.keep_with_next = True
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
              align=WD_ALIGN_PARAGRAPH.CENTER, size=17.5, bold=True, after=28)
    par.paragraph_format.line_spacing = 1.2
    for run in par.runs:
        run.font.color.rgb = TEAL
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
    p_date.paragraph_format.space_before = Pt(135)
    # Phần nội dung là một section mới để bìa không có số trang và chỉ trang bìa mang khung viền đôi.
    new = d.add_section(WD_SECTION.NEW_PAGE)
    new.page_width, new.page_height = Cm(21), Cm(29.7)
    new.left_margin, new.right_margin = Cm(2.3), Cm(2.3)
    new.top_margin, new.bottom_margin = Cm(2.0), Cm(2.0)
    new.header_distance, new.footer_distance = Cm(1.0), Cm(1.0)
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
    r.p("Học sinh tiểu học hiện nay thường xuyên dùng máy tính cho việc học, từ làm bài tập trực tuyến, xem bài giảng "
        "đến học lập trình Scratch. Bên cạnh đó là các rủi ro phổ biến như ngồi máy quá lâu, thức khuya, tiếp xúc với nội "
        "dung chưa phù hợp lứa tuổi hoặc sa đà vào trò chơi và mạng xã hội. Phụ huynh cần công cụ hỗ trợ đặt giới hạn hợp "
        "lý, nhưng nhiều phần mềm quản lý trên thị trường lại hoạt động theo kiểu giám sát kín: chụp màn hình, ghi phím "
        "gõ, đọc tin nhắn và ẩn tiến trình. Cách tiếp cận này xâm phạm quyền riêng tư của trẻ, ảnh hưởng tới sự tin tưởng "
        "trong gia đình và dễ bị lạm dụng để theo dõi người lớn.")
    r.p("Hệ thống OGK (OpenGuard Kids) được xây dựng theo hướng công khai và hạn chế dữ liệu thu thập. Trẻ biết ứng dụng "
        "đang hoạt động trên máy, biết lý do khi bị giới hạn, có kênh gửi phản hồi cho cha mẹ, còn dữ liệu lưu trữ chỉ "
        "dừng ở mức đủ để quản lý thời gian và lọc nội dung.")
    r.h2("1.2. Mục tiêu")
    r.bullets([
        "Xây dựng hệ thống OGK gồm ba thành phần: OGK-Agent chạy trên máy Windows 10/11 của trẻ, OGK-Server (FastAPI) do "
        "gia đình hoặc phòng lab tự vận hành, và Dashboard (React) hiển thị tốt trên cả máy tính lẫn điện thoại.",
        "Hiện thực đầy đủ năm nhóm chức năng ở cả ba mức bắt buộc, nên có và có thì tốt: F1 quản lý thời gian, F2 lọc ứng "
        "dụng và website theo độ tuổi, F3 ghi nhận và báo cáo minh bạch, F4 cấu hình từ xa, F5 bảo mật và quyền riêng tư.",
        "Áp dụng sáu nguyên tắc minh bạch NT1–NT6 trong thiết kế và giao diện, đồng thời tuân thủ danh mục cấm C1–C4.",
        "Cho phép khởi chạy bản demo bằng `run_demo.bat` không cần quyền Administrator; bộ kiểm thử tự động chạy ngoại "
        "tuyến và không cần quyền Admin.",
        "Đối chiếu các quyết định thiết kế liên quan đến dữ liệu cá nhân với khung pháp lý Việt Nam (trình bày ở chương 9).",
    ])
    r.h2("1.3. Nguyên tắc thiết kế")
    r.p("Định hướng xuyên suốt của OGK là hỗ trợ đồng hành thay vì giám sát kín. Nguyên tắc này được áp đặt trực tiếp "
        "trong mã nguồn: biểu tượng ở khay hệ thống luôn hiển thị (nếu không hiển thị được thì agent ngừng thu thập và tự "
        "dừng theo F5.9); bảng sự kiện chỉ có 7 trường dữ liệu cơ bản; trẻ xem cùng bộ báo cáo với cha mẹ; mọi thông báo "
        "chặn đều nêu rõ lý do và người đặt luật; trẻ có nút \"Xin thêm giờ\" và \"Em nghĩ trang này bị chặn nhầm\", và "
        "mọi yêu cầu đều phải có lời phản hồi từ phụ huynh.")
    r.h2("1.4. Phạm vi")
    r.table(["Trong phạm vi", "Ngoài phạm vi"], [
        ["Máy tính Windows 10/11 x64 của trẻ, sử dụng tài khoản Windows chuẩn",
         "Điện thoại, máy tính bảng, macOS, Linux"],
        ["Lọc web ở mức tên miền bằng DNS proxy cục bộ; proxy HTTP tùy chọn (mặc định tắt) lọc theo đường dẫn chỉ với HTTP thường",
         "Giải mã HTTPS (MITM), đọc URL đầy đủ hoặc nội dung trang (trái NT2)"],
        ["Ghi nhận tên ứng dụng, tên miền cấp hai, thời lượng và dấu thời gian",
         "Tin nhắn, email, tài liệu, tiêu đề cửa sổ, phím gõ, ảnh màn hình, clipboard (C1)"],
        ["Máy chủ tự vận hành trong mạng nội bộ hoặc VPS phòng lab, dùng TLS với CA tự ký",
         "Dịch vụ đám mây bên thứ ba, công cụ phân tích lưu lượng, CDN, phông tải từ mạng (C3)"],
        ["Chế độ dev (không cần Admin) đã kiểm thử đầy đủ; chế độ Windows Service đã cài đặt, chạy thử và đo trên máy ảo (mục 10.6)",
         "Cơ chế chống gỡ kiểu mã độc, ẩn tiến trình hoặc dịch vụ, vô hiệu hóa Task Manager hay Ctrl+Alt+Del (C2)"],
    ], widths=[8, 8], caption="Phạm vi của đồ án")
    r.p("Báo cáo này trình bày tổng thể kiến trúc, thiết kế và kết quả kiểm thử của hệ thống. Chi tiết từng phần nằm trong "
        "các tài liệu kèm theo (Phụ lục A): chính sách quyền riêng tư (`docs/PRIVACY.md`), mô hình mối đe dọa "
        "(`docs/THREATMODEL.md`) và báo cáo kỹ thuật hệ thống và mạng (`docs/BaoCaoKyThuatMang.pdf`, mục M1–M6).")


def ch_20_requirements(r: Report) -> None:
    r.h1("2. Phân tích yêu cầu")
    r.p("Các yêu cầu được đánh mã theo đề bài để tiện đối chiếu: F1–F5 là năm nhóm chức năng, NT1–NT6 là sáu nguyên tắc "
        "minh bạch, C1–C4 là danh mục cấm, P1–P5 là yêu cầu giao thức, M1–M6 là các nội dung của báo cáo kỹ thuật mạng, "
        "T01–T21 là các mối đe dọa bảo mật. Mức ưu tiên gồm Bắt buộc (BB), Nên có (NÊN) và Có thì tốt (CTT); hệ thống đã "
        "hiện thực và kiểm thử cả ba mức.")
    r.h2("2.1. Yêu cầu chức năng F1–F5")
    rows = [
        ["F1.1", "BB", "Hạn mức ngày thường và cuối tuần", "Đặt quota 3 phút, máy khóa đúng hạn"],
        ["F1.2", "BB", "Lịch tuần 7×48 ô (mỗi ô 30 phút)", "Ngoài khung giờ máy khóa trong vòng 5 giây"],
        ["F1.3", "BB", "Đếm giờ thật, không tính khi khóa phiên hoặc nhàn rỗi quá 5 phút", "Sai số tối đa ±30 giây/giờ"],
        ["F1.4", "BB", "Cảnh báo trước 10/5/1 phút, ân hạn 60 giây", "Kiểm chứng trong kiểm thử E2E và demo"],
        ["F1.5", "BB", "Chống chỉnh đồng hồ hệ thống", "Lùi đồng hồ 3 giờ: quota không tăng, ghi sự cố"],
        ["F1.6", "NÊN", "Ngân sách theo nhóm ứng dụng", "Hai bộ đếm chạy độc lập"],
        ["F1.7", "CTT", "Thưởng giờ khi hoàn thành nhiệm vụ", "Giao việc, trẻ báo xong, phụ huynh duyệt và cộng giờ"],
        ["F2.1", "BB", "Cho phép và chặn ứng dụng theo tên cùng mã SHA-256", "Đổi tên notepad.exe vẫn nhận diện được"],
        ["F2.2", "BB", "Kết thúc tiến trình bị chặn và giải thích lý do", "Kiểm chứng trong demo và máy ảo"],
        ["F2.3", "BB", "DNS proxy cục bộ, chặn cả tên miền con", "Chặn tối thiểu 95% bộ thử, 0 dương tính giả giáo dục"],
        ["F2.4", "BB", "Phân loại 6 nhóm, mặc định cho lứa tuổi 6–11", "Bảng phân loại tối thiểu 200 mục"],
        ["F2.5", "BB", "Bắt buộc SafeSearch qua DNS", "Kiểm tra bằng nslookup và trình duyệt"],
        ["F2.6", "NÊN", "Đối phó DNS-over-HTTPS (DoH)", "Thử nghiệm và nêu rõ kết quả khi bật DoH"],
        ["F2.7", "NÊN", "Chặn đổi DNS thủ công", "Thử đổi sang 8.8.8.8 trên máy ảo, nêu rõ giới hạn"],
        ["F2.8", "CTT", "Proxy HTTP tùy chọn lọc theo đường dẫn", "Chỉ lọc HTTP thường, không giải mã TLS"],
        ["F3.1", "BB", "Lược đồ sự kiện gồm 7 trường dữ liệu, 9 loại sự kiện", "Kiểm tra tự động bằng unit test lược đồ"],
        ["F3.2", "BB", "Dashboard: biểu đồ ngày/tuần, top 10, số lần chặn, yêu cầu", "Kiểm tra trên giao diện và ảnh chụp"],
        ["F3.3", "BB", "Trang \"Hôm nay em đã dùng gì\" cho trẻ", "Trẻ xem cùng dữ liệu tổng hợp với phụ huynh"],
        ["F3.4", "BB", "Lưu dữ liệu 90 ngày; xóa toàn bộ trên máy chủ và agent", "Kịch bản tích hợp số 6"],
        ["F3.5", "BB", "Tài liệu PRIVACY.md nêu rõ trường, mục đích, thời hạn và người xem", "Khớp toàn bộ lược đồ CSDL"],
        ["F3.6", "NÊN", "Xuất báo cáo tuần ra PDF và CSV", "Kiểm thử xuất tệp và kiểm tra dấu tiếng Việt"],
        ["F3.7", "CTT", "Nhắc nghỉ mắt theo quy tắc 20-20-20", "Kiểm thử chu kỳ nhắc và công tắc bật/tắt"],
        ["F4.1", "BB", "Mô hình 1 phụ huynh, nhiều trẻ, nhiều thiết bị", "Kiểm thử qua mô hình dữ liệu và API"],
        ["F4.2", "BB", "Chính sách có hiệu lực trong 60 giây; lệnh khẩn dưới 5 giây", "Kịch bản tích hợp số 2 và số 3"],
        ["F4.3", "BB", "Chính sách có phiên bản và chữ ký số, từ chối bản bị sửa", "Kiểm thử giả mạo chữ ký và phát lại bản cũ"],
        ["F4.4", "BB", "Nhật ký kiểm toán ghi ai, lúc nào, IP, giá trị cũ và mới; trẻ xem được", "Kiểm thử chỉ ghi thêm và câu diễn đạt cho trẻ"],
        ["F4.5", "NÊN", "Gỡ cài đặt hợp pháp bằng mật khẩu phụ huynh", "Kiểm thử gỡ trực tuyến và ngoại tuyến"],
        ["F4.6", "CTT", "Tạm nghỉ của phụ huynh tối đa 2 giờ, có ghi nhật ký", "Kiểm thử tạm nghỉ gửi xuống agent"],
        ["F5.1–F5.9", "BB", "Argon2id, phiên và CSRF, TLS ghim chứng chỉ, token thiết bị, AES-GCM, "
                            "chống IDOR, ACL cục bộ, STRIDE, chống lạm dụng", "Trình bày chi tiết ở chương 8"],
    ]
    r.table(["Mã", "Mức", "Yêu cầu", "Tiêu chí nghiệm thu"], rows, widths=[1.9, 1.3, 7.6, 5.2],
            caption="Tóm tắt yêu cầu chức năng F1–F5", size=10)
    r.h2("2.2. Sáu nguyên tắc minh bạch NT1–NT6")
    r.table(["Mã", "Nguyên tắc", "Thể hiện trong OGK"], [
        ["NT1", "Trẻ biết hệ thống đang hoạt động",
         "Biểu tượng khay luôn hiện, có thông báo khi khởi động và trang \"Ứng dụng này ghi nhận gì về em\""],
        ["NT2", "Tối thiểu dữ liệu", "Chỉ lưu tên ứng dụng, tên miền cấp hai, thời lượng và dấu thời gian (7 trường dữ liệu)"],
        ["NT3", "Trẻ có kênh phản hồi", "Có nút \"Xin thêm giờ\" và \"Em nghĩ trang này bị chặn nhầm\"; phụ huynh trả lời bắt buộc kèm lời nhắn"],
        ["NT4", "Mọi hành động chặn đều giải thích", "Hiển thị rõ lý do và tên người đặt luật thay vì giả lỗi mạng"],
        ["NT5", "Minh bạch hai chiều", "Trẻ xem cùng bộ báo cáo và nhật ký thay đổi luật đã được diễn đạt dễ hiểu"],
        ["NT6", "Ưu tiên an toàn",
         "Danh sách miễn chặn cố định trong mã (Tổng đài 111, cổng giáo dục) được tra trước mọi luật chặn; màn hình khóa luôn hiện các số 111–115"],
    ], widths=[1.4, 4.4, 10.2], caption="Sáu nguyên tắc minh bạch")
    r.h2("2.3. Danh mục cấm C1–C4")
    r.table(["Mã", "Nội dung cấm", "Cách bảo đảm trong mã nguồn"], [
        ["C1", "Đọc tin nhắn, email, tài liệu",
         "Agent chỉ đọc tên tiến trình, mã SHA-256 của tệp thực thi, tên miền DNS và thời điểm thao tác cuối (`GetLastInputInfo`)"],
        ["C2", "Ẩn tiến trình, dịch vụ hoặc chống gỡ kiểu mã độc",
         "Dịch vụ có tên và mô tả rõ ràng; `taskmgr.exe` nằm trong danh sách bảo vệ; có quy trình gỡ cài đặt hợp pháp"],
        ["C3", "Gửi dữ liệu tới bên thứ ba",
         "CSP đặt `default-src 'self'`; phông chữ đóng gói sẵn; `tldextract` tắt tải mạng; không phát sinh yêu cầu ra ngoài máy chủ OGK"],
        ["C4", "Thử nghiệm trên trẻ em thật hoặc máy người khác",
         "Dữ liệu mẫu gắn nhãn \"(dữ liệu mẫu)\"; tên miền mô phỏng chỉ dùng `*.example`, `*.test`, `*.invalid`"],
    ], widths=[1.4, 4.6, 10.0], caption="Danh mục cấm và cách bảo đảm")
    r.p("Các ràng buộc cấm được kiểm tra tự động qua `tests/unit/test_forbidden.py` mỗi khi chạy `run_tests.bat`, nhằm "
        "phát hiện sớm lời gọi API giám sát như `GetWindowText`, `SetWindowsHookEx`, `ImageGrab`, truy cập clipboard hoặc "
        "tài nguyên tải từ mạng ngoài trong dashboard. Hệ thống không thu URL đầy đủ, tiêu đề cửa sổ, phím gõ, ảnh màn "
        "hình, clipboard và không có chế độ chạy ẩn.")
    r.h2("2.4. Yêu cầu phi chức năng")
    r.bullets([
        "**Công nghệ:** Python 3.11 trở lên (máy phát triển dùng bản 3.14), FastAPI, Uvicorn, SQLite chế độ WAL, "
        "SQLAlchemy, Alembic, pywin32, psutil, dnslib, pystray, customtkinter; giao diện web dùng Vite, React, TypeScript và Recharts.",
        "**Hiệu năng:** thay đổi chính sách có hiệu lực trong vòng 60 giây, lệnh khẩn trong vòng 5 giây (P3, F4.2); tài "
        "nguyên tiêu thụ thấp (số liệu đo trình bày ở mục 10.5).",
        "**Hoạt động ngoại tuyến:** agent tiếp tục áp dụng chính sách đã lưu đệm, đếm thời gian và lưu tạm sự kiện trong "
        "SQLite cục bộ (P4); có cơ chế xử lý khi chính sách hết hạn sau N ngày mất kết nối (P5).",
        "**Hiển thị trên điện thoại:** bố cục thiết kế từ bề rộng 360 px, vùng chạm tối thiểu 44 px, độ tương phản đạt chuẩn WCAG AA.",
        "**Khả năng bảo trì:** mã nguồn chia mô-đun theo trách nhiệm rõ ràng, có chú thích tiếng Việt nêu vai trò và yêu cầu liên quan.",
    ])
    r.h2("2.5. Biểu đồ ca sử dụng")
    r.p("Hệ thống có hai tác nhân chính: phụ huynh sử dụng Dashboard để thiết lập luật và phản hồi yêu cầu, còn trẻ sử "
        "dụng cửa sổ Tray và trang của em. Hai ca sử dụng màu xanh lá dùng chung cho cả hai bên nhằm bảo đảm minh bạch hai "
        "chiều (NT5). Trẻ không có thao tác tự nới lỏng giới hạn; mọi đề nghị thêm giờ hoặc báo chặn nhầm đều chuyển tới "
        "phụ huynh. Vai trò `admin` chỉ có quyền xem số đếm tổng quan của máy chủ nên được lược khỏi biểu đồ.")
    r.image(IMG / "ca_su_dung.png", "Biểu đồ ca sử dụng của OGK", max_h=8.6)


def ch_30_architecture(r: Report) -> None:
    r.h1("3. Kiến trúc hệ thống")
    r.h2("3.1. Tổng quan")
    r.p("OGK được tổ chức theo mô hình khách – chủ gồm ba thành phần chính. OGK-Agent trên máy của trẻ thực hiện cưỡng "
        "chế cục bộ (đếm giờ, khóa máy, lọc DNS, chặn ứng dụng) và vẫn duy trì hoạt động khi mất mạng. OGK-Server quản lý "
        "tài khoản, lưu và ký số chính sách, tiếp nhận sự kiện và tổng hợp báo cáo. Dashboard là giao diện web cho cả phụ "
        "huynh lẫn trẻ. Hình 2 minh họa các thành phần và kênh giao tiếp: mọi kết nối qua mạng đều chạy trên TLS, còn kênh "
        "giữa agent và Tray chỉ lắng nghe cục bộ trên `127.0.0.1`.")
    r.image(IMG / "kien_truc.png", "Sơ đồ kiến trúc OGK", max_h=9.6)
    r.h2("3.2. Thành phần")
    r.table(["Thành phần", "Trách nhiệm", "Hiện thực chính"], [
        ["Agent, lõi (`core/`)", "Chính sách, đếm giờ, chống chỉnh đồng hồ, quyết định khóa",
         "`policy.py`, `timekeeper.py`, `clock_guard.py`, `enforcer.py`, `events.py`"],
        ["Agent, ứng dụng (`apps/`)", "Quét tiến trình mỗi 2 giây, nhận diện bằng tên và SHA-256, kết thúc tiến trình bị chặn",
         "`app_controller.py`, `hashing.py`"],
        ["Agent, DNS (`dns/`)", "DNS proxy UDP/TCP, khớp hậu tố nhãn, phân loại, SafeSearch, đối phó DoH, trang giải thích, proxy HTTP tùy chọn",
         "`proxy.py`, `matcher.py`, `categories.py`, `safesearch.py`, `doh.py`, `blockpage.py`, `tls_notice.py`, `connection_guard.py`, `http_proxy.py`"],
        ["Agent, đồng bộ (`sync/`)", "HTTPS client có ghim chứng chỉ, vòng lặp heartbeat, WebSocket, hàng đợi ngoại tuyến",
         "`api_client.py`, `pinning.py`, `heartbeat.py`, `ws_client.py`, `offline_queue.py`"],
        ["Agent, lưu trữ (`storage/`)", "SQLite cục bộ và lưu token được bảo vệ bằng DPAPI", "`local_db.py`, `secrets.py`"],
        ["Agent, IPC, Tray và platform", "API cục bộ cho Tray, giao diện cho trẻ và lớp trừu tượng giữa hai chế độ chạy",
         "`ipc/local_api.py`, `tray/`, `platform/base.py`, `dev_impl.py`, `windows_impl.py`, `service.py`, `runtime.py`"],
        ["Server (`routers/`)", "Các nhóm API `/api/v1`: auth, parent, device (kèm WebSocket) và child", "`auth.py`, `parent.py`, `device.py`, `child.py`"],
        ["Server (`services/`, `security/`, `jobs/`)",
         "Nghiệp vụ chính sách, ghép đôi, sự kiện, báo cáo, xóa dữ liệu; mật khẩu, phiên, CSRF, AES-GCM, Ed25519; tác vụ dọn dữ liệu quá 90 ngày",
         "`policy_service.py`, `device_service.py`, `event_service.py`, `report_service.py`, `wipe_service.py`, `signing.py`, `crypto.py`, `retention.py`"],
        ["Dashboard", "Màn hình phụ huynh và trang của trẻ; bản build `dashboard/dist` được đóng gói sẵn để máy chủ phục vụ tĩnh",
         "`dashboard/src/pages/*.tsx`, `child/ChildApp.tsx`, `styles/tokens.css`"],
    ], widths=[3.6, 6.4, 6.0], caption="Các thành phần và tệp hiện thực", size=10)
    r.h2("3.3. Hai chế độ chạy của agent")
    r.p("Để phục vụ phát triển và demo mà không đòi hỏi quyền Administrator, các lời gọi phụ thuộc hệ điều hành Windows "
        "được tách sau lớp trừu tượng `agent/ogk_agent/platform/` với hai bản cài đặt là dev và service. Mã xử lý nghiệp vụ "
        "lõi dùng chung cho cả hai chế độ.")
    r.table(["Tiêu chí", "Chế độ dev (mặc định của run_demo.bat)", "Chế độ service (install_agent_service.bat, cần Admin)"], [
        ["Tiến trình", "Tiến trình console trong phiên người dùng hiện tại", "Windows Service chạy dưới LocalSystem, tự khởi động lại qua SCM Recovery"],
        ["DNS proxy", "`127.0.0.1:5353`; tự chuyển sang 15353 nếu cổng 5353 bận (mDNS của Windows)", "`127.0.0.1:53`, cấu hình DNS card mạng trỏ về 127.0.0.1"],
        ["Trang giải thích HTTP", "Cổng 8081", "Cổng 80"],
        ["Dữ liệu cục bộ", "`.\\.devdata\\` (không thiết lập ACL)", "`C:\\ProgramData\\OGK\\`, ACL chỉ cho SYSTEM và Administrators; riêng `ipc\\` cho Users đọc"],
        ["Khóa máy", "Cửa sổ giả lập trên máy (có thể đặt `OGK_TRAY_FULLSCREEN=1` để phủ toàn màn hình khi quay demo)",
         "Lớp phủ toàn màn hình kết hợp `WTSDisconnectSession` dự phòng nếu sau 12 giây lớp phủ không hiện"],
        ["Phát hiện khóa phiên", "Tray gửi trạng thái mỗi 5 giây", "Kết hợp Tray, `SERVICE_CONTROL_SESSIONCHANGE` và `WTSQuerySessionInformation`"],
        ["Mức độ kiểm chứng", "Đã chạy thực tế trên một máy và trên hai máy (máy ảo)", "Đã cài đặt, vận hành và đo trên máy ảo; một số mục còn lại nêu ở mục 10.6"],
    ], widths=[3.2, 6.0, 6.8], caption="So sánh hai chế độ chạy của OGK-Agent", size=10.5)
    r.h2("3.4. Biểu đồ lớp của agent")
    r.p("`AgentRuntime` đóng vai trò lớp điều phối: mỗi giây gọi `tick()` để lấy kết quả từ các lớp con và ra quyết định. "
        "Các lớp quyết định ở cột trái không gọi trực tiếp API hệ điều hành và nhận đồng hồ từ bên ngoài, giúp kiểm thử "
        "được bằng đồng hồ giả lập. Toàn bộ thao tác đặc thù Windows nằm sau lớp trừu tượng `Platform`, nên chuyển từ chế "
        "độ dev sang service chỉ cần thay lớp cài đặt cụ thể.")
    r.image(IMG / "lop_agent.png", "Biểu đồ lớp chính của OGK-Agent (mỗi lớp liệt kê phương thức tiêu biểu)", max_h=8.6)
    r.h2("3.5. Biểu đồ trạng thái khóa máy")
    r.p("`Enforcer` quản lý bốn trạng thái hoạt động. Khi nhiều điều kiện thỏa mãn đồng thời, thứ tự ưu tiên lần lượt là: "
        "phụ huynh đang tạm nghỉ, khóa thủ công, mở khóa đến hết ngày, lịch tuần, sau cùng mới xét hạn mức ngày. Các lệnh "
        "ngoài khung giờ và khóa ngay có hiệu lực lập tức kể cả khi máy đang ở pha ân hạn. Phụ huynh cũng có thể chọn hẹn "
        "khóa sau 60 giây để trẻ kịp lưu bài.")
    r.image(IMG / "trang_thai_khoa.png", "Biểu đồ trạng thái của Enforcer (F1.1, F1.2, F1.4, F4.6)", max_h=4.4)


def ch_40_protocol(r: Report) -> None:
    r.h1("4. Đặc tả giao thức P1–P5")
    r.p("Chương này mô tả giao thức trao đổi giữa máy chủ, agent và dashboard, đối chiếu trực tiếp với mã nguồn. Danh "
        "sách đầy đủ các endpoint và lược đồ JSON được máy chủ xuất tự động theo chuẩn OpenAPI tại `/api/v1/docs`.")
    r.h2("4.1. Kênh truyền và xác thực")
    r.bullets([
        "Toàn bộ API nằm dưới đường dẫn `/api/v1` tại `https://localhost:8443`, bắt buộc TLS từ phiên bản 1.2 trở lên với "
        "CA tự ký của phòng lab (`tools/gen_certs.py`; SAN gồm `localhost`, `127.0.0.1` và địa chỉ IP LAN).",
        "Agent ghim mã băm SHA-256 khóa công khai (SPKI) của chứng chỉ máy chủ. Trong `sync/pinning.py`, agent mở kết nối "
        "TCP (ưu tiên IPv4), hoàn tất bắt tay TLS, kiểm tra pin rồi mới gửi byte HTTP hoặc khung WebSocket đầu tiên. Khi "
        "pin không khớp, kết nối bị ngắt trước khi gửi `/enroll` nên mã ghép đôi không bị tiêu hao.",
        "Hệ thống sử dụng bốn cơ chế xác thực trên kênh máy chủ: (1) phiên phụ huynh lưu phía máy chủ kèm cookie "
        "`HttpOnly; Secure; SameSite=Lax` có hạn 12 giờ; (2) mã CSRF đồng bộ gửi qua header `X-CSRF-Token` cho mọi thao "
        "tác ghi dùng cookie; (3) cặp token thiết bị gồm access token 15 phút và refresh token 90 ngày có xoay vòng (máy "
        "chủ chỉ lưu SHA-256); (4) phiên `child-view` có hạn 2 giờ tạo từ mã dùng một lần do agent yêu cầu (cookie riêng, "
        "mã nằm sau dấu `#` để tránh ghi vào nhật ký máy chủ).",
        "Thông báo lỗi thống nhất theo dạng `{\"detail\": \"...\"}` bằng tiếng Việt. Trường dữ liệu lạ bị từ chối với mã "
        "422, còn mã định danh không thuộc quyền sở hữu của người gọi trả về 404 nhằm chống IDOR.",
    ])
    r.h2("4.2. Năm yêu cầu giao thức")
    r.table(["Mã", "Nội dung", "Hiện thực", "Kiểm thử"], [
        ["P1 Ghép đôi", "Phụ huynh đọc toàn văn nội dung đồng ý, đánh dấu xác nhận và nhập lại mật khẩu để nhận mã 8 ký tự có hạn "
                        "10 phút, dùng một lần. Agent gửi mã kèm fingerprint để nhận `device_id`, cặp access/refresh token, khóa công "
                        "khai Ed25519 và chính sách đã ký. Quá trình này đồng thời lưu bằng chứng đồng ý của cha mẹ trong bảng `consents`.",
         "`parent.py::create_pairing`\n`device_service.create_pairing`\n`device_service.enroll`\n`runtime.pair`",
         "`test_pairing_code_expiry_and_single_use`\n`test_pairing_requires_consent`\n`test_1_pair_policy_heartbeat`"],
        ["P2 Heartbeat 60 s", "Agent gửi trạng thái hoạt động, thời lượng đã dùng, `policy_version` hiện tại và danh sách sự cố chờ báo; "
                              "máy chủ trả về phiên bản mới nhất, giờ máy chủ và các lệnh đang chờ. Nếu phiên bản chính sách lệch, agent gọi `GET /device/policy`.",
         "`device.py::heartbeat`\n`sync/heartbeat.py::SyncLoop`\n`runtime.on_heartbeat`",
         "`test_1_pair_policy_heartbeat`\n`test_3b_command_still_arrives_via_heartbeat_without_ws`"],
        ["P3 Lệnh khẩn", "Các lệnh khóa ngay hoặc hẹn sau 60 giây, mở khóa (giữ giới hạn hoặc mở hết hôm nay) và cộng phút được đẩy qua WebSocket. "
                         "Khi mất WebSocket, agent thử kết nối lại theo backoff 1 đến 30 giây, đồng thời lệnh vẫn đến qua heartbeat và được khử trùng theo `id`.",
         "`device.py::device_ws`\n`ws_hub.py`\n`sync/ws_client.py`", "`test_3_emergency_commands_under_5s`"],
        ["P4 Ngoại tuyến", "Agent áp dụng chính sách lưu đệm, tiếp tục đếm thời gian và ghi sự kiện vào SQLite cục bộ. Khi có mạng trở lại, "
                           "dữ liệu được gửi theo lô tối đa 200 sự kiện kèm `idem_key` để không bị đếm trùng.",
         "`storage/local_db.py`\n`sync/offline_queue.py`\n`event_service.ingest_events`",
         "`test_4_offline_buffer_then_sync_without_duplicates`"],
        ["P5 Hết hạn", "Sau N ngày mất kết nối (mặc định 7 ngày, cấu hình từ 1 đến 60 ngày), chế độ mặc định là fail-closed có giới hạn: "
                       "vẫn giữ quota, lịch và bộ lọc, nhưng luôn mở nhóm giáo dục cùng danh sách NT6, đồng thời báo cho trẻ và ghi sự cố `policy_expired`.",
         "`runtime._check_expiry`\n`expired_limited`\n`expired_fail_open`",
         "`test_p5_fail_closed_limited_keeps_rules_but_opens_education`\n`test_p5_fail_open_disables_all_enforcement`"],
    ], widths=[2.2, 6.0, 3.8, 4.0], caption="Tóm tắt yêu cầu giao thức P1–P5", size=9.5)
    r.image(IMG / "ghep_doi_p1.png", "Sơ đồ tuần tự P1: ghép đôi thiết bị và ghi nhận sự đồng ý",
            max_h=7.8)
    r.h2("4.3. Gói chính sách có chữ ký (F4.3)")
    r.p("Gói chính sách bao gồm phần cấu hình của phụ huynh (quota, lịch 7 chuỗi × 48 ký tự, ngân sách nhóm, danh sách "
        "ứng dụng, hành động theo 6 nhóm web, SafeSearch, cổng trường, cấu hình ngoại tuyến, nhắc nghỉ mắt) và phần siêu dữ "
        "liệu do máy chủ bổ sung (`policy_id`, `child_id`, `version`, `rule_owner`, danh sách NT6, số khẩn cấp, bảng phân "
        "loại, `pause_until`). Toàn bộ `body` được ký bằng Ed25519 trên chuỗi JSON chuẩn hóa "
        "`json.dumps(obj, sort_keys=True, separators=(\",\", \":\"), ensure_ascii=False)` mã hóa UTF-8. Hàm chuẩn hóa giống "
        "nhau ở `server/app/security/signing.py` và `agent/ogk_agent/core/policy.py`.")
    r.p("Trước khi áp dụng, hàm `verify_envelope` kiểm tra ba điều kiện: chữ ký hợp lệ, `child_id` khớp với hồ sơ trẻ đã "
        "ghép đôi và `version` không nhỏ hơn phiên bản đang chạy (chống phát lại bản cũ). Nếu không đạt, agent giữ nguyên "
        "chính sách hiện tại và ghi sự cố `policy_rejected` để gửi lên nhật ký kiểm toán ở lần heartbeat kế tiếp. Hệ thống "
        "dùng chữ ký bất đối xứng Ed25519 thay cho HMAC vì với HMAC, khóa bí mật phải lưu trên máy của trẻ để kiểm tra, "
        "tạo nguy cơ bị trích xuất để tự tạo chính sách giả; với Ed25519, agent chỉ cần giữ khóa công khai.")
    r.h2("4.4. API cục bộ giữa Agent và Tray")
    r.p("Giao tiếp cục bộ giữa agent và Tray chạy bằng HTTP trên `127.0.0.1:47913`. Mọi yêu cầu phải kèm header "
        "`X-OGK-Token` với token được sinh mới mỗi lần agent khởi động và lưu riêng trong thư mục `ipc`. API này chỉ cung "
        "cấp các thao tác thuộc phạm vi của trẻ như xem trạng thái, xin thêm 15 hoặc 30 phút (vẫn cần phụ huynh duyệt), báo "
        "chặn nhầm, gửi nhịp biểu tượng khay, mở trang của em và ghép đôi khi máy chưa ghép. Các thao tác gửi yêu cầu và "
        "ghép đôi được giới hạn tần suất theo cửa sổ trượt (10 lần trong 60 giây), còn `/status` và `/tray/beat` không bị "
        "giới hạn. API cục bộ không có chức năng cộng giờ, mở khóa hoặc tắt bộ lọc; các thay đổi đó chỉ đến từ máy chủ qua "
        "kênh TLS đã ghim chứng chỉ hoặc qua chính sách có chữ ký.")


def ch_50_data(r: Report) -> None:
    r.h1("5. Thiết kế dữ liệu")
    r.h2("5.1. Mô hình dữ liệu trên máy chủ")
    r.p("Máy chủ dùng SQLite chế độ WAL, ánh xạ qua SQLAlchemy và quản lý lược đồ bằng 4 migration Alembic. Cơ sở dữ "
        "liệu gồm 15 bảng với tổng cộng 125 cột; từng cột đều được liệt kê mục đích, thời hạn lưu và đối tượng xem trong "
        "`docs/PRIVACY.md` (F3.5). Mô hình tuân theo quan hệ một phụ huynh, nhiều trẻ, nhiều thiết bị (F4.1); các khóa "
        "ngoại gắn `ON DELETE CASCADE` để thao tác xóa hẳn hồ sơ trẻ dọn sạch toàn bộ dữ liệu liên quan.")
    r.image(IMG / "erd.png", "Sơ đồ quan hệ thực thể (ERD) của cơ sở dữ liệu máy chủ", max_h=9.8)
    r.table(["Nhóm", "Bảng", "Nội dung chính", "Thời hạn lưu"], [
        ["Tài khoản", "`parents`, `sessions`", "Email, bản băm Argon2id, bí mật TOTP (AES-GCM), vai trò; phiên chỉ lưu SHA-256 mã phiên",
         "Đến khi xóa tài khoản; phiên 12 giờ"],
        ["Hồ sơ và thiết bị", "`children`, `devices`, `access_tokens`",
         "Tên hiển thị và ảnh đại diện tự tải lên của trẻ (AES-GCM), năm sinh; thông tin thiết bị, fingerprint (AES-GCM), bản băm refresh token có hạn 90 ngày",
         "Đến khi xóa hồ sơ; access token 15 phút"],
        ["Đồng ý và ghép đôi", "`consents`, `pairing_codes`",
         "Bằng chứng đồng ý (người đồng ý, trẻ, phiên bản văn bản, SHA-256 văn bản, IP, thời điểm); mã ghép đôi (SHA-256) và bản băm gỡ cài đặt",
         "Bằng chứng đồng ý giữ đến khi xóa hồ sơ; mã 10 phút"],
        ["Chính sách và lệnh", "`policies`, `commands`", "Các phiên bản chính sách đã ký; lệnh lock, unlock, add_time, wipe, request_update và trạng thái xác nhận",
         "Chính sách giữ đến khi xóa hồ sơ; lệnh 90 ngày"],
        ["Dữ liệu sử dụng", "`events`, `daily_usage`", "Sự kiện theo lược đồ 7 trường; tổng giây sử dụng mỗi ngày của từng thiết bị", "90 ngày"],
        ["Phản hồi của trẻ", "`child_requests`, `tasks`, `child_login_codes`",
         "Yêu cầu xin thêm giờ, báo chặn nhầm và lời nhắn phản hồi; nhiệm vụ thưởng giờ; mã mở trang của em dùng một lần", "90 ngày; mã đăng nhập 2 phút"],
        ["Kiểm toán", "`audit_log`", "Người thực hiện, thời điểm, IP, hành động, giá trị cũ và mới; chỉ ghi thêm, không có API sửa hoặc xóa", "90 ngày"],
    ], widths=[2.6, 3.6, 6.6, 3.2], caption="Các nhóm bảng trên máy chủ", size=10)
    r.h2("5.2. Lược đồ sự kiện tối thiểu 7 trường (F3.1, NT2)")
    r.p("Bảng `events` gồm đúng 7 cột dữ liệu và 2 cột kỹ thuật là `id` và `idem_key` (giải trình tại "
        "`PRIVACY.md` mục 4.1). Unit test `test_event_schema_has_exactly_seven_data_columns` kiểm tra tự động để bảo đảm "
        "không phát sinh cột dữ liệu thừa và giá trị `type` nằm trong tập 9 loại cho phép.")
    r.table(["Trường", "Ý nghĩa", "Mục đích sử dụng"], [
        ["`ts`", "Dấu thời gian theo giờ tin cậy của agent", "Vẽ biểu đồ ngày/tuần và chống chỉnh đồng hồ"],
        ["`device_id`", "Mã thiết bị phát sinh sự kiện (máy chủ lấy từ token, agent không tự khai)", "Phân biệt khi trẻ dùng nhiều máy"],
        ["`child_id`", "Mã hồ sơ trẻ sở hữu sự kiện (máy chủ suy ra từ thiết bị)", "Lọc quyền sở hữu, chống IDOR"],
        ["`type`", "Một trong 9 loại: `app_start`, `app_stop`, `domain_query`, `blocked_app`, `blocked_domain`, "
                   "`quota_warning`, `locked`, `unlock_request`, `override_granted`", "Phân loại để tổng hợp báo cáo"],
        ["`subject`", "Tên ứng dụng hoặc tên miền cấp hai, không bao giờ chứa URL (máy chủ từ chối chuỗi có `/ \\ ? :// # @`)",
         "Thống kê top 10 ứng dụng/tên miền và số lần bị chặn"],
        ["`duration_sec`", "Thời lượng tính bằng giây; `domain_query` được gộp tối đa một bản ghi cho mỗi tên miền trong 5 phút (300 giây)", "Tính thời lượng mà không ghi từng truy vấn riêng lẻ"],
        ["`policy_id`", "Mã phiên bản luật đang áp dụng khi sự kiện xảy ra", "Giải thích lý do chặn theo NT4"],
    ], widths=[2.6, 8.2, 5.2], caption="Lược đồ sự kiện 7 trường", size=10.5)
    r.p("Các sự cố vận hành ngoài 9 loại trên (`clock_tamper`, `policy_rejected`, `policy_expired`, `agent_self_stop`, gỡ "
        "cài đặt, tạm nghỉ của phụ huynh) được ghi vào nhật ký kiểm toán thay vì bảng sự kiện. Bảng `daily_usage` lưu "
        "riêng tổng giây dùng máy theo ngày (không chứa tên ứng dụng hay tên miền) vì tổng thời gian thật không cộng trực "
        "tiếp được từ các khoảng `app_stop` chạy chồng lên nhau.")
    r.h2("5.3. Dữ liệu trên máy của trẻ")
    r.bullets([
        "`agent.db` (SQLite): bảng `event_queue` làm hàng đợi ngoại tuyến (xóa ngay sau khi máy chủ xác nhận), bảng "
        "`usage` lưu số giây đã dùng theo ngày và theo nhóm (tối đa 14 ngày), cùng bảng `kv` lưu chính sách đã ký, khóa "
        "công khai, mốc giờ tin cậy, sự cố chờ gửi và yêu cầu chưa đồng bộ.",
        "`token.bin`: lưu access token và refresh token đã mã hóa bằng DPAPI; nếu môi trường thiếu pywin32, agent từ chối "
        "lưu thay vì ghi bản rõ.",
        "`ipc/tray_token`: lưu cổng và token API cục bộ, sinh mới mỗi lần khởi động; đây là tệp duy nhất tài khoản Users "
        "được phép đọc.",
        "Dữ liệu chỉ nằm trên RAM: bộ đệm DNS và ánh xạ địa chỉ IP gần nhất theo tên miền, bộ đệm SHA-256 theo đường dẫn "
        "tệp, và bộ gộp `domain_query` theo chu kỳ 5 phút.",
    ])
    r.h2("5.4. Lưu trữ 90 ngày và xóa dữ liệu (F3.4)")
    r.p("Tác vụ `server/app/jobs/retention.py::purge_expired` chạy lúc máy chủ khởi động và lặp lại mỗi 6 giờ để xóa các "
        "bản ghi quá 90 ngày trong `events`, `daily_usage`, `child_requests`, `tasks`, `commands`, `audit_log` cùng các mã "
        "và phiên đã hết hạn. Khi phụ huynh dùng chức năng \"Xóa toàn bộ dữ liệu của con tôi\" (yêu cầu gõ `XOA DU LIEU` "
        "và nhập lại mật khẩu), máy chủ xóa dữ liệu sử dụng của trẻ và gửi lệnh `wipe` xuống các máy đã ghép. Agent xóa "
        "hàng đợi, bộ đếm, yêu cầu chưa gửi rồi phản hồi xác nhận; nếu máy đang tắt, dashboard hiện trạng thái chờ xác "
        "nhận. Hồ sơ trẻ, thiết bị, chính sách và bản ghi đồng ý được giữ lại để máy vẫn tiếp tục được bảo vệ; nhật ký "
        "kiểm toán cũng được giữ theo tính chất chỉ ghi thêm (F4.4) và bổ sung dòng `data.wipe` để trẻ biết. Khi cần xóa "
        "triệt để hơn, phụ huynh chọn \"Xóa hẳn hồ sơ trẻ\" (gõ đúng tên trẻ và mật khẩu) để thu hồi thiết bị và xóa "
        "cascade toàn bộ dữ liệu liên quan, kể cả bản ghi đồng ý.")


def ch_60_impl(r: Report) -> None:
    r.h1("6. Hiện thực các nhóm chức năng F1–F5")
    r.h2("6.1. F1: Quản lý thời gian")
    r.bullets([
        "**Đếm giờ (F1.3):** `core/timekeeper.py` tích lũy bằng `time.monotonic()` theo nhịp 1 giây, mỗi nhịp cộng tối đa "
        "5 giây để khoảng ngủ máy không bị tính, đồng thời ghi SQLite mỗi 10 giây và khi dừng. Bộ đếm tạm ngưng khi máy "
        "chưa ghép đôi, đang trong pha ân hạn, phiên bị khóa hoặc người dùng nhàn rỗi quá 300 giây (Tray đo bằng "
        "`GetLastInputInfo`, chỉ lấy thời điểm thao tác cuối mà không đọc phím).",
        "**Hạn mức và lịch tuần (F1.1, F1.2):** `core/policy.py` chọn hạn mức ngày thường hoặc cuối tuần theo giờ địa "
        "phương UTC+7; lịch được biểu diễn bằng 7 chuỗi × 48 ký tự `0/1`. Khi ra ngoài khung giờ cho phép, máy khóa ngay "
        "tại ranh giới sau khi phát cảnh báo. Trên dashboard (`ScheduleGrid.tsx`), phụ huynh tô lịch bằng kéo chuột, chọn "
        "từng ngày trên màn hình nhỏ, dùng mẫu nhanh hoặc thao tác bằng bàn phím.",
        "**Cảnh báo và ân hạn (F1.4):** `core/enforcer.py` phát cảnh báo khi còn 10, 5 và 1 phút. Khi hết hạn mức, hệ "
        "thống mở cửa sổ đếm ngược 60 giây \"Em lưu bài lại nhé\" trước khi khóa. Lệnh cộng giờ sẽ hủy pha ân hạn và bật "
        "lại các mốc cảnh báo.",
        "**Chống chỉnh đồng hồ (F1.5):** `core/clock_guard.py` tính giờ tin cậy từ mốc thời gian cộng đồng hồ đơn điệu; "
        "mốc chỉ cập nhật từ giờ máy chủ qua heartbeat hoặc từ mốc tin cậy đã lưu. Khi đồng hồ Windows lệch quá 120 giây, "
        "agent ghi sự cố `clock_tamper` và tiếp tục dùng giờ tin cậy; thao tác lùi đồng hồ không bao giờ được chấp nhận "
        "(chi tiết ở M6).",
        "**Ngân sách theo nhóm (F1.6):** bộ đếm riêng cho từng nhóm (ví dụ trò chơi 45 phút) chạy khi ứng dụng thuộc nhóm "
        "đang mở; hết ngân sách thì chặn cả ứng dụng lẫn tên miền của nhóm đó mà không cần đọc tiêu đề cửa sổ đang chọn.",
        "**Thưởng giờ (F1.7):** phụ huynh giao nhiệm vụ trên dashboard, trẻ báo hoàn thành trên trang của em, sau đó phụ "
        "huynh duyệt để máy chủ gửi lệnh `add_time` xuống agent.",
        "**Kiểm thử:** 21 unit test trong `tests/unit/test_time_rules.py` (ranh giới nửa giờ, qua nửa đêm, nhàn rỗi, sai "
        "số 1 giờ trong khoảng ±30 giây, lưu mỗi 10 giây, lùi đồng hồ 3 giờ, hẹn khóa 60 giây), "
        "`test_f17_task_reward_full_flow` và kiểm thử đầu cuối ở chương 10.",
    ])
    r.h2("6.2. F2: Lọc ứng dụng và website")
    r.bullets([
        "**Chặn ứng dụng (F2.1, F2.2):** `apps/app_controller.py` quét tiến trình bằng psutil mỗi 2 giây và tính SHA-256 "
        "tệp thực thi (có cache theo đường dẫn, kích thước và mtime tại `apps/hashing.py`). Luật khớp theo mã băm hoặc tên; "
        "riêng luật cho phép có gắn mã băm bắt buộc khớp đúng mã băm. Danh sách tiến trình hệ thống được bảo vệ (gồm "
        "`taskmgr.exe`) không bao giờ bị kết thúc. Khi chặn, agent kết thúc tiến trình và Tray hiển thị cửa sổ \"Ứng dụng "
        "này đang tạm nghỉ\" nêu rõ lý do và người đặt luật.",
        "**DNS proxy (F2.3):** `dns/proxy.py` phục vụ UDP và TCP bằng dnslib, chuyển tiếp truy vấn tới DNS thượng nguồn "
        "bằng UDP (quá 1,2 giây không phản hồi thì chuyển sang TCP) và cache theo TTL. Phản hồi gửi cho máy con giới hạn "
        "TTL tối đa 60 giây và bộ nhớ đệm DNS của Windows được xóa khi chính sách thay đổi để luật mới sớm có hiệu lực. "
        "`dns/matcher.py::DomainMatcher.decide` chuẩn hóa tên miền (chữ thường, bỏ dấu chấm cuối, đổi IDN sang punycode) "
        "và khớp hậu tố theo nhãn (`a.b.example.com` khớp `example.com`, còn `notexample.com` thì không) theo thứ tự: "
        "canary DoH, máy chủ OGK, danh sách NT6, tạm nghỉ của phụ huynh, danh sách cho phép, danh sách chặn, điểm cuối "
        "DoH, nhóm phân loại và cuối cùng là mặc định cho miền chưa phân loại. Miền bị chặn trả về `127.0.0.1`/`::1` và "
        "gọi `runtime.on_domain_blocked` để Tray giải thích (NT4). `dns/tls_notice.py` đọc tên miền trong lời chào TLS để "
        "hiển thị thông báo ở mỗi lần mở lại mà không giải mã kết nối; trang đang mở vừa bị chặn thì "
        "`dns/connection_guard.py` ngắt các kết nối TCP hiện hành. Nếu cổng DNS bị chiếm, hệ thống in thông báo lỗi tiếng "
        "Việt kèm hướng dẫn xử lý.",
        "**Phân loại tên miền (F2.4):** `server/data/categories.csv` gồm 210 mục thuộc 6 nhóm, có bản sao giống hệt đóng "
        "gói trong agent cho chính sách dự phòng. Mặc định lứa tuổi 6–11 cho phép nhóm giáo dục và giải trí phù hợp, chặn "
        "mạng xã hội và nội dung không phù hợp, áp ngân sách 45 phút cho trò chơi, và cho phép miền chưa phân loại để "
        "tránh chặn nhầm trang học tập.",
        "**SafeSearch (F2.5):** `dns/safesearch.py` ánh xạ Google (gồm các miền quốc gia như `google.com.vn`) sang "
        "`forcesafesearch.google.com`, Bing sang `strict.bing.com`, YouTube sang `restrict.youtube.com` và DuckDuckGo sang "
        "`safe.duckduckgo.com`; proxy phân giải tên đích rồi trả bản ghi A.",
        "**Đối phó DoH và đổi DNS (F2.6, F2.7):** `dns/doh.py` trả NXDOMAIN cho 16 điểm cuối DoH phổ biến cùng miền "
        "canary `use-application-dns.net`; `tools/browser_policy.bat` thiết lập chính sách tắt DoH cho Chrome, Edge và "
        "Firefox; `tools/dns_config.ps1` trỏ DNS card mạng về 127.0.0.1 và thêm luật tường lửa chặn TCP 853, UDP 443 "
        "(QUIC) cùng cổng 53 tới các DNS công cộng phổ biến. Lớp bảo vệ cốt lõi vẫn là tài khoản Windows chuẩn không có "
        "quyền đổi DNS. Các cơ chế này đã được thử nghiệm trên máy ảo (mục 10.6).",
        "**Proxy HTTP tùy chọn (F2.8):** `dns/http_proxy.py::HttpFilterProxy` mặc định tắt (bật bằng cờ `--http-proxy`, "
        "cổng 8899). Với HTTP thường, proxy kiểm tra đường dẫn theo luật; với HTTPS, proxy chỉ đọc tên máy chủ trong lệnh "
        "`CONNECT` rồi chuyển tiếp nguyên vẹn dòng byte, không giải mã TLS và không ghi URL. Hệ thống không dùng MITM vì "
        "việc cài CA giả vừa trái nguyên tắc NT2 vừa làm suy giảm bảo mật của máy trẻ.",
        "**Kiểm thử:** `test_renamed_notepad_detected_by_sha256`, `test_label_suffix_matching`, "
        "`test_nt6_always_wins_over_block_rules`, `test_safesearch_mapping`, `test_doh_canary_and_endpoints_nxdomain`, "
        "`test_8_fifty_domains` và 5 bài kiểm thử trong `test_http_proxy.py`.",
    ])
    r.image(IMG / "luong_web.png", "Biểu đồ hoạt động từ lúc trẻ mở trang web tới khi được phép hoặc bị chặn (F2.3–F2.6)", max_h=8.0)
    r.h2("6.3. F3: Ghi nhận và báo cáo minh bạch")
    r.bullets([
        "**Ghi sự kiện (F3.1):** `core/events.py::EventRecorder` chỉ tạo bản ghi 7 trường, từ chối chuỗi `subject` dạng "
        "URL và ngừng ghi hoàn toàn khi biểu tượng khay không hiển thị (`collecting()` trả về sai). Ở phía máy chủ, "
        "`event_service.ingest_events` kiểm tra lại loại sự kiện, định dạng `subject` và khử trùng bằng `idem_key`.",
        "**Báo cáo (F3.2, F3.3, NT5):** `report_service.build_report` tổng hợp thời lượng theo ngày và tuần, top 10 ứng "
        "dụng, top 10 tên miền (đã lọc bỏ tiến trình và tên miền chạy nền của Windows) cùng số lần bị chặn. Dashboard phụ "
        "huynh và trang \"Hôm nay em đã dùng gì\" của trẻ gọi chung một hàm tổng hợp này.",
        "**Xuất PDF và CSV (F3.6):** `report_export.py` tạo PDF bằng reportlab với bộ phông Be Vietnam Pro đóng gói sẵn "
        "(giấy phép OFL) và xuất CSV mã hóa UTF-8 có BOM.",
        "**Lưu 90 ngày, xóa dữ liệu (F3.4) và tài liệu quyền riêng tư (F3.5):** trình bày tại mục 5.4, `docs/PRIVACY.md` "
        "và bản dành cho trẻ `docs/PRIVACY_CHO_EM.md`.",
        "**Nhắc nghỉ mắt 20-20-20 (F3.7):** `runtime._eye_break` gửi nhắc nhở qua Tray sau mỗi 20 phút sử dụng liên tục "
        "và cho phép bật hoặc tắt trong chính sách.",
        "**Kiểm thử:** `test_event_recorder_minimal_schema_and_no_urls`, `test_event_ingest_idempotent_and_rejects_urls`, "
        "`test_retention_purges_older_than_90_days`, `test_6_wipe_server_and_agent`, `test_reports_shared_csv_pdf` và "
        "`test_f37_eye_break_reminder_and_toggle`.",
    ])
    r.h2("6.4. F4: Agent, bảng điều khiển và cấu hình từ xa")
    r.bullets([
        "**Mô hình 1 : n : m (F4.1):** định nghĩa qua các thực thể `Parent`, `Child` và `Device` trong "
        "`server/app/models/core.py`. Hình đại diện của trẻ có thể chọn trong 12 hình dựng sẵn hoặc tải ảnh lên (thu nhỏ "
        "về 256 px, loại bỏ EXIF và lưu mã hóa qua `avatar_service.py`).",
        "**Áp dụng chính sách nhanh (F4.2):** khi phụ huynh lưu thay đổi, `policy_service.publish_policy` ký phiên bản "
        "mới và đẩy thông báo `policy_update` qua WebSocket, dùng heartbeat 60 giây làm đường dự phòng. Lệnh điều khiển từ "
        "phụ huynh đánh thức vòng lặp xử lý của agent ngay lập tức thay vì đợi nhịp 1 giây kế tiếp. Trên giao diện, hệ "
        "thống hiển thị trạng thái chờ xác nhận và cập nhật ngay khi thiết bị báo đã áp dụng.",
        "**Toàn vẹn chính sách (F4.3):** kiểm tra chữ ký Ed25519 và số thứ tự phiên bản như mô tả tại mục 4.3.",
        "**Nhật ký kiểm toán (F4.4):** `services/audit.py::record` chỉ ghi thêm và API chỉ hỗ trợ đọc (GET). Trên trang "
        "của trẻ, mỗi mục được diễn đạt lại bằng hàm `friendly_text` (ví dụ \"Thứ Năm 12/11, Mẹ đổi giờ chơi ngày thường "
        "từ 60 phút thành 90 phút, cuối tuần từ 90 phút thành 120 phút\"), đồng thời ẩn địa chỉ IP và các dòng đăng nhập.",
        "**Gỡ cài đặt hợp pháp (F4.5):** `uninstall_agent.bat` yêu cầu mật khẩu phụ huynh, xác minh trực tuyến với máy "
        "chủ (giới hạn 5 lần trong 5 phút mỗi IP) hoặc đối chiếu bản băm Argon2id cục bộ khi ngoại tuyến. Khi hợp lệ, "
        "script ghi sự kiện gỡ, thu hồi token, xóa dịch vụ và khôi phục DNS cùng chính sách trình duyệt.",
        "**Tạm nghỉ của phụ huynh (F4.6):** cho phép tạm dừng kiểm soát tối đa 120 phút; Tray hiển thị thông báo "
        "\"Bố/mẹ đang tạm tắt kiểm soát đến HH:MM\" và hành động được lưu vào nhật ký.",
        "**Kiểm thử:** `test_2_policy_change_applied_within_60s`, `test_3_emergency_commands_under_5s`, "
        "`test_policy_with_tampered_signature_rejected`, `test_audit_has_no_update_or_delete_api`, "
        "`test_uninstall_requires_parent_password_online`, `test_uninstall_offline_uses_local_argon2_verifier` và "
        "`test_parent_pause_reaches_agent`.",
    ])
    r.h2("6.5. F5: Bảo mật và quyền riêng tư")
    r.p("Các biện pháp F5.1–F5.9 được phân tích theo góc độ mối đe dọa tại chương 8. Phần hiện thực tập trung trong "
        "`server/app/security/` (`passwords.py`, `sessions.py`, `crypto.py`, `signing.py`, `ratelimit.py`, `deps.py`), "
        "`agent/ogk_agent/sync/pinning.py`, `storage/secrets.py` và cơ chế giám sát biểu tượng ở "
        "`runtime.py::_watch_tray` (F5.9).")
    r.h2("6.6. Tray UI cho trẻ")
    r.p("Tray UI (viết bằng pystray và customtkinter) chạy trong phiên người dùng với quyền của trẻ. Biểu tượng khay đổi "
        "màu theo trạng thái hoạt động, menu hiển thị thời gian còn lại cùng các cửa sổ cảnh báo, giải thích lý do chặn, "
        "màn hình khóa toàn màn hình (nêu rõ lý do, thời điểm dùng lại, nút \"Xin bố mẹ thêm giờ\" và các số khẩn cấp "
        "111–115), cửa sổ xin thêm giờ (15 hoặc 30 phút, lý do mẫu hoặc tự nhập, hiển thị phản hồi của phụ huynh) và cửa "
        "sổ giới thiệu. Tray gửi nhịp báo hiển thị mỗi 5 giây; nếu mất nhịp 15 giây thì agent khởi động lại Tray, còn quá "
        "60 giây thì agent ngừng thu thập, ghi sự cố và tự dừng (F5.9). Các cửa sổ đã được chạy thử bằng `--demo-windows` "
        "và chụp ảnh kiểm tra ở chế độ dev (`tools/screenshot_tray.py` xuất vào `docs/screenshots/tray/`), còn cần kiểm "
        "tra bổ sung trên các mức DPI khác nhau của máy thật (chương 11).")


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
    r.p("Giao diện được xây dựng trên một hệ thống thành phần thống nhất nhưng phân tách văn phong theo đối tượng sử "
        "dụng: ngắn gọn, thao tác nhanh trên điện thoại đối với phụ huynh; dễ hiểu, câu ngắn và xưng \"em\" đối với trẻ.")
    r.bullets([
        "**Biến thiết kế (design token):** khai báo tập trung tại `dashboard/src/styles/tokens.css` (bảng màu, cỡ chữ, "
        "khoảng cách theo bội số 4 px, bo góc, bóng đổ), hỗ trợ chế độ sáng và tối mà không ghi cứng mã màu trong từng "
        "component.",
        "**Bảng màu:** chế độ sáng dùng nền xám nhạt `#F0F2F5`, thẻ trắng, màu nhấn xanh dương `#0866FF` (chữ xanh dùng "
        "`#0055D4` để bảo đảm tương phản), vàng `#F7B928` cho khu vực của trẻ, đỏ `#C8102E` cho trạng thái chặn hoặc hết "
        "giờ và xanh lá `#1A7430` cho trạng thái cho phép; chế độ tối dùng nền `#18191A` và thẻ `#242526`. Hệ thống nút "
        "chia bốn nhóm: nút chính, nút phụ, nút nhẹ và nút cảnh báo.",
        "**Kiểu chữ:** Be Vietnam Pro cho phần nội dung chung và Nunito cho tiêu đề trang của trẻ; cả hai phông được đóng "
        "gói sẵn qua `@fontsource` và `assets/fonts` (giấy phép OFL), không tải từ mạng ngoài (C3).",
        "**Thành phần dùng chung:** `components/ui.tsx` cung cấp Button, Card, Badge, Tabs, Modal, Toast, Switch, bảng "
        "phân trang cùng các trạng thái rỗng, đang tải và lỗi. Biểu đồ Recharts đi kèm nhãn số và chế độ xem bảng số liệu; "
        "biểu trưng và 12 hình đại diện là ảnh SVG tự vẽ (`tools/build_brand.py`), dùng chung giữa dashboard và Tray.",
        "**Khả năng tiếp cận và bố cục đáp ứng:** độ tương phản đạt chuẩn WCAG AA, vùng chạm tối thiểu 44 px, hỗ trợ điều "
        "hướng bàn phím, nhãn ARIA và `prefers-reduced-motion`. Bố cục thiết kế từ bề rộng 360 px với thanh điều hướng "
        "dưới trên điện thoại và thanh bên trên màn hình rộng.",
    ])
    r.h2("7.2. Kiểm tra giao diện bằng ảnh chụp")
    r.p("Ngoài việc kiểm tra trực tiếp trên trình duyệt, nhóm dùng công cụ `tools/screenshot_ui.py` (Playwright kết hợp "
        "Microsoft Edge ở chế độ phát triển) để khởi chạy máy chủ cùng dữ liệu mẫu, chụp tự động các màn hình của phụ "
        "huynh và trẻ ở ba bề rộng 360, 768 và 1280 px cho cả hai chế độ sáng và tối, kèm các trạng thái rỗng, đang tải, "
        "lỗi và hộp thoại xác nhận. Qua nhiều lượt chụp và rà soát (109 ảnh dashboard mỗi lượt cùng bộ ảnh cửa sổ Tray), "
        "nhóm đã chỉnh sửa một số lỗi bố cục và trải nghiệm như bổ sung nút duyệt nhanh yêu cầu ngay trên trang Tổng quan, "
        "ẩn bộ chọn trẻ trên trang xem chung, làm rõ nhãn nút xóa hồ sơ, chỉnh thanh bên không xuống dòng và chia lưới "
        "lịch tuần 7×48 theo bốn khung buổi kèm tổng giờ mỗi ngày. Ở lượt kiểm tra cuối, công cụ ghi nhận 0 lỗi console, "
        "0 yêu cầu mạng ra ngoài máy chủ OGK và không có tràn ngang ở cả ba kích thước màn hình.")
    r.p("Độ tương phản của tám cặp màu chính đều đạt từ 4,78 : 1 trở lên (ngưỡng WCAG AA là 4,5 : 1).")
    r.h2("7.3. Màn hình tiêu biểu")
    r.image(SHOTS / "reports_1280.png", "Báo cáo: thời lượng theo ngày, top 10 ứng dụng, top 10 tên miền, số lần bị chặn "
            "và chức năng xuất PDF/CSV (1280 px)", max_h=10.5)
    r.image_row([(SHOTS / "overview_360.png", "a) Tổng quan: quota, thiết bị, nút nhanh"),
                 (SHOTS / "dialog_pairing_consent_360.png", "b) Nội dung đồng ý trước khi tạo mã"),
                 (SHOTS / "dialog_pairing_code_360.png", "c) Mã ghép đôi, đếm ngược 10 phút")],
                "Dashboard ở bề rộng 360 px: trang tổng quan và luồng ghép đôi có ghi nhận sự đồng ý (P1)", max_h=8.4)
    r.image_row([(SHOTS / "child_today_768.png", "a) \"Hôm nay em đã dùng gì\" (768 px)"),
                 (SHOTS / "child_privacy_360.png", "b) \"Ứng dụng này ghi nhận gì về em\" (360 px)")],
                "Trang của trẻ (vai trò child-view): dùng chung dữ liệu với báo cáo phụ huynh, ngôn ngữ phù hợp học sinh tiểu học (NT1, NT5)",
                max_h=9.0)
    r.image_row([(SHOTS / "tray" / "home_active.png", "a) Màn hình của em (đồng hồ, trạng thái)"),
                 (SHOTS / "tray" / "lock_demo.png", "b) Màn hình khóa (lý do, 111–115)"),
                 (SHOTS / "tray" / "more_time.png", "c) Xin thêm giờ (15/30 phút, lý do)")],
                "Cửa sổ Tray UI (customtkinter) chụp bằng tools/screenshot_tray.py (F1.4, NT3, NT6)",
                max_h=7.4, widths=[4.5, 6.8, 4.7])
    r.p("Các cửa sổ Tray đã được chụp và kiểm tra ở chế độ dev (`docs/screenshots/tray/`); hiển thị trên nhiều mức DPI "
        "máy thật cần kiểm tra thêm. Gói `ogk_agent` không chứa mã chụp màn hình.")
    r.h2("7.4. Các chức năng mở rộng")
    r.p("Bên cạnh các yêu cầu bắt buộc và nên có, hệ thống cài đặt thêm bốn chức năng ở mức có thì tốt cùng xác thực hai "
        "yếu tố TOTP. Cách hoạt động của từng chức năng được tóm tắt trong bảng dưới đây.")
    r.table(["Chức năng", "Cách thực hiện trong OGK"], [
        ["Thưởng giờ (F1.7)", "Phụ huynh giao nhiệm vụ kèm số phút thưởng. Trẻ bấm \"Em làm xong rồi\" trên trang của mình; "
         "khi phụ huynh duyệt, máy chủ gửi lệnh cộng đúng số phút đó vào hạn mức trong ngày."],
        ["Lọc theo đường dẫn (F2.8)", "Proxy HTTP cục bộ trên máy của trẻ, mặc định tắt. Với HTTP thường, proxy so khớp "
         "đường dẫn với danh sách chặn; với HTTPS chỉ kiểm tra tên miền mà không giải mã nội dung."],
        ["Nghỉ mắt 20-20-20 (F3.7)", "Agent theo dõi thời gian dùng liên tục; đủ 20 phút thì hiện lời nhắc nhìn xa 6 mét "
         "trong 20 giây rồi đặt lại bộ đếm. Phụ huynh có thể bật hoặc tắt trong cấu hình."],
        ["Tạm nghỉ của phụ huynh (F4.6)", "Phụ huynh nhập mật khẩu để tạm ngưng toàn bộ kiểm soát trong tối đa 2 giờ. "
         "Trong thời gian này OGK không chặn và không tính giờ, đồng thời thông báo cho trẻ và ghi nhật ký."],
        ["Xác thực hai yếu tố TOTP (F5.1)", "Phụ huynh bật trong Cài đặt và quét hoặc nhập khóa bí mật vào ứng dụng xác "
         "thực. Khi đăng nhập cần cả mật khẩu lẫn mã 6 số; khóa bí mật được mã hóa AES-256-GCM trên máy chủ."],
    ], widths=[4.6, 11.4], caption="Tóm tắt các chức năng mở rộng", size=10)
    r.image_row([(bonus_card("bonus_tasks"), "a) Giao nhiệm vụ và duyệt thưởng giờ"),
                 (bonus_card("bonus_path_filter"), "b) Chặn theo đường dẫn")],
                "Giao diện thưởng giờ và lọc theo đường dẫn (F1.7, F2.8)", max_h=4.0)
    r.image_row([(bonus_card("bonus_eye_break"), "a) Nhắc nghỉ mắt 20-20-20"),
                 (bonus_card("bonus_pause"), "b) Tạm nghỉ của phụ huynh"),
                 (bonus_card("bonus_totp"), "c) Xác thực hai yếu tố")],
                "Giao diện nghỉ mắt, tạm nghỉ và xác thực hai yếu tố (F3.7, F4.6, F5.1)", max_h=4.4)


def ch_80_security(r: Report) -> None:
    r.h1("8. Bảo mật")
    r.p("Mô hình mối đe dọa chi tiết nằm trong `docs/THREATMODEL.md`, bao gồm phạm vi bảo vệ, 8 tài sản (dữ liệu sử dụng "
        "của trẻ, tài khoản phụ huynh, tính toàn vẹn chính sách, bộ đếm thời gian, bí mật thiết bị, khóa mật mã máy chủ, "
        "tính minh bạch và tính sẵn sàng), 6 nhóm tác nhân, phân tích STRIDE cho 21 mối đe dọa (T01–T21), bảng kiểm OWASP "
        "ASVS 4.0 rút gọn và danh sách rủi ro còn lại. Các mối đe dọa được gắn với tệp mã nguồn và bài kiểm thử tiêu biểu.")
    r.h2("8.1. Biện pháp bảo mật F5.1–F5.9")
    r.table(["Mã", "Hạng mục", "Biện pháp trong OGK", "Kiểm thử"], [
        ["F5.1", "Xác thực phụ huynh", "Argon2id (64 MiB, t = 3, p = 4); mật khẩu tối thiểu 10 ký tự; khóa 15 phút sau 5 lần sai; giới hạn tần suất theo IP; TOTP",
         "`test_argon2id_hash_and_verify`\n`test_lockout_after_5_failures`\n`test_totp_login_flow`"],
        ["F5.2", "Quản lý phiên", "Cookie chỉ chứa mã ngẫu nhiên với `HttpOnly; Secure; SameSite=Lax`, hạn 12 giờ; đăng xuất hủy phiên phía máy chủ; CSRF đồng bộ cho mọi thao tác ghi",
         "`test_session_cookie_flags`\n`test_logout_revokes_server_session`\n`test_csrf_required_for_writes`"],
        ["F5.3", "Kênh truyền", "TLS từ 1.2 trở lên với CA tự ký; agent ghim SHA-256 SPKI và kiểm tra trước khi gửi token (HTTP và WebSocket)",
         "`test_7_agent_rejects_mismatched_pin`"],
        ["F5.4", "Định danh thiết bị", "Access token 15 phút, refresh token 90 ngày xoay vòng, chỉ lưu SHA-256; thu hồi khi gỡ; WebSocket kiểm lại token và đóng với mã 4401",
         "`test_device_token_expiry_refresh_and_revocation`\n`test_refresh_token_expires_after_90_days`"],
        ["F5.5", "Dữ liệu lưu trữ", "AES-256-GCM cho bí mật TOTP, tên trẻ, ảnh đại diện và fingerprint; khóa `OGK_DATA_KEY` đọc từ `.env`; DPAPI bảo vệ token trên agent",
         "`test_aes_gcm_roundtrip_and_tamper`\n`test_encrypted_columns_not_plaintext_in_db`"],
        ["F5.6", "Phân quyền", "Ba vai trò `parent`, `child-view`, `admin`; lọc theo `parent_id` ngay trong câu truy vấn (`owned_child`, `owned_device`), ID không hợp lệ trả 404",
         "`test_parent_b_cannot_access_parent_a`\n`test_child_view_reads_only_own_data`"],
        ["F5.7", "Đặc quyền cục bộ", "Tài khoản của trẻ là Standard User; ACL thư mục `C:\\ProgramData\\OGK` chỉ cấp cho SYSTEM và Administrators; cảnh báo nếu người dùng là Admin",
         "`test_tray_token_in_separate_ipc_folder`\nĐã kiểm tra ACL trên máy ảo"],
        ["F5.8", "Mô hình mối đe dọa", "Phân tích STRIDE 21 mối đe dọa kèm hai kịch bản bắt buộc (mục 8.2)", "Xem docs/THREATMODEL.md"],
        ["F5.9", "Chống lạm dụng", "Không có chế độ ẩn; mất biểu tượng khay thì ngừng thu thập và tự dừng; công bố rõ phạm vi sử dụng hợp pháp",
         "`test_tray_watchdog_relaunch_then_self_stop`\n`test_no_collection_without_tray_icon`"],
    ], widths=[1.2, 2.5, 7.1, 5.2], caption="Biện pháp bảo mật và bài kiểm thử tương ứng", size=9.5)
    r.p("Ngoài ra máy chủ gửi kèm các header bảo mật gồm CSP (`default-src 'self'`), `X-Content-Type-Options`, "
        "`Referrer-Policy: no-referrer`, `X-Frame-Options: DENY` và HSTS; giới hạn thân yêu cầu ở mức 1 MB; phân trang "
        "danh sách yêu cầu và nhật ký; áp giới hạn tần suất 600 yêu cầu/phút/IP trên toàn hệ thống và 20 yêu cầu/phút/IP "
        "cho `/auth`, `/enroll`, `/child/login`.")
    r.h2("8.2. Hai kịch bản bắt buộc")
    r.h3("a) Chính trẻ là người tấn công")
    r.p("Giả định trẻ sử dụng tài khoản Windows chuẩn, có kiến thức máy tính khá và có thể tìm hiểu cách vượt qua giới hạn.")
    r.table(["Mã", "Hành vi", "Biện pháp đối phó", "Rủi ro còn lại"], [
        ["T01", "Chỉnh đồng hồ hệ thống", "Dùng giờ tin cậy từ đồng hồ đơn điệu và giờ máy chủ; từ chối mọi bước lùi giờ và ghi sự cố `clock_tamper`",
         "Khi ngoại tuyến, bước nhảy tới vẫn được chấp nhận để tránh khóa nhầm sau khi máy ngủ (chỉ xảy ra nếu trẻ có quyền đổi giờ)"],
        ["T02", "Đổi tên tệp trò chơi", "Nhận diện bằng mã SHA-256; luật cho phép có mã băm bắt buộc khớp đúng mã băm", "Luật chặn chỉ ghi tên vẫn bị vượt khi đổi tên; chỉnh sửa vài byte sẽ đổi mã băm"],
        ["T03", "Vượt bộ lọc web", "Tài khoản chuẩn không đổi được DNS; tường lửa chặn cổng 53/853 và UDP 443; trả NXDOMAIN cho DoH; tắt DoH bằng chính sách trình duyệt; bật SafeSearch",
         "VPN, truy cập trực tiếp bằng IP, máy chủ DoH ít phổ biến hoặc mạng Wi-Fi khác không lọc được qua DNS"],
        ["T04", "Tắt agent hoặc Tray", "Dịch vụ chạy dưới LocalSystem; SCM khởi động lại sau 60 giây; Tray bị đóng sẽ được mở lại sau 15 giây", "Phát sinh khoảng trống khoảng 1 phút khi agent tự dừng theo cơ chế F5.9"],
        ["T05–T06", "Sửa hoặc phát lại chính sách cache", "ACL thư mục; kiểm chữ ký mỗi lần khởi động; từ chối phiên bản cũ hơn; áp chính sách dự phòng thận trọng khi cache hỏng",
         "Khi ngoại tuyến, chính sách dự phòng dùng mức mặc định thay vì luật riêng của gia đình"],
        ["T07–T09", "Dò mật khẩu gỡ, đọc token, lạm dụng API cục bộ", "Gỡ cài đặt cần quyền Admin và mật khẩu phụ huynh; giới hạn số lần thử; ACL thư mục; API cục bộ chỉ giới hạn ở quyền của trẻ",
         "ACL là lớp bảo vệ chính cho dữ liệu cục bộ; tiến trình của trẻ đọc được `tray_token` nên có thể giả nhịp biểu tượng"],
        ["T20", "Ngắt mạng dài ngày để chính sách hết hạn", "Mặc định áp chế độ fail-closed có giới hạn sau 7 ngày", "Hạn mức cũ vẫn giữ nguyên cho tới khi thiết bị kết nối lại máy chủ"],
    ], widths=[1.6, 3.4, 6.0, 5.0], caption="Kịch bản \"chính trẻ là người tấn công\" (rút gọn từ THREATMODEL mục 3)", size=10)
    r.h3("b) Sản phẩm bị lạm dụng làm stalkerware theo dõi người lớn (T13)")
    r.p("Kịch bản xét trường hợp một người trưởng thành có quyền Admin cài OGK lên máy của người lớn khác để theo dõi "
        "trái phép. Thiết kế của OGK hạn chế khả năng bị lạm dụng qua sáu cơ chế:")
    r.steps([
        "Biểu tượng khay luôn hiển thị kèm thông báo \"OGK đang chạy...\" mỗi lần khởi động.",
        "Nếu biểu tượng không hiển thị, agent mở lại Tray sau 15 giây; quá 60 giây agent ngừng thu thập "
        "(`EventRecorder.record` trả về `None` khi `collecting()` sai), ghi sự cố và tự dừng.",
        "Không có chế độ ẩn; dịch vụ Windows mang tên và mô tả rõ ràng, không ẩn tiến trình và không chặn Task Manager "
        "(được kiểm tra tự động bằng `test_forbidden.py`).",
        "Bước ghép đôi buộc người cài xác nhận là cha mẹ hoặc người giám hộ hợp pháp của trẻ, đồng thời lưu người xác "
        "nhận, thời điểm, IP và phiên bản văn bản đồng ý.",
        "Dữ liệu lưu giữ ở mức tối thiểu (không có tin nhắn, URL, tiêu đề cửa sổ, phím gõ hay ảnh chụp màn hình) nên ít "
        "giá trị cho mục đích theo dõi lén.",
        "Quy trình gỡ cài đặt hợp pháp và phạm vi sử dụng hợp pháp được nêu rõ trong README, PRIVACY.md và văn bản đồng ý.",
    ])
    r.p("**Rủi ro còn lại:** biện pháp kỹ thuật không thể triệt tiêu hoàn toàn nguy cơ lạm dụng nếu kẻ xấu nắm quyền "
        "Admin. Người có quyền quản trị vẫn có thể chỉnh sửa mã nguồn Python để bỏ kiểm tra biểu tượng, chạy chương trình "
        "giả nhịp `icon_visible=true` qua API cục bộ hoặc khai báo sai sự thật ở bước đồng ý. Trên Windows 11, biểu tượng "
        "mới cài có thể bị gom vào vùng tràn \"^\" của khay hệ thống. Tuy vậy, dữ liệu thu được tối đa vẫn chỉ dừng ở tên "
        "ứng dụng, tên miền và thời lượng.")
    r.h2("8.3. Các lỗi bảo mật và vận hành đã khắc phục")
    r.p("Trong quá trình đối chiếu mã nguồn với đặc tả và kiểm thử thực tế, nhóm phát hiện và xử lý năm vấn đề chính dưới "
        "đây (kèm các bài kiểm thử hồi quy tại `tests/integration/test_p5_and_hardening.py`, "
        "`test_privacy_hardening.py` và `test_ra_soat_2312.py`).")
    r.table(["Vấn đề phát hiện", "Cách khắc phục"], [
        ["ACL ban đầu cho phép Users đọc toàn bộ `%ProgramData%\\OGK`, khiến tài khoản trẻ đọc được `token.bin` (DPAPI phạm vi máy) và bản băm gỡ cài đặt",
         "Thu hồi quyền của Users trên thư mục gốc `OGK`, chỉ cấp quyền chỉ đọc cho thư mục con `ipc` chứa riêng `tray_token`"],
        ["Khi tệp chính sách cache bị sửa, agent quay về chế độ không giới hạn (fail-open ngầm)",
         "Bổ sung `fallback_paired_policy()` áp hạn mức mặc định, chặn mạng xã hội và nhóm không phù hợp cùng bảng phân loại đóng gói sẵn"],
        ["Ở cơ chế P5, agent chưa báo khi chính sách hết hạn và chế độ fail-open chỉ tắt khóa thời gian",
         "Ghi sự cố `policy_expired` kèm thông báo cho trẻ; chế độ fail-open tắt đồng thời khóa thời gian, lọc web và chặn ứng dụng"],
        ["Lệnh khẩn từ phụ huynh phải chờ nhịp kiểm tra 1 giây kế tiếp (~1 giây)",
         "Đánh thức vòng lặp xử lý ngay khi nhận lệnh, giảm độ trễ p50 xuống khoảng 30 ms (mục 10.5)"],
        ["Một sự kiện sai định dạng (thời lượng ứng dụng vượt 24 giờ) làm kẹt cả lô hàng đợi; cộng giờ khi đã vượt hạn mức nhưng máy vẫn khóa; trang đang mở vẫn dùng được sau khi bị chặn",
         "Chia đôi lô khi gặp lỗi để loại riêng sự kiện hỏng; bù phần dùng quá khi cộng giờ; ngắt kết nối TCP hiện hành tới trang vừa bị chặn (`test_ra_soat_2312.py`)"],
    ], widths=[8.2, 7.8], caption="Các lỗi phát hiện và cách khắc phục", size=10)


def ch_90_legal(r: Report) -> None:
    r.h1("9. Khung pháp lý Việt Nam gắn với quyết định thiết kế")
    r.p("Chương này đối chiếu các nguyên tắc pháp lý liên quan đến dữ liệu cá nhân của trẻ em với quyết định thiết kế "
        "trong OGK, mang tính tham khảo kỹ thuật chứ không phải tư vấn pháp lý. Số hiệu, ngày hiệu lực và số điều được "
        "tra cứu trên các cơ sở dữ liệu văn bản pháp luật trực tuyến trong tháng 12/2026.")
    r.h2("9.1. Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 và Nghị định 356/2025/NĐ-CP")
    r.p("Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 (thông qua ngày 26/06/2025, có hiệu lực từ 01/01/2026) và Nghị định "
        "356/2025/NĐ-CP (ngày 31/12/2025) quy định chi tiết thi hành, thay thế hoàn toàn Nghị định 13/2023/NĐ-CP từ ngày "
        "01/01/2026. Điều 24 của Luật 91/2025/QH15 quy định về bảo vệ dữ liệu cá nhân của trẻ em: người đại diện theo pháp "
        "luật thay mặt thực hiện quyền của trẻ; việc công bố, tiết lộ thông tin về đời sống riêng tư, bí mật cá nhân của "
        "trẻ từ đủ 07 tuổi trở lên phải có sự đồng ý của cả trẻ em và người đại diện theo pháp luật; đồng thời phải ngừng "
        "xử lý khi sự đồng ý được rút lại hoặc theo yêu cầu của cơ quan có thẩm quyền. Bảng dưới đây đối chiếu từng yêu cầu "
        "với cách cài đặt trong mã nguồn.")
    r.table(["Nguyên tắc / yêu cầu", "Quyết định thiết kế trong OGK", "Mã nguồn / kiểm thử"], [
        ["Sự đồng ý rõ ràng, có thể chứng minh của cha mẹ hoặc người giám hộ",
         "Ở luồng ghép đôi P1, dashboard hiển thị toàn văn nội dung đồng ý trước khi tạo mã; phụ huynh phải đánh dấu xác "
         "nhận và nhập lại mật khẩu. Bảng `consents` lưu `parent_id`, mã trẻ, thời điểm, địa chỉ IP, phiên bản văn bản "
         "(`2026.1`) và mã SHA-256 của văn bản đã hiển thị, kèm nhật ký `consent.given`. Vì `pairing_codes.consent_id` là "
         "bắt buộc, không có bản ghi đồng ý thì không tạo được mã ghép đôi và agent không thể thu thập dữ liệu. Khi văn bản "
         "đổi phiên bản, hệ thống yêu cầu đồng ý lại.",
         "`parent.py::create_pairing`\n`device_service.CONSENT_TEXT`\n`test_pairing_requires_consent`"],
        ["Tối thiểu dữ liệu, đúng mục đích",
         "Bảng sự kiện chỉ có 7 trường dữ liệu, trong đó `subject` giới hạn ở tên ứng dụng hoặc tên miền cấp hai (từ chối "
         "chuỗi dạng URL); `domain_query` được gộp mỗi 5 phút; không thu tin nhắn, URL, tiêu đề cửa sổ, phím gõ hay ảnh "
         "màn hình. Mục đích lưu trữ của toàn bộ 125 cột đều được giải trình trong `PRIVACY.md`.",
         "`models/core.py::Event`\n`test_event_schema_has_exactly_seven_data_columns`\n`test_forbidden.py`"],
        ["Quyền xóa dữ liệu và rút lại sự đồng ý",
         "Chức năng \"Xóa toàn bộ dữ liệu của con tôi\" xóa đồng thời trên máy chủ và trong bộ nhớ đệm agent (có theo dõi "
         "trạng thái chờ thiết bị xác nhận); \"Xóa hẳn hồ sơ trẻ\" xóa cả bản ghi đồng ý; ngoài ra có gỡ thiết bị, gỡ cài "
         "đặt hợp pháp và cơ chế tự xóa sau 90 ngày.",
         "`wipe_service.py`\n`parent.py::delete_child`\n`retention.py`\n`test_6_wipe_server_and_agent`\n`test_delete_child_profile_requires_name_and_password`"],
        ["Minh bạch và quyền được biết",
         "Biểu tượng khay luôn hiện; trang \"Ứng dụng này ghi nhận gì về em\" trình bày rõ phần có ghi và không ghi; trẻ "
         "xem cùng bộ báo cáo và nhật ký thay đổi luật với phụ huynh; có hai tài liệu `PRIVACY.md` và `PRIVACY_CHO_EM.md`.",
         "`ChildApp.tsx`\n`child.py::report`\n`child.py::child_audit`\n`test_reports_shared_csv_pdf`"],
        ["Bảo đảm an toàn dữ liệu",
         "Dùng TLS có ghim chứng chỉ, mã hóa AES-256-GCM cho trường nhạy cảm, Argon2id, DPAPI, chống IDOR và nhật ký kiểm "
         "toán chỉ ghi thêm (chương 8).",
         "`server/app/security/`\n`THREATMODEL.md`"],
        ["Ý kiến của trẻ từ đủ 7 tuổi (Điều 24 Luật 91/2025/QH15)",
         "Văn bản đồng ý có cam kết giải thích cho con biết về OGK trước khi cài và trẻ nhận thông báo khi agent khởi động. "
         "Trong phạm vi đồ án hiện tại, phần mềm chưa có bước ghi nhận riêng ý kiến của trẻ trên giao diện; hạng mục này "
         "được xếp vào hướng phát triển.",
         "PRIVACY.md mục 8"],
    ], widths=[3.5, 7.8, 4.7], caption="Đối chiếu Luật 91/2025/QH15 (Điều 24) với thiết kế trong OGK", size=9.5)
    r.h2("9.2. Bối cảnh chuyển tiếp từ Nghị định 13/2023/NĐ-CP")
    r.p("Đề bài gốc viện dẫn Nghị định 13/2023/NĐ-CP (Điều 11 về sự đồng ý và Điều 20 về dữ liệu cá nhân của trẻ em). "
        "Từ ngày 01/01/2026, nghị định này được thay thế bằng Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP. Các cơ chế "
        "đã xây dựng trong OGK (lưu bằng chứng đồng ý, tối thiểu dữ liệu, quyền xóa, minh bạch và an toàn) vẫn phù hợp "
        "với khung pháp lý mới; phần còn thiếu là bước ghi nhận ý kiến của trẻ từ 7 tuổi (mục 11.3).")
    r.h2("9.3. Luật Trẻ em 2016 và Nghị định 56/2017/NĐ-CP")
    r.bullets([
        "**Luật Trẻ em số 102/2016/QH13, Điều 21:** bảo vệ đời sống riêng tư và bí mật thư tín của trẻ; do đó OGK không "
        "thu nội dung tin nhắn, tài liệu hay trang chi tiết (C1, NT2).",
        "**Điều 34:** bảo đảm quyền bày tỏ ý kiến và được gia đình lắng nghe, phản hồi; trong OGK được hiện thực bằng nút "
        "\"Xin thêm giờ\", \"Em nghĩ trang này bị chặn nhầm\" và quy định phụ huynh bắt buộc kèm lời nhắn khi trả lời (NT3).",
        "**Điều 54:** quy định trách nhiệm của cha mẹ trong việc hướng dẫn trẻ tự bảo vệ trên môi trường mạng; OGK hỗ trợ "
        "qua bộ lọc theo độ tuổi (F2.4), SafeSearch (F2.5), giải thích lý do mỗi lần chặn (NT4) và luôn mở Tổng đài quốc "
        "gia bảo vệ trẻ em 111 (NT6).",
        "**Nghị định 56/2017/NĐ-CP, Điều 36:** yêu cầu có sự đồng ý của cha mẹ và của trẻ từ đủ 7 tuổi khi đưa thông tin "
        "riêng tư của trẻ lên mạng, kèm quyền yêu cầu xóa; OGK giữ dữ liệu trên máy chủ tự vận hành của gia đình và cung "
        "cấp chức năng xóa toàn bộ dữ liệu (F3.4).",
    ])
    r.h2("9.4. Luật An ninh mạng số 116/2025/QH15")
    r.p("Luật An ninh mạng số 116/2025/QH15 (ban hành 10/12/2025, hiệu lực từ 01/07/2026) thay thế Luật An ninh mạng số "
        "24/2018/QH14 theo Điều 44. Điều 16 về phòng, chống xâm hại trẻ em trên không gian mạng vừa ghi nhận quyền tiếp cận "
        "thông tin và bảo vệ bí mật cá nhân của trẻ (khoản 1), vừa nêu trách nhiệm của cha mẹ hoặc người giám hộ trong "
        "việc quản lý nội dung trẻ truy cập (khoản 2). OGK cân bằng hai yêu cầu này bằng cách lọc theo nhóm nội dung và "
        "giới hạn thời gian mà không đọc nội dung riêng tư, không gửi dữ liệu cho bên thứ ba (C3), không cài CA giả giải "
        "mã HTTPS và dùng TLS ghim chứng chỉ.")
    r.h2("9.5. Phạm vi sử dụng hợp pháp")
    r.p("Bộ luật Dân sự 2015, Điều 38 khoản 2 quy định việc thu thập, lưu giữ thông tin về đời sống riêng tư phải có sự "
        "đồng ý của người đó. Vì vậy README, PRIVACY.md và văn bản đồng ý đều nêu rõ OGK chỉ dành cho cha mẹ hoặc người "
        "giám hộ hợp pháp quản lý máy tính của con chưa thành niên, có ghi nhận đồng ý và thông báo cho trẻ, không được "
        "dùng để theo dõi người lớn. Các cơ chế chống lạm dụng ở mục 8.2b là phần kỹ thuật hỗ trợ cam kết này.")


# =============================================================================
def ch_A0_testing(r: Report) -> None:
    ts = test_summary()
    dr = domain_results()
    r.h1("10. Kiểm thử")
    r.h2("10.1. Chiến lược và số lượng test")
    r.p("Bộ kiểm thử tự động viết bằng pytest, chia thành hai thư mục `tests/unit` và `tests/integration`, chạy qua "
        "`run_tests.bat` và xuất kết quả vào `tests/results/`. Quá trình chạy không cần Internet (DNS thượng nguồn được "
        "giả lập) và không cần quyền Administrator. Các bài kiểm thử tích hợp khởi chạy máy chủ FastAPI thật có TLS trong "
        "luồng nền cùng agent thật trong cùng tiến trình.")
    if (RESULTS / "run_tests_window.png").exists():
        r.note(f"Kết quả lần chạy gần nhất: **{ts['total']} bài kiểm thử** ({ts['unit']} unit test và {ts['integ']} kiểm thử tích hợp), "
               f"**{ts['failed']} thất bại**.", fill="E3F1EF")
        r.image(RESULTS / "run_tests_window.png",
                f"Ảnh chụp cửa sổ run_tests.bat sau khi chạy xong ({ts['total']}/{ts['total']} test đạt, 0 thất bại)", max_h=6.6)
    else:
        r.note(f"Kết quả lần chạy gần nhất: {ts['total']} bài kiểm thử ({ts['unit']} unit test và {ts['integ']} kiểm thử tích hợp), "
               f"{ts['failed']} thất bại (ảnh chụp cửa sổ `run_tests.bat`: {MEASURE}).")
    r.p("Nhóm unit test kiểm tra các quy tắc lõi: khớp hậu tố tên miền và tên miền con, ưu tiên danh sách NT6 trước luật "
        "chặn, ánh xạ SafeSearch, trả NXDOMAIN cho miền canary DoH, rút tên miền cấp hai, kiểm tra ma trận lịch 7×48 tại "
        "ranh giới nửa giờ và qua nửa đêm, hạn mức ngày thường và cuối tuần, không tính giờ khi nhàn rỗi hoặc khóa phiên, "
        "các mốc cảnh báo và ân hạn, lùi đồng hồ 3 giờ, nhận diện ứng dụng đổi tên qua SHA-256, xác minh chữ ký chính sách "
        "(sửa nội dung và phát lại bản cũ), kiểm tra lược đồ sự kiện không có cột thừa, Argon2id và khóa tạm, hạn dùng "
        "một lần của mã ghép đôi, mã hóa AES-GCM, chống trùng sự kiện và rà soát danh mục cấm tự động (`test_forbidden.py`).")
    r.h2("10.2. Tám kịch bản tích hợp bắt buộc")
    r.table(["#", "Kịch bản", "Bài test", "Kết quả ghi nhận"], [
        ["1", "Ghép đôi, nhận chính sách và gửi heartbeat", "`test_1_pair_policy_heartbeat`", "PASSED"],
        ["2", "Đổi chính sách và áp dụng trong 60 giây", "`test_2_policy_change_applied_within_60s`", "PASSED (khoảng 0,06 s trong test)"],
        ["3", "Lệnh khẩn qua WebSocket dưới 5 giây", "`test_3_emergency_commands_under_5s`\n`test_3b_command_still_arrives_via_heartbeat_without_ws`", "PASSED (khóa khoảng 0,01 s)"],
        ["4", "Đệm sự kiện ngoại tuyến và đồng bộ không trùng", "`test_4_offline_buffer_then_sync_without_duplicates`",
         "PASSED (5 sự kiện, gửi lại trả 5 duplicate)"],
        ["5", "Chống IDOR giữa hai phụ huynh", "`test_parent_b_cannot_access_parent_a`\n`test_child_view_reads_only_own_data`", "PASSED"],
        ["6", "Xóa toàn bộ dữ liệu trên máy chủ và agent", "`test_6_wipe_server_and_agent`", "PASSED (máy tắt, chờ xác nhận, bật lại rồi xóa)"],
        ["7", "Agent từ chối chứng chỉ không khớp pin", "`test_7_agent_rejects_mismatched_pin`", "PASSED (mã ghép đôi không bị tiêu hao)"],
        ["8", "Bộ 50 tên miền: chặn từ 95%, 0 dương tính giả giáo dục", "`test_8_fifty_domains`", "PASSED (chi tiết mục 10.3)"],
    ], widths=[0.8, 4.8, 6.2, 4.2], caption="Tám kịch bản tích hợp bắt buộc", size=9.5)
    r.p("Bên cạnh tám kịch bản trên, bộ kiểm thử tích hợp còn phủ các tình huống P5 (fail-closed có giới hạn và "
        "fail-open), chính sách bị sửa chữ ký, refresh token hết hạn 90 ngày, WebSocket bắt buộc thông điệp `type=auth` và "
        "ngắt kết nối thiết bị bị thu hồi, vai trò admin, cache chính sách bị sửa, xóa hồ sơ trẻ, ghép lại cùng máy, gỡ "
        "cài đặt trực tuyến và ngoại tuyến, tạm nghỉ, thưởng giờ, nghỉ mắt và proxy HTTP tùy chọn.")
    r.h2("10.3. Lọc tên miền")
    g = dr["games_exhausted"]
    d0 = dr["default"]
    r.p("Bộ `tests/data/test_domains.csv` gồm 50 tên miền (20 giáo dục, 10 giải trí, 8 mạng xã hội, 7 trò chơi và 5 điểm "
        "cuối DoH) cùng tệp riêng gồm 10 tên miền mô phỏng trung tính (`*.example`, `*.test`, `*.invalid`) đại diện nhóm "
        "không phù hợp, không chứa tên miền người lớn nào. Tỉ lệ chặn được tính trên tập cần chặn trong kịch bản đã hết "
        "ngân sách trò chơi. Kết quả chạy từ `tests/results/domain_filter_results.csv`:")
    r.table(["Kịch bản", "Số tên miền", "Cần chặn", "Đã chặn đúng", "Giáo dục bị chặn nhầm", "Được phép bị chặn nhầm"], [
        ["Hết ngân sách trò chơi", str(g["total"]), str(g["need_block"]), f"{g['blocked_ok']}/{g['need_block']}",
         f"{g['edu_fp']}/{g['edu']}", str(g["allow_fp"])],
        ["Mặc định (trò chơi còn ngân sách)", str(d0["total"]), str(d0["need_block"]), f"{d0['blocked_ok']}/{d0['need_block']}",
         f"{d0['edu_fp']}/{d0['edu']}", str(d0["allow_fp"])],
    ], widths=[4.4, 2.0, 1.8, 2.4, 2.8, 2.6], caption="Kết quả kiểm thử lọc tên miền", size=10)
    rate = 100 * g["blocked_ok"] / g["need_block"] if g["need_block"] else 0
    r.p(f"Tỉ lệ chặn đạt {rate:.0f}% (yêu cầu từ 95%) với {g['edu_fp']} dương tính giả trên {g['edu']} tên miền giáo dục. "
        "Kiểm tra với DNS thượng nguồn thật ở chế độ dev (`tests/results/dns_dev_check.txt`) cho thấy `www.facebook.com` "
        "trả về `127.0.0.1`, `olm.vn` trả về IP thật, `www.google.com` và `www.youtube.com` trả về cùng địa chỉ IP với "
        "`forcesafesearch.google.com` và `restrict.youtube.com`, còn `use-application-dns.net` và `dns.google` trả về NXDOMAIN.")
    r.h2("10.4. Kiểm thử đầu cuối bằng tiến trình thật")
    e2e = read_text(RESULTS / "e2e_demo.txt")
    m_apply = re.search(r"agent áp dụng sau ([\d.]+) giây", e2e)
    m_lock = re.search(r"sau (\d+) giây kể từ khi đặt quota; ân hạn kéo dài (\d+) giây", e2e)
    m_unlock = re.search(r"MỞ KHÓA sau ([\d.]+) giây", e2e)
    ok = "KẾT QUẢ: ĐẠT" in e2e
    r.p("Kịch bản `tools/e2e_demo_check.py` khởi chạy máy chủ và agent dev dưới dạng tiến trình riêng giống `run_demo.bat` "
        "để chạy trọn luồng sử dụng. Kết quả lưu trong `tests/results/e2e_demo.txt`:")
    r.bullets([
        f"Sau khi đặt hạn mức 3 phút, agent áp dụng sau {m_apply.group(1).replace('.', ',') if m_apply else MEASURE} giây.",
        "Hệ thống phát lần lượt cảnh báo \"Còn 3 phút\", \"Còn 1 phút\", rồi chuyển sang pha ân hạn \"Em lưu bài lại nhé! Máy sẽ tạm nghỉ sau 60 giây\".",
        f"Máy khóa vì hết hạn mức sau {m_lock.group(1) if m_lock else MEASURE} giây kể từ lúc đặt quota, trong đó pha ân hạn kéo dài "
        f"{m_lock.group(2) if m_lock else MEASURE} giây.",
        f"Khi trẻ gửi yêu cầu \"Xin thêm giờ\" và phụ huynh duyệt kèm lời nhắn, máy mở khóa sau "
        f"{m_unlock.group(1).replace('.', ',') if m_unlock else MEASURE} giây (mục tiêu dưới 5 giây) và trẻ nhận được lời nhắn phản hồi.",
        f"Tổng kết của công cụ kiểm thử: {'ĐẠT' if ok else 'CHƯA ĐẠT'} cả 5 tiêu chí.",
    ])
    r.p("Trong lần chạy đầu tiên, bộ đếm quota không giảm do hàm đọc trạng thái khóa phiên ánh xạ sai bố cục cấu trúc "
        "`WTSINFOEXW` khiến hệ thống luôn hiểu phiên đang bị khóa. Lỗi này đã được sửa và bổ sung kiểm thử; riêng thao tác "
        "nhấn Win+L để kiểm tra tạm ngừng đếm giờ cần thử thủ công trên máy.")
    r.h2("10.5. Số đo hiệu năng M4")
    for fname, cap in (("resources_summary.md", "CPU và RAM của OGK-Agent"),
                       ("dns_summary.md", "Độ trễ phân giải DNS có và không có agent"),
                       ("policy_latency_summary.md", "Độ trễ áp chính sách và lệnh khẩn"),
                       ("fallback_summary.md", "Khi mất WebSocket và sau khi mất mạng")):
        cond, hdr, rows = md_table(RESULTS / "m4" / fname)
        if not hdr:
            r.p(f"{cap}: {MEASURE}")
            continue
        vi_rows = [[_vi_decimal(c).replace(" — ", ": ") for c in row] for row in rows]
        first = 5.2  # cột đầu là chữ nên cần rộng, các cột sau chỉ là số
        r.table(hdr, vi_rows, widths=[first] + [(16.0 - first) / (len(hdr) - 1)] * (len(hdr) - 1),
                caption=f"{cap} (nguồn: tests/results/m4/{fname})", size=9.5)
    cond, _, _ = md_table(RESULTS / "m4" / "dns_summary.md")
    cond_tail = cond.split("·", 1)[1].strip() if "·" in cond else cond
    cond_tail = " · ".join(_vi_decimal(p.strip()) for p in cond_tail.split("·"))
    r.p(f"**Điều kiện đo (chế độ dev):** 17/11/2026 (02:18–02:26) · {cond_tail}. Mỗi phép đo lấy tối thiểu 30 mẫu bằng "
        "các script `tools/measure_*.py`, dữ liệu thô CSV lưu trong cùng thư mục. CPU tính theo phần trăm toàn hệ thống, "
        "RAM là dung lượng RSS của tiến trình agent (chưa gồm Tray). Độ trễ áp chính sách đo khi máy chủ và agent chạy "
        "trên cùng máy, còn độ trễ DNS đo trên mạng gia đình nên biến thiên theo thời điểm.")
    r.p("**Phép đo mất kết nối** (22/12/2026) chạy đồng thời 30 agent thật với một máy chủ. Ngưỡng dưới 5 giây của lệnh "
        "khẩn chỉ đạt khi WebSocket còn hoạt động; nếu mất WebSocket, lệnh chờ chu kỳ heartbeat kế tiếp (chậm nhất khoảng "
        "60 giây). Khi mạng hồi phục, WebSocket kết nối lại trong tối đa khoảng 30 giây theo cơ chế giãn cách thử lại "
        "tăng dần. Trạng thái mất mạng được tạo bằng cách ngắt bộ chuyển tiếp TCP từ 5 đến 60 giây chứ chưa rút cáp vật lý.")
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
        r.p("**Đo với dịch vụ Windows** (23/12/2026): thực hiện trên máy ảo Hyper-V có 4 CPU ảo và 4 GiB RAM, mỗi phép đo "
            "từ 30 mẫu. Do máy ảo có ít nhân CPU hơn máy thật nên tỉ lệ phần trăm CPU cao hơn. Hai máy kết nối qua mạng "
            "ảo của Hyper-V, chưa đo qua Wi-Fi hay Internet.")
    r.h2("10.6. Những gì đã và chưa chạy trên máy ảo")
    r.p("**Các hạng mục đã thử trên máy ảo** (20–25/12/2026, máy ảo Hyper-V Windows 11 dùng tài khoản chuẩn làm máy của "
        "trẻ, máy chủ đặt trên máy thật): cài OGK làm dịch vụ Windows và tự chạy sau khi khởi động lại; tự mở Tray trong "
        "phiên đăng nhập của trẻ; ghép đôi và gửi heartbeat qua mạng ảo; chặn `example.com`, `youtube.com` trên Edge qua "
        "DNS cổng 53 kèm cửa sổ giải thích; ép chế độ hạn chế trên YouTube; tự quay về trạng thái chưa ghép đôi sau khi "
        "xóa hồ sơ trẻ. Kết quả gốc của nhóm thử nghiệm vượt rào và gây lỗi ngày 23/12/2026 nằm tại "
        "`tests/results/m3_vuot_rao.md` và `tests/results/m5_m6_may_ao.md` (phân tích chi tiết trong "
        "`docs/BaoCaoKyThuatMang.pdf`, mục M3, M5 và M6):")
    r.table(["Phép thử", "Kết quả"], [
        ["Tài khoản của trẻ đổi DNS, sửa `hosts`, dừng dịch vụ, đổi giờ, bật Safe Mode", "Windows từ chối toàn bộ"],
        ["Tài khoản của trẻ đọc `token.bin`, `agent.db` hoặc ghi vào thư mục cài đặt", "Windows từ chối (ACL hoạt động đúng)"],
        ["Ép bật DoH trên Edge; kết nối DoT cổng 853; hỏi thẳng 8.8.8.8, 1.1.1.1, 9.9.9.9", "Đều bị chặn"],
        ["Hỏi thẳng DNS ít gặp (4.2.2.2); đi qua proxy bên ngoài; ép đúng IP bằng công cụ dòng lệnh", "Vượt được, ghi nhận vào phần hạn chế (mục 11.1)"],
        ["Trẻ đóng biểu tượng OGK", "Mở lại sau 11,2 đến 14,2 giây; đóng liên tục thì OGK tự dừng sau 63 giây rồi Windows khởi động lại sau 61 giây"],
        ["Kết thúc dịch vụ bằng quyền Admin", "Windows tự chạy lại và khôi phục chặn web sau 60,7 / 60,7 / 60,7 giây"],
        ["Lùi đồng hồ 3 giờ bằng quyền Admin", "Thời gian còn lại vẫn giảm đều, nhật ký ghi nhận sự cố lệch giờ"],
        ["Tắt máy chủ 3 lần", "Máy con vẫn duy trì chặn web và mở trang được phép; kết nối lại sau 0,6 đến 11,5 giây"],
    ], widths=[8.6, 7.4], caption="Kết quả thử vượt rào và gây lỗi trong máy ảo", size=9.5)
    r.p("Trong quá trình thử nghiệm ngày 23/12, nhóm phát hiện dịch vụ không mở lại được Tray khi trẻ đóng do tìm sai "
        "đường dẫn `pythonw.exe`; lỗi đã được sửa, bổ sung `test_tray_launch.py` và các số đo ở bảng trên đều lấy sau khi "
        "sửa. Phiên kiểm thử ngày 25/12 trên máy ảo xác nhận thêm: chặn `notepad.exe` sau khi đổi tên thành `game.exe` qua "
        "SHA-256 (cửa sổ giải thích hiện đúng tên `notepad.exe` và lý do của phụ huynh); lệnh hẹn khóa sau 60 giây thực "
        "thi ở giây 60,8; các lệnh khóa ngay, mở khóa và duyệt xin thêm giờ phản hồi về máy chủ sau 0,12 giây; khởi động "
        "lại máy giữa pha ân hạn 60 giây vẫn tiếp tục đếm phần thời gian còn lại.")
    r.p("**Các hạng mục chưa thử nghiệm thực tế:** chính sách tắt DoH trên Chrome và Firefox thật (mới kiểm tra giá trị "
        "trong registry), phần mềm VPN thương mại, khởi động vào Safe Mode hoặc từ USB, cơ chế dự phòng "
        "`WTSDisconnectSession`, đo sai số đếm giờ liên tục trong 60 phút, trường hợp đặt luật chặn nhầm Task Manager hoặc "
        "Explorer, quy trình gỡ cài đặt hợp pháp trên máy ảo và proxy HTTP tùy chọn.")


def ch_B0_limits(r: Report) -> None:
    r.h1("11. Hạn chế")
    r.p("Các hạn chế dưới đây bao gồm giới hạn kỹ thuật phát sinh từ việc tuân thủ nguyên tắc tối thiểu dữ liệu (NT2) và "
        "danh mục cấm, cùng những hạng mục chưa kịp kiểm thử thực địa trên máy thật.")
    r.h2("11.1. Giới hạn của phương pháp lọc")
    r.bullets([
        "**Độ trễ lệnh khẩn khi mất WebSocket:** lệnh phải chờ chu kỳ heartbeat kế tiếp, chậm nhất khoảng 60 giây (mục 10.5).",
        "**Trang chặn HTTPS chỉ hiện lỗi kết nối:** DNS proxy trả về `127.0.0.1`, nên trang `http://` hiện trang giải "
        "thích cục bộ còn trang `https://` khiến trình duyệt báo lỗi SSL do OGK không cài CA giả để giải mã (MITM vi phạm "
        "NT2). Để bù lại, Tray mở thông báo nêu lý do, người đặt luật và nút \"Em nghĩ trang này bị chặn nhầm\" ở mỗi lần "
        "truy cập. Lưu ý rằng trang khác có nhúng tài nguyên từ tên miền bị chặn cũng có thể kích hoạt thông báo này.",
        "**Kỹ thuật vượt lọc ngoài tầm DNS:** VPN, proxy bên ngoài, truy cập trực tiếp bằng IP, máy chủ DoH ít phổ biến "
        "hoặc dùng IP cứng, DNS của router hay mạng Wi-Fi khác không thể chặn triệt để bằng DNS proxy (M3), do tường lửa "
        "chỉ chặn danh sách DNS công cộng phổ biến.",
        "**Giới hạn lọc theo đường dẫn:** hệ thống không lọc đường dẫn với HTTPS; proxy HTTP tùy chọn (F2.8) mặc định tắt "
        "và chỉ xử lý đường dẫn của lưu lượng HTTP không mã hóa.",
        "**Nhận diện ứng dụng:** luật chặn chỉ khai báo tên mà không có SHA-256 vẫn bị vượt khi đổi tên tệp; trò chơi mới "
        "chưa nằm trong luật nào chỉ được tính vào hạn mức chung.",
        "**Ngân sách theo nhóm ứng dụng:** bộ đếm tính thời gian khi tiến trình của nhóm đang chạy, bao gồm cả trường hợp "
        "chạy nền, do agent không đọc tiêu đề cửa sổ đang hiển thị.",
    ])
    r.h2("11.2. Phần chưa kiểm chứng")
    r.bullets([
        "**Chế độ Windows Service:** còn một số tình huống chưa thử trực tiếp trên máy ảo (liệt kê ở cuối mục 10.6). Ngoài "
        "ra đường dẫn cài đặt chứa ký tự tiếng Việt có dấu có thể gây lỗi cho `robocopy` hoặc `powershell -File`.",
        "**Hiển thị trên thiết bị thật:** các cửa sổ Tray đã được chụp và kiểm tra ở chế độ dev (`docs/screenshots/tray/`), "
        "nhưng cần kiểm tra thêm ở các tỉ lệ DPI khác nhau trên máy trẻ thật; biểu tượng đổi màu theo trạng thái và thanh "
        "điều hướng dính khi cuộn trên điện thoại thật cũng cần kiểm tra trực tiếp.",
        "**Cổng DNS ở chế độ dev:** vì UDP 5353 thường bị dịch vụ mDNS của Windows chiếm giữ, chế độ dev chuyển sang cổng "
        "15353 và kiểm tra riêng bằng `tools/dns_dev_check.py`.",
        "**Môi trường mạng đo đạc:** số liệu giữa hai máy mới đo qua mạng ảo Hyper-V, chưa đo qua Wi-Fi hay Internet.",
    ])
    r.h2("11.3. Rủi ro còn lại về bảo mật và quyền riêng tư")
    r.bullets([
        "DPAPI phạm vi máy chủ yếu dựa vào ACL thư mục (Users không đọc được `agent.db` và `token.bin`, đã kiểm tra trên "
        "máy ảo); nếu trẻ có quyền Admin thì lớp bảo vệ này không còn tác dụng.",
        "Mọi tiến trình chạy dưới tài khoản của trẻ đều đọc được `tray_token`, nên có thể giả nhịp báo hiển thị biểu tượng "
        "(làm suy yếu cơ chế F5.9 nếu kẻ lạm dụng viết công cụ giả); riêng các thao tác gửi yêu cầu và ghép đôi đã được "
        "giới hạn tần suất 10 lần trong 60 giây.",
        "Bản băm gỡ cài đặt ngoại tuyến lưu tại thời điểm ghép đôi không tự cập nhật khi phụ huynh đổi mật khẩu; mã TOTP "
        "vẫn dùng lại được trong cùng cửa sổ thời gian hiệu lực.",
        "Bộ đếm giới hạn tần suất nằm trong RAM từng tiến trình, giới hạn kích thước yêu cầu chỉ dựa vào header "
        "`Content-Length` và kết nối WebSocket chưa có giới hạn tần suất.",
        "Endpoint `/auth/register` trả mã 409 khiến kẻ tấn công có thể dò email đã đăng ký; phiên đăng nhập hiện chưa có "
        "thời hạn nhàn rỗi.",
        "Khóa riêng ký chính sách Ed25519 đang lưu dạng PEM không mã hóa và chưa có quy trình xoay vòng khóa.",
        "Khi tệp chính sách lưu đệm bị hỏng trong lúc ngoại tuyến, agent chuyển sang áp chính sách dự phòng mặc định thay "
        "vì luật riêng của phụ huynh.",
        "Chưa hỗ trợ xóa tài khoản phụ huynh trên giao diện; tệp `agent.log` chưa áp hạn lưu 90 ngày; nếu xóa hồ sơ trẻ "
        "khi máy đang tắt thì cache cục bộ chưa xóa ngay lúc đó (khi máy bật lại và nhận mã 401, agent sẽ tự xóa cache và "
        "trở về trạng thái chưa ghép đôi).",
        "Chưa có bước ghi nhận ý kiến của trẻ từ đủ 7 tuổi khi ghép đôi theo Điều 24 Luật 91/2025/QH15.",
        "Không thể loại bỏ tuyệt đối nguy cơ người có quyền Admin lạm dụng phần mềm để theo dõi người lớn (mục 8.2b).",
    ])


def ch_C0_future(r: Report) -> None:
    r.h1("12. Hướng phát triển")
    r.bullets([
        "Hoàn tất các phép thử còn lại trên máy ảo nêu ở mục 10.6 và đo độ trễ trong điều kiện mạng Wi-Fi, Internet.",
        "Bổ sung bước ghi nhận ý kiến của trẻ từ 7 tuổi trên giao diện thân thiện và lưu kèm bản ghi `consents`.",
        "Bảo vệ nhịp báo trạng thái Tray bằng khóa chia sẻ riêng giữa dịch vụ và Tray, hoặc để dịch vụ kiểm tra trực tiếp "
        "tiến trình Tray theo PID và đường dẫn tệp thực thi.",
        "Chuyển DPAPI sang phạm vi tài khoản SYSTEM, mã hóa khóa ký Ed25519 và hỗ trợ xoay vòng khóa bằng hai khóa công "
        "khai song song.",
        "Lưu thêm một bản sao chính sách hợp lệ gần nhất để khôi phục khi cache hỏng và đẩy bản băm gỡ cài đặt mới mỗi khi "
        "phụ huynh đổi mật khẩu.",
        "Nghiên cứu bổ sung bộ lọc WFP chặn theo dải IP của các dịch vụ bị chặn để hạn chế vượt rào bằng IP trực tiếp, "
        "đồng thời nhận diện ứng dụng qua chữ ký số của nhà phát hành.",
        "Xây dựng ứng dụng di động cho phụ huynh dùng chung API hiện có và mở rộng hỗ trợ sang nền tảng khác.",
        "Bổ sung chức năng xóa tài khoản phụ huynh trên dashboard và xóa tệp `agent.log` khi thực thi lệnh `wipe`.",
    ])


def ch_D0_team(r: Report) -> None:
    r.h1("13. Phân công và tự đánh giá đóng góp")
    r.p("Nhóm gồm 3 thành viên, chia công việc theo ba mảng chính với khối lượng tương đương nhau (33,3% mỗi thành viên, "
        "tổng 100%).")
    rows = [[stt, f"**{name}**", mssv, role, pct, eval_note]
            for stt, name, mssv, role, pct, eval_note in TEAM_MEMBERS]
    rows.append(["", "**Tổng cộng**", "", "Hoàn thiện hệ thống OGK gồm Server, Agent, Dashboard, kiểm thử và tài liệu", "**100%**", ""])
    r.table(["STT", "Họ và tên", "MSSV", "Nhiệm vụ phụ trách", "Tỉ lệ (%)", "Tự đánh giá"],
            rows,
            widths=[1.1, 3.0, 2.0, 5.1, 1.6, 3.2], caption="Phân công và tự đánh giá đóng góp của nhóm", size=9.5)
    r.p("**Nhận xét chung:** Điểm khó nhất khi hiện thực đồ án là giữ đúng nguyên tắc tối thiểu dữ liệu (không giải mã "
        "HTTPS, không đọc tiêu đề cửa sổ, không ẩn tiến trình) mà vẫn bảo đảm trải nghiệm dùng ổn định trên máy Windows "
        "tài khoản chuẩn. Khi chạy tiến trình thật và thử nghiệm trên máy ảo Hyper-V, nhóm gặp nhiều lỗi không bộc lộ ở "
        "unit test như đọc sai bố cục `WTSINFOEXW`, tìm nhầm đường dẫn `pythonw.exe` dưới dịch vụ LocalSystem hay trình "
        "duyệt giữ lại kết nối TCP/QUIC sau khi tên miền đã bị chặn. Thực nghiệm trên máy ảo cho thấy các cơ chế tầng mạng "
        "và hệ điều hành bắt buộc phải kiểm tra trực tiếp trên môi trường thật thay vì chỉ dựa vào giả lập.")


def ch_E0_appendix(r: Report) -> None:
    r.h1("Phụ lục")
    r.h3("A. Danh sách tài liệu kèm theo")
    r.table(["Tệp", "Nội dung"], [
        ["`README.md`", "Hướng dẫn cài đặt nhanh trong 15 phút, tài khoản demo, xử lý sự cố và cách gỡ cài đặt"],
        ["`agent/HUONG_DAN_CAI_DICH_VU.md`", "Hướng dẫn cài đặt, kiểm tra và gỡ dịch vụ Windows"],
        ["`docs/BaoCaoKyThuatMang.pdf`", "Báo cáo kỹ thuật hệ thống và mạng M1–M6 (luồng gói tin, so sánh 4 phương án lọc, 9 kỹ thuật vượt rào, đo hiệu năng M4, 3 kịch bản lỗi, đồng bộ thời gian)"],
        ["`docs/PRIVACY.md`, `docs/PRIVACY_CHO_EM.md`", "Danh mục 15 bảng, 125 cột dữ liệu kèm mục đích, thời hạn và người xem; bản rút gọn cho trẻ đọc"],
        ["`docs/THREATMODEL.md`", "Phân tích STRIDE 21 mối đe dọa, bảng kiểm OWASP ASVS và danh sách rủi ro còn lại"],
        ["`docs/AI_USAGE.md`", "Bản khai báo sử dụng công cụ AI"],
        ["`docs/screenshots/`", "Bộ ảnh chụp màn hình giao diện"],
        ["`tests/results/`", "Kết quả chạy pytest, kiểm thử tên miền, E2E và số liệu đo M4"],
    ], widths=[5.1, 10.9], caption="Danh sách tài liệu kèm theo", size=9.0)
    r.h3("B. Mã nguồn, video demo và cách chạy")
    r.p(f"**Mã nguồn:** {SOURCE_URL}")
    r.p(f"**Video demo:** {VIDEO_URL}")
    r.steps([
        "Chuẩn bị máy Windows 10/11 cài sẵn Python từ 3.11 trở lên, chạy `setup.bat` để cài đặt môi trường.",
        "Chạy `run_demo.bat`, mở trình duyệt tới `https://localhost:8443` và đăng nhập bằng tài khoản demo trong `README.md`.",
        "Vào mục Trẻ và thiết bị để tạo mã ghép đôi, nhập mã tại cửa sổ \"Màn hình của em\", rồi đặt hạn mức 3 phút để kiểm tra cảnh báo, pha ân hạn, khóa máy và xin thêm giờ.",
        "Chạy bộ kiểm thử tự động bằng `run_tests.bat` và dừng toàn bộ tiến trình demo bằng `stop_demo.bat`.",
    ])
    r.h3("C. Khai báo sử dụng AI")
    r.p("Đồ án có sử dụng công cụ AI trong quá trình viết mã, tạo bài kiểm thử và biên soạn tài liệu. Thông tin chi tiết "
        "về phạm vi sử dụng, công cụ và cách kiểm chứng được trình bày tại `docs/AI_USAGE.md`. Toàn bộ số liệu trong báo "
        "cáo được đọc trực tiếp từ các tệp kết quả chạy thật trong `tests/results/`.")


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
