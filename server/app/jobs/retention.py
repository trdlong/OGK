"""Tác vụ tự xóa dữ liệu quá hạn lưu trữ (F3.4: 90 ngày) và dọn phiên/mã hết hạn.

Chạy nền mỗi 6 giờ (đăng ký trong main.py) và một lần khi server khởi động.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import logging

from sqlalchemy import delete
from sqlalchemy.orm import Session

from ..db import new_session
from ..models import (
    AccessToken,
    AuditLog,
    ChildLoginCode,
    ChildRequest,
    Command,
    DailyUsage,
    Event,
    PairingCode,
    Task,
    WebSession,
)
from ..models.core import utcnow

log = logging.getLogger("ogk.retention")


def purge_expired(db: Session, retention_days: int = 90) -> dict:
    """Xóa dữ liệu cũ hơn retention_days. Trả về số dòng đã xóa theo bảng."""
    cutoff = utcnow() - dt.timedelta(days=retention_days)
    cutoff_day = (cutoff + dt.timedelta(hours=7)).date().isoformat()
    now = utcnow()
    counts = {
        "events": db.execute(delete(Event).where(Event.ts < cutoff)).rowcount,
        "daily_usage": db.execute(delete(DailyUsage).where(DailyUsage.day < cutoff_day)).rowcount,
        "child_requests": db.execute(delete(ChildRequest).where(ChildRequest.created_at < cutoff)).rowcount,
        "tasks": db.execute(delete(Task).where(Task.created_at < cutoff)).rowcount,
        "commands": db.execute(delete(Command).where(Command.created_at < cutoff)).rowcount,
        "audit_log": db.execute(delete(AuditLog).where(AuditLog.ts < cutoff)).rowcount,
        "sessions": db.execute(delete(WebSession).where(WebSession.expires_at < now)).rowcount,
        "access_tokens": db.execute(delete(AccessToken).where(AccessToken.expires_at < now)).rowcount,
        "pairing_codes": db.execute(delete(PairingCode).where(
            PairingCode.expires_at < now - dt.timedelta(days=1))).rowcount,
        "child_login_codes": db.execute(delete(ChildLoginCode).where(ChildLoginCode.expires_at < now)).rowcount,
    }
    db.commit()
    return counts


async def retention_loop(retention_days: int, interval_sec: int = 6 * 3600) -> None:
    """Vòng lặp nền: chạy purge_expired định kỳ."""
    while True:
        try:
            with new_session() as db:
                counts = purge_expired(db, retention_days)
            log.info("Dọn dữ liệu quá hạn: %s", counts)
        except Exception:  # không để job nền làm sập server
            log.exception("Lỗi khi dọn dữ liệu quá hạn")
        await asyncio.sleep(interval_sec)
