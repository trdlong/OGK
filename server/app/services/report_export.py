"""Xuất báo cáo tuần ra CSV (UTF-8 có BOM) và PDF (reportlab + phông Be Vietnam Pro) — F3.6.

- CSV có BOM (﻿) để Excel trên Windows nhận đúng UTF-8, hiển thị đúng tiếng Việt.
- PDF dùng phông Be Vietnam Pro (giấy phép OFL) ĐÓNG GÓI SẴN trong assets/fonts — không tải từ
  mạng (ràng buộc C3) và có đủ dấu tiếng Việt.
"""
from __future__ import annotations

import csv
import io
from html import escape
from pathlib import Path

from sqlalchemy.orm import Session

from ..models import Child
from .report_service import build_report

FONT_DIR = Path(__file__).resolve().parents[3] / "assets" / "fonts"
_fonts_registered = False


def _cell(value):
    """Excel coi ô bắt đầu bằng = + - @ là công thức; thêm dấu nháy để tên lạ không chạy thành lệnh."""
    return "'" + value if isinstance(value, str) and value[:1] in ("=", "+", "-", "@") else value


def report_csv(db: Session, child: Child) -> bytes:
    """Báo cáo 7 ngày dạng CSV: các khối 'Theo ngày', 'Top ứng dụng', 'Top tên miền', 'Bị chặn'."""
    rep = build_report(db, child.id, 7)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Báo cáo tuần OGK", _cell(child.display_name), rep["today"]])
    w.writerow([])
    w.writerow(["Ngày", "Phút sử dụng"])
    for d in rep["daily"][-7:]:
        w.writerow([d["day"], d["minutes"]])
    w.writerow([])
    w.writerow(["Top ứng dụng", "Phút", "Số lần"])
    for a in rep["top_apps"]:
        w.writerow([_cell(a["subject"]), a["minutes"], a["count"]])
    w.writerow([])
    w.writerow(["Top tên miền", "Phút (ước lượng)", "Số khoảng 5 phút"])
    for a in rep["top_domains"]:
        w.writerow([_cell(a["subject"]), a["minutes"], a["count"]])
    w.writerow([])
    w.writerow(["Số lần bị chặn", "Ứng dụng", rep["blocked"]["apps"], "Tên miền", rep["blocked"]["domains"]])
    return ("﻿" + buf.getvalue()).encode("utf-8")


def _register_fonts() -> None:
    global _fonts_registered
    if _fonts_registered:
        return
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    pdfmetrics.registerFont(TTFont("BeVietnamPro", str(FONT_DIR / "BeVietnamPro-Regular.ttf")))
    pdfmetrics.registerFont(TTFont("BeVietnamPro-Bold", str(FONT_DIR / "BeVietnamPro-Bold.ttf")))
    _fonts_registered = True


def report_pdf(db: Session, child: Child) -> bytes:
    """Báo cáo 7 ngày dạng PDF A4: bảng theo ngày, top ứng dụng, top tên miền, số lần bị chặn."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    _register_fonts()
    rep = build_report(db, child.id, 7)
    teal = colors.HexColor("#0F5E63")
    h1 = ParagraphStyle("h1", fontName="BeVietnamPro-Bold", fontSize=18, textColor=teal, spaceAfter=6)
    h2 = ParagraphStyle("h2", fontName="BeVietnamPro-Bold", fontSize=13, textColor=teal, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("b", fontName="BeVietnamPro", fontSize=10, leading=14)

    def table(rows: list[list], widths: list[float]) -> Table:
        t = Table(rows, colWidths=widths)
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "BeVietnamPro"),
            ("FONTNAME", (0, 0), (-1, 0), "BeVietnamPro-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E3F1EF")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D6D3")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm, title="Báo cáo tuần OGK")
    story = [
        Paragraph(f"Báo cáo tuần — {escape(child.display_name)}", h1),  # reportlab đọc <…> như thẻ
        Paragraph(f"Ngày lập: {rep['today']}. Dữ liệu gồm: tên ứng dụng, tên miền cấp hai, thời lượng, "
                  "thời điểm. OGK không ghi nội dung tin nhắn, chữ gõ, hình màn hình hay địa chỉ trang cụ thể.", body),
        Paragraph("Thời gian dùng máy theo ngày", h2),
        table([["Ngày", "Phút"]] + [[d["day"], str(d["minutes"])] for d in rep["daily"][-7:]], [60 * mm, 30 * mm]),
        Paragraph("Top 10 ứng dụng", h2),
        table([["Ứng dụng", "Phút", "Số lần"]] + [[a["subject"], str(a["minutes"]), str(a["count"])]
                                                 for a in rep["top_apps"]],
              [80 * mm, 25 * mm, 25 * mm]),
        Paragraph("Top 10 tên miền", h2),
        table([["Tên miền", "Phút (ước lượng)", "Khoảng 5 phút"]] +
              [[a["subject"], str(a["minutes"]), str(a["count"])] for a in rep["top_domains"]],
              [80 * mm, 35 * mm, 30 * mm]),
        Paragraph("Số lần bị chặn", h2),
        table([["Ứng dụng", "Tên miền", "Tổng"],
               [str(rep["blocked"]["apps"]), str(rep["blocked"]["domains"]), str(rep["blocked"]["total"])]],
              [40 * mm, 40 * mm, 40 * mm]),
        Spacer(1, 6),
    ]
    doc.build(story)
    return buf.getvalue()
