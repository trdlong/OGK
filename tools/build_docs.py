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
    tmp_profile = ROOT / "docs" / "src" / "_edge_profile"
    cmd = [str(edge), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run",
           f"--user-data-dir={tmp_profile}", "--allow-file-access-from-files", "--virtual-time-budget=4000",
           f"--print-to-pdf={dest}", src.resolve().as_uri()]
    try:
        subprocess.run(cmd, check=True, timeout=180, capture_output=True)
    except (subprocess.SubprocessError, OSError) as exc:
        print(f"  Edge lỗi: {exc}")
        return False
    finally:
        shutil.rmtree(tmp_profile, ignore_errors=True)
    return dest.exists() and dest.stat().st_size > 1000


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


def main(names: list[str]) -> int:
    edge = find_edge()
    print("Edge:", edge or "không có — dùng reportlab dự phòng")
    sources = sorted(SRC.glob("*.html"))
    if names:
        sources = [s for s in sources if s.stem in names]
    rc = 0
    for src in sources:
        dest = OUT / f"{src.stem}.pdf"
        print(f"- {src.name} → {dest.relative_to(ROOT)}")
        if not (edge and edge_pdf(edge, src, dest)):
            try:
                reportlab_pdf(src, dest)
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
