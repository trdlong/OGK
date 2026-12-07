"""Idempotent Lab/Demo data seeder (Parent + Ops Admin + 2 clearly labeled demo children, 14-day safe data)."""
from __future__ import annotations

import datetime as dt
import random
import uuid

from sqlalchemy import select

from .crypto_engine import Ed25519Authority, configure_aes_key, hash_secret
from .database import bind_database
from .ledger import append_entry
from .policy_store import DEFAULT_POLICY_CONFIG, PRESET_PRIMARY_SCHOOL, publish_signed_policy
from .schema_models import (
    Account,
    ActivityEvent,
    DailySummary,
    KidProfile,
    KidRequest,
    PairedDevice,
    RewardQuest,
    utc_now,
)
from .settings import load_settings

PARENT_EMAIL = "parent@guard.lab"
PARENT_PASS = "GuardParent#2026"
ADMIN_EMAIL = "ops@guard.lab"
ADMIN_PASS = "GuardAdmin#2026"

DEMO_APPS = [
    ("chrome.exe", 0.36),
    ("scratch.exe", 0.22),
    ("geogebra.exe", 0.14),
    ("winword.exe", 0.13),
    ("minecraft.exe", 0.15),
]
DEMO_DOMAINS = [
    "olm.vn",
    "khanacademy.org",
    "wikipedia.org",
    "hocmai.vn",
    "duolingo.com",
    "code.org",
    "mit.edu",
    "vtv7.vn",
    "youtubekids.com",
    "geogebra.org",
]
DEMO_BLOCKED = ["tiktok.com", "facebook.com", "blocked-sim-01.example", "roblox.com"]


