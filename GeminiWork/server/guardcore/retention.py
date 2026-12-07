"""Automated 90-day retention & expired-token cleanup (F3.4)."""
from __future__ import annotations

import asyncio
import datetime as dt

from sqlalchemy import delete
from sqlalchemy.orm import Session

from .database import get_database
from .schema_models import (
    ActivityEvent,
    DailySummary,
    DeviceAccessToken,
    KidViewTicket,
    PairingTicket,
    WebToken,
    utc_now,
)


def purge_old_records(db: Session, retention_days: int = 90, tz_offset_min: int = 420) -> dict[str, int]:
    now = utc_now()
    cutoff_utc = now - dt.timedelta(days=retention_days)
    cutoff_day = (now + dt.timedelta(minutes=tz_offset_min) - dt.timedelta(days=retention_days)).date().isoformat()
    ev_n = db.execute(delete(ActivityEvent).where(ActivityEvent.ts < cutoff_utc)).rowcount or 0
    du_n = db.execute(delete(DailySummary).where(DailySummary.day < cutoff_day)).rowcount or 0
    db.execute(delete(DeviceAccessToken).where(DeviceAccessToken.expires_at < now))
    db.execute(delete(WebToken).where(WebToken.expires_at < now))
    db.execute(delete(PairingTicket).where(PairingTicket.expires_at < now - dt.timedelta(hours=1)))
    db.execute(delete(KidViewTicket).where(KidViewTicket.expires_at < now - dt.timedelta(hours=1)))
    db.commit()
    return {"events_purged": ev_n, "daily_purged": du_n}


async def retention_worker(retention_days: int, tz_offset_min: int) -> None:
    while True:
        await asyncio.sleep(6 * 3600)
        await asyncio.to_thread(_run_once, retention_days, tz_offset_min)


def _run_once(retention_days: int, tz_offset_min: int) -> None:
    with get_database().session() as db:
        purge_old_records(db, retention_days, tz_offset_min)
