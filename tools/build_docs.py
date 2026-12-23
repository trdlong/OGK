"""Dựng tài liệu PDF/DOCX trong docs/ (mục 11, build_docs.bat).

- Mỗi tệp `docs/src/<Ten>.html` → `docs/<Ten>.pdf` bằng Microsoft Edge không giao diện
  (`msedge --headless --print-to-pdf`). Phông Be Vietnam Pro nạp từ `assets/fonts` (không tải mạng — C3).
- Không có Edge → dự phòng bằng reportlab (chỉ văn bản, giữ dấu tiếng Việt).
- Nếu có `tools/build_baocao.py` thì dựng thêm `docs/BaoCao.docx` bằng python-docx.
- Tệp HTML dùng `latex.css` (báo cáo nộp `BaoCaoKyThuatMang`) được trình bày theo phong cách báo cáo LaTeX:
  trang bìa có tên trường, mục lục có số trang và dấu chấm dẫn, đánh số mục, đầu trang/số trang. Số trang trong
  mục lục cần thư viện `pypdf` (tùy chọn, requirements-dev.txt): dựng hai lượt, đọc trang đích của từng liên kết
  mục lục ở lượt một rồi điền vào lượt hai. Không có `pypdf` thì mục lục vẫn bấm được nhưng không ghi số trang.

Chạy: python tools/build_docs.py [Ten1 Ten2 ...]
"""
from __future__ import annotations

import datetime as dt
import html
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "src"
OUT = ROOT / "docs"
EDGE_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


def find_edge() -> Path | None:
    for p in EDGE_CANDIDATES:
        if p.exists():
            return p
    w = shutil.which("msedge")
    return Path(w) if w else None