def seed_demo(db, signer: Ed25519Authority) -> bool:
    created = False
    if not db.scalar(select(Account).where(Account.email == ADMIN_EMAIL)):
        db.add(Account(email=ADMIN_EMAIL, full_name="Quản trị phòng Lab", password_hash=hash_secret(ADMIN_PASS), role="admin"))
        db.commit()
        created = True

    if db.scalar(select(Account).where(Account.email == PARENT_EMAIL)):
        return created

    rnd = random.Random(3003)
    parent = Account(email=PARENT_EMAIL, full_name="Mẹ Thảo", password_hash=hash_secret(PARENT_PASS), role="parent")
    db.add(parent)
    db.commit()

    now = utc_now()
    today_vn = (now + dt.timedelta(hours=7)).date()
    kids_spec = [
        ("Bé An (Demo)", 2016, "owl", 90, 150),
        ("Bé Minh (Demo)", 2014, "rocket", 120, 180),
    ]

    for idx, (nick, byear, badge, wd, we) in enumerate(kids_spec):
        kid = KidProfile(account_id=parent.id, nickname=nick, birth_year=byear, badge=badge)
        db.add(kid)
        db.commit()

        cfg = {
            **DEFAULT_POLICY_CONFIG,
            "quota": {"weekday_min": wd, "weekend_min": we},
            "schedule": PRESET_PRIMARY_SCHOOL if idx == 0 else DEFAULT_POLICY_CONFIG["schedule"],
        }
        pol = publish_signed_policy(db, signer=signer, broker=None, kid=kid, guardian=parent, config=cfg, actor_kind="system")

        quota_today = we if today_vn.weekday() >= 5 else wd
        used_today_m = rnd.randint(30, min(65, quota_today - 15))
        dev = PairedDevice(
            account_id=parent.id,
            kid_id=kid.id,
            label=f"PC Học tập {idx + 1} (Demo)",
            hw_fingerprint=f"demo-hw-fp-{idx}",
            revoked=False,
            last_seen=now - dt.timedelta(minutes=8 + idx * 12),
            status="active",
            acked_policy_ver=pol.version,
            used_today_sec=used_today_m * 60,
            remaining_sec=(quota_today - used_today_m) * 60,
            usage_day=today_vn.isoformat(),
        )
        db.add(dev)
        db.commit()

        for back in range(14):
            day = today_vn - dt.timedelta(days=back)
            is_we = day.weekday() >= 5
            mins = used_today_m if back == 0 else rnd.randint(45, we if is_we else wd)
            db.add(DailySummary(kid_id=kid.id, device_id=dev.id, day=day.isoformat(), used_sec=mins * 60))

            if back == 0:
                end_u = now - dt.timedelta(minutes=5)
                start_u = end_u - dt.timedelta(minutes=max(20, mins))
            else:
                start_u = dt.datetime.combine(day, dt.time(16, 30)) - dt.timedelta(hours=7)
                end_u = start_u + dt.timedelta(minutes=160)
            span = max(60, int((end_u - start_u).total_seconds()))

            for app_name, share in DEMO_APPS:
                dur = int(mins * 60 * share * rnd.uniform(0.75, 1.1))
                if dur > 0:
                    db.add(
                        ActivityEvent(
                            idem_key=str(uuid.uuid4()),
                            ts=start_u + dt.timedelta(seconds=rnd.randint(0, span)),
                            device_id=dev.id,
                            child_id=kid.id,
                            type="app_stop",
                            subject=app_name,
                            duration_sec=dur,
                            policy_id=pol.id,
                        )
                    )
            for dom in rnd.sample(DEMO_DOMAINS, min(6, max(2, mins // 15))):
                db.add(
                    ActivityEvent(
                        idem_key=str(uuid.uuid4()),
                        ts=start_u + dt.timedelta(seconds=rnd.randint(0, span)),
                        device_id=dev.id,
                        child_id=kid.id,
                        type="domain_query",
                        subject=dom,
                        duration_sec=300,
                        policy_id=pol.id,
                    )
                )
            for dom in rnd.sample(DEMO_BLOCKED, rnd.randint(0, 2)):
                db.add(
                    ActivityEvent(
                        idem_key=str(uuid.uuid4()),
                        ts=start_u + dt.timedelta(seconds=rnd.randint(0, span)),
                        device_id=dev.id,
                        child_id=kid.id,
                        type="blocked_domain",
                        subject=dom,
                        duration_sec=0,
                        policy_id=pol.id,
                    )
                )

        db.add(
            KidRequest(
                kid_id=kid.id,
                device_id=dev.id,
                kind="more_time",
                minutes=15,
                reason="Con còn 2 bài Toán trên OLM cần nộp cho cô giáo ạ",
                status="pending",
                created_at=now - dt.timedelta(minutes=12 + idx * 7),
            )
        )
        db.add(
            KidRequest(
                kid_id=kid.id,
                device_id=dev.id,
                kind="wrong_block",
                subject="mit.edu",
                reason="Trang lập trình Scratch của câu lạc bộ Tin học",
                status="approved",
                reply_text="Mẹ đã mở lại cho con rồi nhé, chúc con học vui!",
                created_at=now - dt.timedelta(days=1),
                decided_at=now - dt.timedelta(days=1) + dt.timedelta(minutes=18),
            )
        )
        db.add(
            RewardQuest(
                kid_id=kid.id,
                title="Hoàn thành phiếu bài tập Toán cuối tuần",
                bonus_minutes=20,
                status="claimed",
                claimed_at=now - dt.timedelta(minutes=30),
            )
        )
        db.add(RewardQuest(kid_id=kid.id, title="Đọc 15 trang sách truyện yêu thích", bonus_minutes=15, status="open"))
        db.commit()

    append_entry(
        db,
        actor_kind="system",
        actor_ref="seeder",
        account_id=parent.id,
        event_code="seed.initialized",
        subject_ref="lab-demo",
        after={"note": "Dữ liệu mô phỏng an toàn cho phòng thí nghiệm"},
    )
    return True


def main() -> None:
    cfg = load_settings()
    configure_aes_key(cfg.master_key)
    dbm = bind_database(cfg.db_file)
    signer = Ed25519Authority(cfg.storage_dir / "policy_ed25519.pem")
    with dbm.session() as db:
        fresh = seed_demo(db, signer)
    print("Seeded fresh demo data." if fresh else "Demo data already present.")
    print(f"Parent: {PARENT_EMAIL} / {PARENT_PASS}")
    print(f"Admin : {ADMIN_EMAIL} / {ADMIN_PASS}")


if __name__ == "__main__":
    main()
