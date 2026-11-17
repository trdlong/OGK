"""Dựng tài liệu PDF/DOCX trong docs/ (mục 11, build_docs.bat).

- Mỗi tệp `docs/src/<Ten>.html` → `docs/<Ten>.pdf` bằng Microsoft Edge không giao diện
  (`msedge --headless --print-to-pdf`). Phông Be Vietnam Pro nạp từ `assets/fonts` (không tải mạng — C3).
- Không có Edge → dự phòng bằng reportlab (chỉ văn bản, giữ dấu tiếng Việt).
- Nếu có `tools/build_baocao.py` thì dựng thêm `docs/BaoCao.docx` bằng python-docx.

Chạy: python tools/build_docs.py [Ten1 Ten2 ...]
"""
from __future__ import annotations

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

    Edge KHÔNG ghi được tệp PDF vào đường dẫn có ký tự tiếng Việt (ví dụ "C:\HỌC TẬP\…"): lệnh trả mã 0
    nhưng không tạo tệp. Vì vậy in ra thư mục tạm (đường dẫn ASCII) rồi chuyển về docs/.
    """
    tmpdir = Path(tempfile.mkdtemp(prefix="ogk_pdf_"))
    tmp_pdf = tmpdir / "out.pdf"
    cmd = [str(edge), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run",
           f"--user-data-dir={tmpdir / 'profile'}", "--allow-file-access-from-files", "--virtual-time-budget=4000",
           f"--print-to-pdf={tmp_pdf}", src.resolve().as_uri()]
    try:
        subprocess.run(cmd, check=True, timeout=180, capture_output=True)
        for _ in range(20):  # Edge có thể ghi xong tệp chậm hơn một chút sau khi thoát
            if tmp_pdf.exists() and tmp_pdf.stat().st_size > 1000:
                break
            time.sleep(0.25)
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
    return env, f"<table><tr>{head}</tr>{body}</table>"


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
    env_used = ""
    for marker, fname in [("M4_RESOURCES", "resources_summary.md"), ("M4_DNS", "dns_summary.md"),
                          ("M4_POLICY", "policy_latency_summary.md")]:
        f = m4 / fname
        env, table = md_table_to_html(f.read_text(encoding="utf-8")) if f.exists() else ("", md_table_to_html("")[1])
        env_used = env_used or env
        if f.exists():
            table += f'<p class="small">Số liệu gốc: <code>tests/results/m4/{fname.replace("_summary.md", "")}*.csv</code></p>'
        text = text.replace(f"<!--{marker}-->", table)
    text = text.replace("<!--M4_ENV-->", html.escape(env_used) or "[SINH VIÊN ĐO VÀ ĐIỀN]")
    out = src.with_name(f"_render_{src.name}")
    out.write_text(text, encoding="utf-8")
    return out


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
        if not (edge and edge_pdf(edge, rendered, dest)):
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
