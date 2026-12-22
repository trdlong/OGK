"""Nạp DỮ LIỆU MẪU cho demo (mục 9): 1 phụ huynh, 2 trẻ, 2 thiết bị mẫu, 14 ngày sự kiện giả lập.

Mọi dữ liệu ở đây là GIẢ LẬP và được gắn nhãn rõ "(dữ liệu mẫu)" trên tên trẻ và tên thiết bị.
Không có dữ liệu nào của trẻ em thật (ràng buộc C4). Chạy lại nhiều lần không nhân đôi dữ liệu.

Chạy: python -m server.seed
"""
from __future__ import annotations

import datetime as dt
import random
import uuid

from sqlalchemy import select

DEMO_EMAIL = "demo@ogk.lab"
DEMO_PASSWORD = "OgkDemo@2026"  # ≥ 10 ký tự, ghi trong README — chỉ dùng cho phòng lab
SAMPLE_TAG = "(dữ liệu mẫu)"

APPS = [("chrome.exe", 0.35), ("scratch.exe", 0.15), ("winword.exe", 0.12), ("minecraft.exe", 0.2),
        ("notepad.exe", 0.05), ("geogebra.exe", 0.13)]
DOMAINS = ["olm.vn", "khanacademy.org", "wikipedia.org", "hocmai.vn", "youtube.com", "scratch.mit.edu",
           "vnexpress.net", "duolingo.com", "violympic.vn", "code.org", "nhandan.vn", "google.com"]
BLOCKED = ["tiktok.com", "facebook.com", "roblox.com", "blocked-sample-01.example"]


def seed(db, signer) -> bool:
    """Tạo dữ liệu mẫu nếu chưa có. Trả True nếu vừa tạo mới."""
    from server.app.models import (AuditLog, Child, ChildRequest, DailyUsage, Device, Event, Parent, Task)
    from server.app.models.core import utcnow
    from server.app.security.passwords import hash_password
    from server.app.services import policy_service

    if db.scalar(select(Parent).where(Parent.email == DEMO_EMAIL)):
        return False
    rnd = random.Random(2026)
    parent = Parent(email=DEMO_EMAIL, display_name="Mẹ", password_hash=hash_password(DEMO_PASSWORD))
    db.add(parent)
    db.commit()
    now = utcnow()
    today_local = (now + dt.timedelta(hours=7)).date()
    kids = [("Na " + SAMPLE_TAG, 2017, "rabbit"), ("Bin " + SAMPLE_TAG, 2015, "lion")]
    for idx, (name, year, avatar) in enumerate(kids):
        child = Child(parent_id=parent.id, display_name=name, birth_year=year, avatar=avatar)
        db.add(child)
        db.commit()
        settings = policy_service.policy_settings(None)
        if idx == 1:
            settings["quota"] = {"weekday_min": 120, "weekend_min": 180}
        pol = policy_service.publish_policy(db, signer=signer, hub=None, child=child, parent=parent,
                                            settings=settings, actor="system")
        dev = Device(child_id=child.id, parent_id=parent.id, name=f"Máy mẫu {idx + 1} {SAMPLE_TAG}",
                     fingerprint=f"sample-fingerprint-{idx}", revoked=False,
                     last_seen=now - dt.timedelta(hours=3 + idx), state="active",
                     policy_version_ack=pol.version)
        db.add(dev)
        db.commit()
        for back in range(14):
            day = today_local - dt.timedelta(days=back)
            weekend = day.weekday() >= 5
            minutes = rnd.randint(70, 160) if weekend else rnd.randint(40, 110)
            if back == 0:
                minutes = rnd.randint(20, 45)
            db.add(DailyUsage(child_id=child.id, device_id=dev.id, day=day.isoformat(), used_sec=minutes * 60))
            if back == 0:
                dev.used_today_sec = minutes * 60
            base = dt.datetime.combine(day, dt.time(16, 0)) - dt.timedelta(hours=7)
            for app, share in APPS:
                dur = int(minutes * 60 * share * rnd.uniform(0.6, 1.2))
                if dur > 0:
                    db.add(Event(idem_key=str(uuid.uuid4()), ts=base + dt.timedelta(minutes=rnd.randint(0, 200)),
                                 device_id=dev.id, child_id=child.id, type="app_stop", subject=app,
                                 duration_sec=dur, policy_id=pol.id))
            for dom in rnd.sample(DOMAINS, 7):
                for _ in range(rnd.randint(1, 6)):
                    db.add(Event(idem_key=str(uuid.uuid4()), ts=base + dt.timedelta(minutes=rnd.randint(0, 200)),
                                 device_id=dev.id, child_id=child.id, type="domain_query", subject=dom,
                                 duration_sec=300, policy_id=pol.id))
            for dom in rnd.sample(BLOCKED, rnd.randint(0, 2)):
                db.add(Event(idem_key=str(uuid.uuid4()), ts=base + dt.timedelta(minutes=rnd.randint(0, 200)),
                             device_id=dev.id, child_id=child.id, type="blocked_domain", subject=dom,
                             duration_sec=0, policy_id=pol.id))
            if rnd.random() < 0.3:
                db.add(Event(idem_key=str(uuid.uuid4()), ts=base, device_id=dev.id, child_id=child.id,
                             type="blocked_app", subject="roblox.exe", duration_sec=0, policy_id=pol.id))
        db.add(ChildRequest(child_id=child.id, device_id=dev.id, kind="more_time", minutes=15,
                            reason="Em đang làm dở bài tập Toán", status="pending",
                            created_at=now - dt.timedelta(minutes=20 + idx * 5)))
        db.add(ChildRequest(child_id=child.id, device_id=dev.id, kind="wrong_block", subject="scratch.mit.edu",
                            reason="Cô giáo cho bài tập trên trang này", status="approved",
                            response_message="Mẹ mở rồi nhé, con làm bài chăm chỉ!",
                            created_at=now - dt.timedelta(days=2), responded_at=now - dt.timedelta(days=2, hours=-1)))
        db.add(Task(child_id=child.id, title="Dọn bàn học", reward_minutes=15, status="reported",
                    reported_at=now - dt.timedelta(hours=1)))
        db.add(Task(child_id=child.id, title="Đọc 10 trang sách", reward_minutes=20, status="assigned"))
        db.add(AuditLog(parent_id=parent.id, child_id=child.id, actor_type="parent", actor_id=str(parent.id),
                        ip="192.168.1.10", action="policy.quota", target="policy:quota",
                        old_value='{"weekday_min": 60, "weekend_min": 120}',
                        new_value='{"weekday_min": 90, "weekend_min": 150}', ts=now - dt.timedelta(days=3)))
        db.commit()
    db.add(AuditLog(parent_id=parent.id, actor_type="system", actor_id="seed", action="seed.sample_data",
                    target="demo", new_value="Dữ liệu mẫu cho demo — không phải dữ liệu thật"))
    db.commit()
    return True


def main() -> None:
    from server.app.config import get_settings
    from server.app.db import init_engine, new_session
    from server.app.security.crypto import set_data_key
    from server.app.security.signing import PolicySigner
    from server.migrate import upgrade

    s = get_settings()
    set_data_key(s.data_key)
    upgrade(s.db_path)
    init_engine(s.db_path)
    with new_session() as db:
        created = seed(db, PolicySigner(s.instance_dir / "policy_signing_key.pem"))
    print("Da nap du lieu mau." if created else "Du lieu mau da co, bo qua.")
    print(f"Tai khoan demo: {DEMO_EMAIL} / {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
