"""Tổng hợp báo cáo cho dashboard phụ huynh và màn hình của trẻ (F3.2, F3.3, NT5).

Phụ huynh và trẻ dùng CHUNG hàm `build_report()` → bảo đảm trẻ thấy cùng bộ số liệu (NT5),
chỉ khác cách trình bày ở giao diện.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import ChildRequest, DailyUsage, Event, Policy
from ..models.core import utcnow
from .background_noise import HIDDEN_BY_EVENT

TZ_OFFSET_MIN = 420  # UTC+7


def local_today() -> dt.date:
    return (utcnow() + dt.timedelta(minutes=TZ_OFFSET_MIN)).date()


def is_local_today(ts: dt.datetime | None) -> bool:
    """Mốc giờ UTC này có thuộc ngày hôm nay (giờ Việt Nam) không."""
    return ts is not None and (ts + dt.timedelta(minutes=TZ_OFFSET_MIN)).date() == local_today()


def base_quota_today(settings: dict) -> int:
    q = settings["quota"]
    return q["weekend_min"] if local_today().weekday() >= 5 else q["weekday_min"]


def today_quota(db: Session, child_id: int, settings: dict, devices: list) -> tuple[int, int]:
    """(hạn mức hôm nay, trong đó bao nhiêu phút là cho thêm). Giờ cho thêm chỉ có hiệu lực trong ngày.

    Máy con báo số đã dùng và số còn lại; cộng hai số ra hạn mức thật của hôm nay theo bản luật MÁY ĐANG GIỮ, nên phải
    trừ hạn mức của đúng bản đó. Bố mẹ vừa đổi hạn mức của hôm nay thì phần cho thêm hết hiệu lực (runtime của máy con
    cũng làm vậy), nhờ thế con số trên dashboard không nhảy qua nhảy lại trong lúc máy con đang cập nhật.
    """
    from .policy_service import policy_settings
    base = base_quota_today(settings)
    fresh = [d for d in devices if is_local_today(d.last_seen) and d.remaining_sec is not None]
    if not fresh:
        return base, 0
    dev = max(fresh, key=lambda d: d.used_today_sec)
    held = db.scalar(select(Policy).where(Policy.child_id == child_id, Policy.version == dev.policy_version_ack))
    if held is None or base_quota_today(policy_settings(held)) != base:
        return base, 0
    # Làm tròn XUỐNG như "Màn hình của em" để ba nơi cùng một số; +2 giây vì hai số máy con gửi đã bị cắt phần lẻ
    bonus = max(0, (dev.used_today_sec + dev.remaining_sec + 2) // 60 - base)
    return base + bonus, bonus


def _range_start_utc(days: int) -> dt.datetime:
    start_local = dt.datetime.combine(local_today() - dt.timedelta(days=days - 1), dt.time())
    return start_local - dt.timedelta(minutes=TZ_OFFSET_MIN)


def daily_minutes(db: Session, child_id: int, days: int = 14) -> list[dict]:
    """Thời lượng dùng máy theo ngày (phút), đủ `days` ngày gần nhất (ngày trống = 0)."""
    start = local_today() - dt.timedelta(days=days - 1)
    rows = db.execute(select(DailyUsage.day, func.sum(DailyUsage.used_sec))
                      .where(DailyUsage.child_id == child_id, DailyUsage.day >= start.isoformat())
                      .group_by(DailyUsage.day)).all()
    by_day = {d: int(s or 0) for d, s in rows}
    out = []
    for i in range(days):
        d = start + dt.timedelta(days=i)
        out.append({"day": d.isoformat(), "minutes": by_day.get(d.isoformat(), 0) // 60})
    return out


def weekly_minutes(db: Session, child_id: int, weeks: int = 8) -> list[dict]:
    """Tổng phút theo tuần (thứ Hai đầu tuần), `weeks` tuần gần nhất."""
    today = local_today()
    this_monday = today - dt.timedelta(days=today.weekday())
    first_monday = this_monday - dt.timedelta(weeks=weeks - 1)
    rows = db.execute(select(DailyUsage.day, func.sum(DailyUsage.used_sec))
                      .where(DailyUsage.child_id == child_id, DailyUsage.day >= first_monday.isoformat())
                      .group_by(DailyUsage.day)).all()
    totals = {first_monday + dt.timedelta(weeks=i): 0 for i in range(weeks)}
    for d, s in rows:
        day = dt.date.fromisoformat(d)
        monday = day - dt.timedelta(days=day.weekday())
        if monday in totals:
            totals[monday] += int(s or 0)
    return [{"week_start": m.isoformat(), "minutes": round(v / 60)} for m, v in sorted(totals.items())]


def top_subjects(db: Session, child_id: int, etype: str, days: int = 7, limit: int = 10) -> list[dict]:
    """Top ứng dụng (app_stop) hoặc tên miền (domain_query) theo tổng thời lượng, bỏ thứ Windows tự chạy ngầm."""
    start = _range_start_utc(days)
    rows = db.execute(select(Event.subject, func.sum(Event.duration_sec), func.count())
                      .where(Event.child_id == child_id, Event.type == etype, Event.ts >= start,
                             func.lower(Event.subject).not_in(HIDDEN_BY_EVENT.get(etype, ())))
                      .group_by(Event.subject)
                      .order_by(func.sum(Event.duration_sec).desc(), func.count().desc())
                      .limit(limit)).all()
    opens = {}
    if etype == "app_stop" and rows:
        # Ứng dụng mở lâu được chốt app_stop nhiều lần (10 phút một lần) → "số lần" phải đếm theo lần MỞ
        opens = dict(db.execute(select(Event.subject, func.count())
                                .where(Event.child_id == child_id, Event.type == "app_start", Event.ts >= start,
                                       Event.subject.in_([r[0] for r in rows]))
                                .group_by(Event.subject)).all())
    return [{"subject": s, "minutes": round((d or 0) / 60), "count": opens.get(s, c)} for s, d, c in rows]


def blocked_counts(db: Session, child_id: int, days: int = 7) -> dict:
    start = _range_start_utc(days)
    rows = db.execute(select(Event.type, func.count())
                      .where(Event.child_id == child_id, Event.ts >= start,
                             Event.type.in_(("blocked_app", "blocked_domain")))
                      .group_by(Event.type)).all()
    d = {t: c for t, c in rows}
    top_blocked = db.execute(select(Event.subject, func.count())
                             .where(Event.child_id == child_id, Event.ts >= start,
                                    Event.type.in_(("blocked_app", "blocked_domain")))
                             .group_by(Event.subject).order_by(func.count().desc()).limit(10)).all()
    return {"apps": d.get("blocked_app", 0), "domains": d.get("blocked_domain", 0),
            "total": d.get("blocked_app", 0) + d.get("blocked_domain", 0),
            "top": [{"subject": s, "count": c} for s, c in top_blocked]}


def request_list(db: Session, child_id: int, limit: int = 50) -> list[dict]:
    rows = db.scalars(select(ChildRequest).where(ChildRequest.child_id == child_id)
                      .order_by(ChildRequest.created_at.desc()).limit(limit))
    return [request_dict(r) for r in rows]


def request_dict(r: ChildRequest) -> dict:
    return {"id": r.id, "child_id": r.child_id, "kind": r.kind, "minutes": r.minutes,
            "subject": r.subject, "reason": r.reason, "status": r.status,
            "response_message": r.response_message,
            "created_at": r.created_at.isoformat(timespec="seconds") + "Z",
            "responded_at": r.responded_at.isoformat(timespec="seconds") + "Z" if r.responded_at else None}


def build_report(db: Session, child_id: int, days: int = 7) -> dict:
    """Báo cáo đầy đủ — dùng chung cho phụ huynh và trẻ (NT5)."""
    return {
        "days": days,
        "today": local_today().isoformat(),
        "daily": daily_minutes(db, child_id, 14),
        "weekly": weekly_minutes(db, child_id, 8),
        "top_apps": top_subjects(db, child_id, "app_stop", days),
        "top_domains": top_subjects(db, child_id, "domain_query", days),
        "blocked": blocked_counts(db, child_id, days),
        "requests": request_list(db, child_id, 20),
    }


def today_report(db: Session, child_id: int) -> dict:
    """Báo cáo 'Hôm nay em đã dùng gì' (F3.3) — cùng nguồn dữ liệu, phạm vi 1 ngày."""
    return {
        "today": local_today().isoformat(),
        "minutes_today": daily_minutes(db, child_id, 1)[0]["minutes"],
        "top_apps": top_subjects(db, child_id, "app_stop", 1, 5),
        "top_domains": top_subjects(db, child_id, "domain_query", 1, 5),
        "blocked": blocked_counts(db, child_id, 1),
        "daily": daily_minutes(db, child_id, 7),
    }
