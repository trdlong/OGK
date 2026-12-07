"""Shared analytics builder (Parent + Kid NT5) & hardened CSV/PDF report exporters (F3.2, F3.3, F3.6)."""
from __future__ import annotations

import csv
import datetime as dt
import io
import threading
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .schema_models import ActivityEvent, DailySummary, KidProfile, KidRequest, utc_now

_FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")
_pdf_font_lock = threading.Lock()
_pdf_font_ready: tuple[str, str] | None = None


def local_date(tz_offset_min: int = 420) -> dt.date:
    return (utc_now() + dt.timedelta(minutes=tz_offset_min)).date()


def _utc_window(days: int, tz_offset_min: int = 420) -> tuple[dt.datetime, dt.datetime]:
    today = local_date(tz_offset_min)
    s_loc = dt.datetime.combine(today - dt.timedelta(days=days - 1), dt.time())
    e_loc = dt.datetime.combine(today + dt.timedelta(days=1), dt.time())
    return s_loc - dt.timedelta(minutes=tz_offset_min), e_loc - dt.timedelta(minutes=tz_offset_min)


def today_active_seconds(db: Session, kid_id: int, tz_offset_min: int = 420) -> int:
    iso = local_date(tz_offset_min).isoformat()
    val = db.scalar(
        select(func.sum(DailySummary.used_sec)).where(DailySummary.kid_id == kid_id, DailySummary.day == iso)
    )
    return int(val or 0)


def daily_series(db: Session, kid_id: int, days: int = 7, tz_offset_min: int = 420) -> list[dict]:
    today = local_date(tz_offset_min)
    start = today - dt.timedelta(days=days - 1)
    rows = db.execute(
        select(DailySummary.day, func.sum(DailySummary.used_sec))
        .where(DailySummary.kid_id == kid_id, DailySummary.day >= start.isoformat(), DailySummary.day <= today.isoformat())
        .group_by(DailySummary.day)
    ).all()
    by_day = {d: int(s or 0) for d, s in rows}
    return [
        {"day": (start + dt.timedelta(days=i)).isoformat(), "minutes": round(by_day.get((start + dt.timedelta(days=i)).isoformat(), 0) / 60)}
        for i in range(days)
    ]


def weekly_series(db: Session, kid_id: int, weeks: int = 4, tz_offset_min: int = 420) -> list[dict]:
    today = local_date(tz_offset_min)
    this_mon = today - dt.timedelta(days=today.weekday())
    first_mon = this_mon - dt.timedelta(weeks=weeks - 1)
    rows = db.execute(
        select(DailySummary.day, func.sum(DailySummary.used_sec))
        .where(DailySummary.kid_id == kid_id, DailySummary.day >= first_mon.isoformat(), DailySummary.day <= today.isoformat())
        .group_by(DailySummary.day)
    ).all()
    totals = {first_mon + dt.timedelta(weeks=i): 0 for i in range(weeks)}
    for day_str, sec in rows:
        try:
            d = dt.date.fromisoformat(day_str)
        except ValueError:
            continue
        mon = d - dt.timedelta(days=d.weekday())
        if mon in totals:
            totals[mon] += int(sec or 0)
    return [{"week_start": m.isoformat(), "minutes": round(v / 60)} for m, v in sorted(totals.items())]


def top_ranked(db: Session, kid_id: int, etype: str, days: int, limit: int = 10, tz_offset_min: int = 420) -> list[dict]:
    start, end = _utc_window(days, tz_offset_min)
    rows = db.execute(
        select(ActivityEvent.subject, func.sum(ActivityEvent.duration_sec), func.count())
        .where(
            ActivityEvent.child_id == kid_id,
            ActivityEvent.type == etype,
            ActivityEvent.ts >= start,
            ActivityEvent.ts < end,
        )
        .group_by(ActivityEvent.subject)
        .order_by(func.sum(ActivityEvent.duration_sec).desc(), func.count().desc())
        .limit(limit)
    ).all()
    return [{"subject": s, "minutes": round((d or 0) / 60), "count": c} for s, d, c in rows]


