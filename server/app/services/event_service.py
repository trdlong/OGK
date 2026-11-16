"""Nhận sự kiện theo lô từ agent với idempotency key (P4, F3.1).

- Chỉ chấp nhận 9 loại sự kiện của F3.1.
- `subject` phải là tên ứng dụng hoặc tên miền cấp hai — từ chối nếu trông giống URL (có '/',
  '?', '://') để bảo đảm NT2 ngay cả khi agent có lỗi.
- Idempotency: mỗi sự kiện có idem_key duy nhất do agent sinh. Gửi lại cùng lô (do mất mạng
  giữa chừng) không tạo bản ghi trùng → không đếm trùng.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import EVENT_TYPES, Device, Event
from ..schemas import EventIn


def subject_is_safe(subject: str) -> bool:
    """True nếu subject không chứa dấu hiệu của URL/đường dẫn."""
    s = subject.strip()
    return bool(s) and not any(tok in s for tok in ("/", "\\", "?", "://", "#", "@"))


def ingest_events(db: Session, device: Device, events: list[EventIn]) -> dict:
    """Ghi lô sự kiện. Trả về {'accepted': [...], 'duplicate': [...], 'rejected': [...]}."""
    keys = [e.idem_key for e in events]
    existing = set(db.scalars(select(Event.idem_key).where(Event.idem_key.in_(keys)))) if keys else set()
    accepted, duplicate, rejected = [], [], []
    seen: set[str] = set()
    for e in events:
        if e.idem_key in existing or e.idem_key in seen:
            duplicate.append(e.idem_key)
            continue
        if e.type not in EVENT_TYPES or not subject_is_safe(e.subject):
            rejected.append(e.idem_key)
            continue
        seen.add(e.idem_key)
        ts = dt.datetime.fromtimestamp(e.ts, dt.timezone.utc).replace(tzinfo=None)
        db.add(Event(idem_key=e.idem_key, ts=ts, device_id=device.id, child_id=device.child_id,
                     type=e.type, subject=e.subject.strip().lower()[:120],
                     duration_sec=e.duration_sec, policy_id=e.policy_id))
        accepted.append(e.idem_key)
    db.commit()
    return {"accepted": accepted, "duplicate": duplicate, "rejected": rejected}
