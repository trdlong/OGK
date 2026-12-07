"""Kid Transparency Portal domain (NT1, NT3, NT5, NT6): strictly scoped to authenticated child-view kid_id."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..auth_guards import issue_web_session, peer_ip, require_kid_portal
from ..catalog import CATEGORY_META, NT6_EMERGENCY_HOTLINES, NT6_SAFE_DOMAINS
from ..crypto_engine import sha256_hex
from ..database import db_dependency
from ..ledger import append_entry, narrate_for_kid
from ..policy_store import extract_config, latest_signed_policy
from ..reporting import build_shared_analytics, local_date
from ..runtime_ctx import CoreRuntime, get_runtime
from ..schema_models import Account, KidProfile, KidViewTicket, LedgerEntry, PairedDevice, RewardQuest, utc_now

router = APIRouter(prefix="/kid", tags=["kid-portal"])


class KidTicketDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=6, max_length=80)


@router.post("/login")
def kid_ticket_login(
    dto: KidTicketDTO,
    request: Request,
    response: Response,
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    if not core.auth_limiter.check(f"kid:{peer_ip(request)}"):
        raise HTTPException(429, "Em chờ một phút rồi thử lại nhé!")
    digest = sha256_hex(dto.code.strip())
    now = utc_now()
    res = db.execute(
        update(KidViewTicket)
        .where(KidViewTicket.code_digest == digest, KidViewTicket.used.is_(False), KidViewTicket.expires_at >= now)
        .values(used=True)
    )
    if (res.rowcount or 0) != 1:
        db.rollback()
        raise HTTPException(401, "Liên kết đã hết hạn hoặc đã dùng. Em bấm lại vào biểu tượng OpenGuard Kids nhé!")
    row = db.get(KidViewTicket, digest)
    assert row is not None
    db.commit()
    tok = issue_web_session(
        db, response, role="child-view", kid_id=row.kid_id, hours=core.settings.kid_session_hours, secure=core.settings.cookie_secure
    )
    return {"csrf_token": tok.csrf_secret, "role": "child-view", "kid_id": row.kid_id}


@router.get("/overview")
def kid_overview(
    days: int = Query(7, ge=1, le=90),
    kid_id: int = Depends(require_kid_portal),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    kid = db.get(KidProfile, kid_id)
    if kid is None:
        raise HTTPException(404, "Hồ sơ không còn tồn tại.")
    acc = db.get(Account, kid.account_id)
    owner = acc.full_name if acc else "Bố mẹ"
    tz = core.settings.tz_offset_min
    cfg = extract_config(latest_signed_policy(db, kid_id))
    analytics = build_shared_analytics(db, kid_id, days, tz)

    today = local_date(tz)
    quota_today = cfg["quota"]["weekend_min"] if today.weekday() >= 5 else cfg["quota"]["weekday_min"]
    fresh_devs = [
        d
        for d in db.scalars(select(PairedDevice).where(PairedDevice.kid_id == kid_id, PairedDevice.revoked.is_(False)))
        if d.usage_day == today.isoformat() and d.last_seen and d.last_seen > utc_now() - dt.timedelta(minutes=15)
    ]
    if fresh_devs:
        latest_dev = max(fresh_devs, key=lambda d: d.last_seen)
        remaining_min = max(0, (latest_dev.remaining_sec + 59) // 60)
    else:
        remaining_min = max(0, quota_today - analytics["today_minutes"])

    ledger_rows = db.scalars(
        select(LedgerEntry)
        .where(LedgerEntry.kid_id == kid_id, LedgerEntry.event_code.not_like("account.%"))
        .order_by(LedgerEntry.id.desc())
        .limit(40)
    )
    quests = db.scalars(select(RewardQuest).where(RewardQuest.kid_id == kid_id).order_by(RewardQuest.created_at.desc()).limit(30))

    return {
        "kid": {"id": kid.id, "nickname": kid.nickname, "badge": kid.badge, "guardian_name": owner},
        "pause_until": acc.pause_until.isoformat(timespec="seconds") + "Z"
        if acc and acc.pause_until and acc.pause_until > utc_now()
        else None,
        "today_quota_min": quota_today,
        "today_used_min": analytics["today_minutes"],
        "today_remaining_min": remaining_min,
        "analytics": analytics,
        "rules": {
            "weekday_min": cfg["quota"]["weekday_min"],
            "weekend_min": cfg["quota"]["weekend_min"],
            "schedule": cfg["schedule"],
            "categories": cfg["web"]["categories"],
            "category_labels": CATEGORY_META,
            "safesearch": cfg["web"]["safesearch"],
            "school_portals": cfg["web"]["school_portals"],
            "web_allow": cfg["web"]["allow"],
            "web_block": cfg["web"]["block"],
            "apps_block": [r.get("name", "") for r in cfg["apps"]["block"]],
            "games_budget_min": cfg["app_groups"].get("games", {}).get("budget_min"),
            "eye_break": cfg["eye_break"],
            "nt6_safe_domains": list(NT6_SAFE_DOMAINS),
            "nt6_hotlines": [{"number": n, "label": l} for n, l in NT6_EMERGENCY_HOTLINES],
        },
        "history": [
            {"id": r.id, "ts": r.ts.isoformat(timespec="seconds") + "Z", "story": narrate_for_kid(r, owner, tz)}
            for r in ledger_rows
        ],
        "quests": [
            {"id": q.id, "title": q.title, "bonus_minutes": q.bonus_minutes, "status": q.status} for q in quests
        ],
    }


@router.post("/quests/{quest_id}/claim")
def claim_quest(
    quest_id: int,
    request: Request,
    kid_id: int = Depends(require_kid_portal),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    res = db.execute(
        update(RewardQuest)
        .where(RewardQuest.id == quest_id, RewardQuest.kid_id == kid_id, RewardQuest.status == "open")
        .values(status="claimed", claimed_at=utc_now())
    )
    if (res.rowcount or 0) != 1:
        db.rollback()
        existing = db.scalar(select(RewardQuest).where(RewardQuest.id == quest_id, RewardQuest.kid_id == kid_id))
        if existing is None:
            raise HTTPException(404, "Không tìm thấy nhiệm vụ.")
        raise HTTPException(409, "Em đã báo hoàn thành nhiệm vụ này rồi!")
    db.commit()
    kid = db.get(KidProfile, kid_id)
    if kid:
        append_entry(
            db,
            actor_kind="kid",
            actor_ref=kid.id,
            account_id=kid.account_id,
            kid_id=kid.id,
            ip=peer_ip(request),
            event_code="quest.claimed",
            subject_ref=f"quest:{quest_id}",
        )
        core.broker.notify_parent(kid.account_id, "dialogue_changed", {"kid_id": kid.id})
    return {"id": quest_id, "status": "claimed"}