def blocked_summary(db: Session, kid_id: int, days: int, tz_offset_min: int = 420) -> dict:
    start, end = _utc_window(days, tz_offset_min)
    counts = dict(
        db.execute(
            select(ActivityEvent.type, func.count())
            .where(
                ActivityEvent.child_id == kid_id,
                ActivityEvent.ts >= start,
                ActivityEvent.ts < end,
                ActivityEvent.type.in_(("blocked_app", "blocked_domain")),
            )
            .group_by(ActivityEvent.type)
        ).all()
    )
    top = db.execute(
        select(ActivityEvent.subject, ActivityEvent.type, func.count())
        .where(
            ActivityEvent.child_id == kid_id,
            ActivityEvent.ts >= start,
            ActivityEvent.ts < end,
            ActivityEvent.type.in_(("blocked_app", "blocked_domain")),
        )
        .group_by(ActivityEvent.subject, ActivityEvent.type)
        .order_by(func.count().desc())
        .limit(10)
    ).all()
    apps_n = counts.get("blocked_app", 0)
    dom_n = counts.get("blocked_domain", 0)
    return {
        "apps": apps_n,
        "domains": dom_n,
        "total": apps_n + dom_n,
        "top": [{"subject": s, "type": t, "count": c} for s, t, c in top],
    }


def serialize_request(r: KidRequest, kid_name: str = "") -> dict:
    return {
        "id": r.id,
        "kid_id": r.kid_id,
        "kid_name": kid_name,
        "kind": r.kind,
        "minutes": r.minutes,
        "subject": r.subject,
        "reason": r.reason,
        "status": r.status,
        "reply_text": r.reply_text,
        "created_at": r.created_at.isoformat(timespec="seconds") + "Z",
        "decided_at": r.decided_at.isoformat(timespec="seconds") + "Z" if r.decided_at else None,
    }