def edge_pdf(edge: Path, src: Path, dest: Path) -> bool:
    """In HTML → PDF bằng Edge không giao diện.

    Edge KHÔNG ghi được tệp PDF vào đường dẫn có ký tự tiếng Việt (ví dụ "C:/HỌC TẬP/…"): lệnh trả mã 0
    nhưng không tạo tệp. Vì vậy in ra thư mục tạm (đường dẫn ASCII) rồi chuyển về docs/.
    """
    tmpdir = Path(tempfile.mkdtemp(prefix="ogk_pdf_"))
    tmp_pdf = tmpdir / "out.pdf"
    cmd = [str(edge), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run",
           f"--user-data-dir={tmpdir / 'profile'}", "--allow-file-access-from-files", "--virtual-time-budget=4000",
           f"--print-to-pdf={tmp_pdf}", src.resolve().as_uri()]
    try:
        subprocess.run(cmd, check=True, timeout=180, capture_output=True)
        # Edge có thể trả về trước khi ghi xong PDF lớn → chờ tới khi kích thước tệp đứng yên (tối đa 3 phút)
        last, stable = -1, 0
        for _ in range(360):
            size = tmp_pdf.stat().st_size if tmp_pdf.exists() else 0
            stable = stable + 1 if size and size == last else 0
            if stable >= 4:
                break
            last = size
            time.sleep(0.5)
        if not (tmp_pdf.exists() and tmp_pdf.stat().st_size > 1000):
            return False
        shutil.move(str(tmp_pdf), str(dest))
        return True
    except (subprocess.SubprocessError, OSError) as exc:
        print(f"  Edge lỗi: {exc}")
        return False
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def reportlab_pdf(src: Path, dest: Path) -> None:
    """Dự phòng: trích văn bản từ HTML và dàn trang đơn giản (giữ dấu tiếng Việt)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    fonts = ROOT / "assets" / "fonts"
    pdfmetrics.registerFont(TTFont("BVP", str(fonts / "BeVietnamPro-Regular.ttf")))
    pdfmetrics.registerFont(TTFont("BVPB", str(fonts / "BeVietnamPro-Bold.ttf")))
    text = src.read_text(encoding="utf-8")
    text = re.sub(r"<(script|style|svg)[\s\S]*?</\1>", "", text)
    blocks = re.split(r"</(?:p|h1|h2|h3|li|tr|div)>", text)
    body = ParagraphStyle("b", fontName="BVP", fontSize=10, leading=14)
    head = ParagraphStyle("h", fontName="BVPB", fontSize=13, leading=17, spaceBefore=8)
    story = []
    for b in blocks:
        is_head = bool(re.search(r"<h[1-3]", b))
        clean = html.unescape(re.sub(r"<[^>]+>", " ", b)).strip()
        clean = re.sub(r"\s+", " ", clean)
        if clean:
            story.append(Paragraph(html.escape(clean), head if is_head else body))
            story.append(Spacer(1, 3))
    SimpleDocTemplate(str(dest), pagesize=A4).build(story)


def md_table_to_html(md: str) -> tuple[str, str]:
    """Đổi bảng markdown trong *_summary.md thành HTML; trả về (điều kiện đo, bảng HTML)."""
    env, rows = "", []
    for line in md.splitlines():
        if line.startswith("Điều kiện đo:"):
            env = line.split(":", 1)[1].strip()
        elif line.startswith("|") and not set(line.replace("|", "").strip()) <= {"-"}:
            rows.append([c.strip() for c in line.strip("|").split("|")])
    if not rows:
        return env, '<div class="todo">[SINH VIÊN ĐO VÀ ĐIỀN] — chưa có tệp kết quả.</div>'
    head = "".join(f"<th>{html.escape(c)}</th>" for c in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
    return env, f'<table class="lien"><tr>{head}</tr>{body}</table>'


def render_m4(src: Path) -> Path:
    """Chuẩn bị bản HTML để in: ghép các phần `<!--INCLUDE:ten_tep.html-->` (lấy nội dung trong <body>) và chèn
    bảng kết quả đo thật (tests/results/m4/*_summary.md) vào chỗ đánh dấu M4."""
    text = src.read_text(encoding="utf-8")
    for m in re.finditer(r"<!--INCLUDE:([\w.\-]+)-->", text):
        part = (src.parent / m.group(1)).read_text(encoding="utf-8")
        body = re.search(r"<body[^>]*>([\s\S]*)</body>", part)
        text = text.replace(m.group(0), body.group(1) if body else part)
    if "<!--M4_" not in text:
        out = src.with_name(f"_render_{src.name}")
        out.write_text(text, encoding="utf-8")
        return out
    m4 = ROOT / "tests" / "results" / "m4"
    env_used = env_svc = ""
    for marker, fname in [("M4_RESOURCES", "resources_summary.md"), ("M4_DNS", "dns_summary.md"),
                          ("M4_POLICY", "policy_latency_summary.md"), ("M4_FALLBACK", "fallback_summary.md"),
                          ("M4_SVC_RESOURCES", "service_resources_summary.md"), ("M4_SVC_DNS", "service_dns_summary.md"),
                          ("M4_SVC_POLICY", "service_policy_latency_summary.md")]:
        f = m4 / fname
        env, table = md_table_to_html(f.read_text(encoding="utf-8")) if f.exists() else ("", md_table_to_html("")[1])
        if marker.startswith("M4_SVC"):   # đo trong máy ảo (dịch vụ thật): điều kiện đo khác, ghi riêng
            env_svc = env_svc or env
        else:
            env_used = env_used or env
        if f.exists():
            table += f'<p class="small">Số liệu gốc: <code>tests/results/m4/{fname.replace("_summary.md", "")}*.csv</code></p>'
        text = text.replace(f"<!--{marker}-->", table)
    text = text.replace("<!--M4_ENV-->", html.escape(env_used) or "[SINH VIÊN ĐO VÀ ĐIỀN]")
    text = text.replace("<!--M4_SVC_ENV-->", html.escape(env_svc) or "[SINH VIÊN ĐO VÀ ĐIỀN]")
    out = src.with_name(f"_render_{src.name}")
    out.write_text(text, encoding="utf-8")
    return out


UNI_HEADER = ("ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH", "TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN", "KHOA CÔNG NGHỆ THÔNG TIN")
HEAD_RIGHT = "Trường Đại học Khoa học Tự nhiên – ĐHQG-HCM\\A Khoa Công nghệ Thông tin"
_NUM = re.compile(r"^((?:M?\d+[A-Z]?)(?:\.\d+)*)\.?\s+(.*)$", re.S)


def _plain(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def _css_string(text: str) -> str:
    """Chuỗi CSS trong nháy kép; giữ nguyên \\A (xuống dòng trong content)."""
    return '"' + text.replace('"', '\\"') + '"'


def latexify(text: str, today: dt.date | None = None) -> tuple[str, list[dict]]:
    """Trình bày lại (KHÔNG đổi nội dung) theo kiểu báo cáo LaTeX. Trả (HTML có chỗ đặt @@TOC@@, danh sách mục).

    - <section class="cover"> → trang bìa: tên trường, kẻ ngang, tiêu đề, đề tài, các dòng cũ của bìa.
    - <ol class="toc"> cũ (chỉ liệt kê tên mục) → mục lục sinh từ h2/h3, có liên kết.
    - Số mục đầu tiêu đề ("M1.", "1.2.") tách thành <span class="secnum"> như lệnh section của LaTeX.
    """
    today = today or dt.date.today()
    cover = re.search(r'<section class="cover">(.*?)</section>', text, re.S)
    inner = re.sub(r'<ol class="toc">.*?</ol>', "", cover.group(1), flags=re.S)
    title = re.search(r"<h1>(.*?)</h1>", inner, re.S).group(1)
    subs = re.findall(r'<p class="sub">(.*?)</p>', inner, re.S)
    team = re.findall(r"<p>(.*?)</p>", inner, re.S)
    notes = re.findall(r'<div class="note">.*?</div>', inner, re.S)
    course, topic = "Đồ án môn học", ""
    if subs and "—" in subs[0]:
        course, topic = (x.strip() for x in subs[0].split("—", 1))
    elif subs:
        topic = subs[0]
    logo = '<img class="uni-logo" src="img/logo_hcmus.png" alt="Logo Trường ĐH KHTN">' if (SRC / "img" / "logo_hcmus.png").exists() else "<hr>"
    page = ['<section class="titlepage"><div class="uni">',
            f'<div class="uni-parent">{UNI_HEADER[0]}</div><div class="uni-school">{UNI_HEADER[1]}</div>',
            f'<div class="smallcaps">{UNI_HEADER[2]}</div></div>{logo}',
            f"<h1>{title}</h1>"]
    if topic:
        page.append(f'<div class="topic">Đề tài: {topic}</div>')
    page.append(f'<div class="course">{course}</div>')
    if len(subs) > 1:
        page.append(f'<div class="tagline">{subs[1]}</div>')
    page += [f'<div class="team">{t}</div>' for t in team]
    page.append(f'<div class="date">Tp. Hồ Chí Minh, tháng {today.month} năm {today.year}</div>')
    rest = subs[2:] + notes
    if rest:
        page.append('<div class="abstract">' + "".join(r if r.startswith("<div") else f"<p>{r}</p>" for r in rest)
                    + "</div>")
    page.append("</section>")
    text = text[:cover.start()] + "".join(page) + "\n@@TOC@@\n" + text[cover.end():]

    entries: list[dict] = []

    def tag(m: re.Match) -> str:
        level = 1 if m.group(1) == "h2" else 2
        attrs, body = m.group(2), m.group(3)
        plain = _plain(body)
        nm = _NUM.match(plain)
        num, name = (nm.group(1), nm.group(2)) if nm else ("", plain)
        tid = f"sec{len(entries) + 1}"
        entries.append({"id": tid, "level": level, "num": num, "title": name})
        if nm:  # tách số mục trong HTML gốc (giữ nguyên định dạng phần chữ)
            body = re.sub(r"^\s*" + re.escape(nm.group(1)) + r"\.?\s+", "", body, count=1)
            body = f'<span class="secnum">{html.escape(num)}</span>{body}'
        return f'<{m.group(1)} id="{tid}"{attrs}>{body}</{m.group(1)}>'

    head, sep, body = text.partition("@@TOC@@")
    body = re.sub(r"<(h[23])([^>]*)>(.*?)</\1>", tag, body, flags=re.S)
    short = _plain(title)
    style = ("<style>@page { @top-left { content: %s; } @top-right { content: %s; white-space: pre; text-align: right; } }"
             "@page { @top-left { font-family: 'Times New Roman', serif; font-size: 9pt; vertical-align: bottom;"
             " border-bottom: 0.5pt solid #000; padding-bottom: 2pt; margin-bottom: 4mm; }"
             " @top-right { font-family: 'Times New Roman', serif; font-size: 9pt; vertical-align: bottom;"
             " border-bottom: 0.5pt solid #000; padding-bottom: 2pt; margin-bottom: 4mm; } }"
             # trang bìa không có đầu trang (phải đặt SAU quy tắc trên mới thắng trong Edge)
             "@page :first { @top-left { content: none; border: none; } @top-right { content: none; border: none; } }"
             "</style>") % (_css_string(short),
                                                                                    _css_string(HEAD_RIGHT))
    head = head.replace("</head>", style + "</head>", 1)
    return head + sep + body, entries


def toc_html(entries: list[dict], pages: dict[str, int] | None = None) -> str:
    rows = []
    for e in entries:
        p = str(pages.get(e["id"], "")) if pages else ""
        rows.append(f'<a class="l{e["level"]}" href="#{e["id"]}"><span class="n">{html.escape(e["num"])}</span>'
                    f'<span class="t">{html.escape(e["title"])}</span><span class="lead"></span>'
                    f'<span class="p">{p}</span></a>')
    return f'<section class="toc-page"><h2>Mục lục</h2><nav class="toc-latex">{"".join(rows)}</nav></section>'


def toc_link_pages(pdf: Path, count: int) -> list[int] | None:
    """Trang đích (1-based) của `count` liên kết đầu tiên trong PDF, theo thứ tự trên trang. Cần pypdf."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return None
    r = PdfReader(str(pdf))
    index = {pg.indirect_reference.idnum: i for i, pg in enumerate(r.pages)}
    found: list[int] = []
    for page in r.pages[:12]:
        links = []
        for a in page.get("/Annots") or []:
            a = a.get_object()
            if a.get("/Subtype") != "/Link":
                continue
            dest = a.get("/Dest") or (a["/A"].get("/D") if "/A" in a and a["/A"].get("/S") == "/GoTo" else None)
            if dest is None:
                continue
            if isinstance(dest, str) or hasattr(dest, "startswith"):
                d = r.named_destinations.get(str(dest))
                target = r.get_destination_page_number(d) if d is not None else None
            else:
                target = index.get(dest[0].idnum)
            if target is not None:
                rect = [float(x) for x in a["/Rect"]]
                links.append((-rect[3], rect[0], target + 1))
        found += [t for _, _, t in sorted(links)]
        if len(found) >= count:
            return found[:count]
    return found[:count] if len(found) == count else None


def build_latex(edge: Path, rendered: Path, dest: Path) -> bool:
    """Dựng PDF kiểu LaTeX; có pypdf thì hai lượt để mục lục có số trang."""
    text, entries = latexify(rendered.read_text(encoding="utf-8"))
    rendered.write_text(text.replace("@@TOC@@", toc_html(entries, {e["id"]: 888 for e in entries})), encoding="utf-8")
    if not edge_pdf(edge, rendered, dest):
        return False
    found = toc_link_pages(dest, len(entries))
    if found is None:  # không có pypdf: mục lục không số trang
        rendered.write_text(text.replace("@@TOC@@", toc_html(entries)), encoding="utf-8")
        print("  (không có pypdf: mục lục không ghi số trang)")
        return edge_pdf(edge, rendered, dest)
    pages = {e["id"]: found[i] for i, e in enumerate(entries)}
    rendered.write_text(text.replace("@@TOC@@", toc_html(entries, pages)), encoding="utf-8")
    ok = edge_pdf(edge, rendered, dest)
    again = toc_link_pages(dest, len(entries)) if ok else None
    if again and again != found:
        print("  CẢNH BÁO: số trang mục lục xê dịch giữa hai lượt — kiểm tra lại")
    return ok


def main(names: list[str]) -> int:
    edge = find_edge()
    print("Edge:", edge or "không có — dùng reportlab dự phòng")
    sources = sorted(x for x in SRC.glob("*.html") if not x.name.startswith("_"))
    if names:
        sources = [s for s in sources if s.stem in names]
    rc = 0
    for src in sources:
        dest = OUT / f"{src.stem}.pdf"
        print(f"- {src.name} → {dest.relative_to(ROOT)}")
        rendered = render_m4(src)
        latex = 'href="latex.css"' in src.read_text(encoding="utf-8")
        if not (edge and (build_latex(edge, rendered, dest) if latex else edge_pdf(edge, rendered, dest))):
            try:
                reportlab_pdf(rendered, dest)
                print("  (đã dựng bằng reportlab dự phòng)")
            except Exception as exc:  # noqa: BLE001
                print(f"  LỖI: {exc}")
                rc = 1
    baocao = ROOT / "tools" / "build_baocao.py"
    if baocao.exists() and (not names or "BaoCao" in names):
        print("- BaoCao.docx")
        rc |= subprocess.call([sys.executable, str(baocao)])
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