def build_shared_analytics(db: Session, kid_id: int, days: int = 7, tz_offset_min: int = 420) -> dict:
    weeks = max(4, min(13, (days + 6) // 7))
    reqs = list(
        db.scalars(select(KidRequest).where(KidRequest.kid_id == kid_id).order_by(KidRequest.created_at.desc()).limit(25))
    )
    return {
        "days": days,
        "today": local_date(tz_offset_min).isoformat(),
        "today_minutes": round(today_active_seconds(db, kid_id, tz_offset_min) / 60),
        "daily": daily_series(db, kid_id, days, tz_offset_min),
        "weekly": weekly_series(db, kid_id, weeks, tz_offset_min),
        "top_apps": top_ranked(db, kid_id, "app_stop", days, 10, tz_offset_min),
        "top_domains": top_ranked(db, kid_id, "domain_query", days, 10, tz_offset_min),
        "blocked": blocked_summary(db, kid_id, days, tz_offset_min),
        "requests": [serialize_request(r) for r in reqs],
    }


# ---------- Hardened Exporters (CSV Formula Shield + ReportLab XML Escape) ----------
def csv_safe_cell(val) -> str:
    s = str(val)
    if s.lstrip(" ").startswith(_FORMULA_STARTS):
        return "'" + s
    return s


def export_csv_bytes(db: Session, kid: KidProfile, days: int = 7, tz_offset_min: int = 420) -> bytes:
    rep = build_shared_analytics(db, kid.id, days, tz_offset_min)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([csv_safe_cell(f"Báo cáo OpenGuard Kids ({days} ngày)"), csv_safe_cell(kid.nickname), rep["today"]])
    w.writerow([])
    w.writerow(["Ngày", "Phút sử dụng"])
    for d in rep["daily"]:
        w.writerow([d["day"], d["minutes"]])
    w.writerow([])
    w.writerow(["Top 10 ứng dụng", "Phút", "Số phiên"])
    for a in rep["top_apps"]:
        w.writerow([csv_safe_cell(a["subject"]), a["minutes"], a["count"]])
    w.writerow([])
    w.writerow(["Top 10 tên miền (cấp 2)", "Lượt ghi nhận"])
    for d in rep["top_domains"]:
        w.writerow([csv_safe_cell(d["subject"]), d["count"]])
    w.writerow([])
    w.writerow(["Bị chặn ứng dụng", rep["blocked"]["apps"], "Bị chặn tên miền", rep["blocked"]["domains"]])
    return buf.getvalue().encode("utf-8-sig")


def _ensure_vietnamese_pdf_fonts() -> tuple[str, str]:
    global _pdf_font_ready
    if _pdf_font_ready is not None:
        return _pdf_font_ready
    with _pdf_font_lock:
        if _pdf_font_ready is not None:
            return _pdf_font_ready
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        candidates = [
            (Path(r"C:\Windows\Fonts\segoeui.ttf"), Path(r"C:\Windows\Fonts\segoeuib.ttf")),
            (Path(r"C:\Windows\Fonts\arial.ttf"), Path(r"C:\Windows\Fonts\arialbd.ttf")),
            (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
        ]
        for reg_p, bold_p in candidates:
            if reg_p.exists() and bold_p.exists():
                pdfmetrics.registerFont(TTFont("OGK-Reg", str(reg_p)))
                pdfmetrics.registerFont(TTFont("OGK-Bold", str(bold_p)))
                _pdf_font_ready = ("OGK-Reg", "OGK-Bold")
                return _pdf_font_ready
        _pdf_font_ready = ("Helvetica", "Helvetica-Bold")
        return _pdf_font_ready


def export_pdf_bytes(db: Session, kid: KidProfile, days: int = 7, tz_offset_min: int = 420) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    reg_f, bold_f = _ensure_vietnamese_pdf_fonts()
    rep = build_shared_analytics(db, kid.id, days, tz_offset_min)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=42, rightMargin=42, topMargin=42, bottomMargin=42)
    h1 = ParagraphStyle("H1", fontName=bold_f, fontSize=16, leading=22, textColor=colors.HexColor("#273469"))
    h2 = ParagraphStyle("H2", fontName=bold_f, fontSize=11, leading=16, textColor=colors.HexColor("#273469"))
    body = ParagraphStyle("Body", fontName=reg_f, fontSize=9.5, leading=14, textColor=colors.HexColor("#181C2E"))

    # Strictly XML-escape all user-controlled text to prevent ReportLab XML/<img> injection!
    safe_kid = xml_escape(kid.nickname)
    total_min = sum(d["minutes"] for d in rep["daily"])

    story = [
        Paragraph(f"OpenGuard Kids — Báo cáo đồng hành {days} ngày", h1),
        Paragraph(f"Hồ sơ: <b>{safe_kid}</b> · Ngày xuất: {xml_escape(rep['today'])} · Tổng thời lượng: <b>{total_min} phút</b>", body),
        Paragraph("Chỉ lưu tên ứng dụng, tên miền cấp 2 và tổng thời lượng (NT2). Trẻ xem cùng bộ dữ liệu này (NT5).", body),
        Spacer(1, 14),
        Paragraph("Top ứng dụng sử dụng", h2),
        Spacer(1, 6),
    ]

    app_rows = [["Ứng dụng", "Thời lượng (phút)", "Số phiên"]] + [
        [xml_escape(a["subject"]), str(a["minutes"]), str(a["count"])] for a in rep["top_apps"]
    ]
    if len(app_rows) == 1:
        app_rows.append(["(Chưa có dữ liệu)", "0", "0"])
    t_apps = Table(app_rows, colWidths=[260, 120, 110])
    t_apps.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), bold_f),
                ("FONTNAME", (0, 1), (-1, -1), reg_f),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF1FA")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D2D7E8")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story += [t_apps, Spacer(1, 14), Paragraph("Top tên miền truy cập (chỉ tên miền cấp 2)", h2), Spacer(1, 6)]

    dom_rows = [["Tên miền", "Số lượt ghi nhận"]] + [
        [xml_escape(d["subject"]), str(d["count"])] for d in rep["top_domains"]
    ]
    if len(dom_rows) == 1:
        dom_rows.append(["(Chưa có dữ liệu)", "0"])
    t_doms = Table(dom_rows, colWidths=[320, 170])
    t_doms.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), bold_f),
                ("FONTNAME", (0, 1), (-1, -1), reg_f),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF1FA")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D2D7E8")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story += [
        t_doms,
        Spacer(1, 14),
        Paragraph(
            f"Tổng số lượt chặn: <b>{rep['blocked']['total']}</b> ({rep['blocked']['apps']} ứng dụng, {rep['blocked']['domains']} website).",
            body,
        ),
    ]
    doc.build(story)
    return buf.getvalue()
