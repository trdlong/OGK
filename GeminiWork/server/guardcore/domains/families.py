"""Families domain: kids CRUD, NT1 consent + 8-char pairing, urgent directives, pause, wipe & SSE stream."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..auth_guards import load_identity, owned_device, owned_kid, peer_ip, require_parent
from ..catalog import CATEGORY_META, NT6_EMERGENCY_HOTLINES, NT6_SAFE_DOMAINS
from ..crypto_engine import hash_secret, random_token, sha256_hex, verify_secret
from ..database import db_dependency, get_database
from ..ledger import append_entry
from ..policy_store import (
    DEFAULT_POLICY_CONFIG,
    SCHEDULE_PRESETS,
    extract_config,
    latest_signed_policy,
    publish_signed_policy,
)
from ..reporting import local_date, today_active_seconds
from ..runtime_ctx import CoreRuntime, get_runtime
from ..schema_models import (
    Account,
    ActivityEvent,
    DailySummary,
    DeviceAccessToken,
    DeviceDirective,
    KidProfile,
    KidRequest,
    KidViewTicket,
    PairedDevice,
    PairingTicket,
    ParentConsent,
    RewardQuest,
    utc_now,
)

router = APIRouter(prefix="/family", tags=["family"])

BADGES = frozenset({"owl", "fox", "rocket", "sprout", "comet", "panda"})
PAIR_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
WIPE_PHRASE = "XOA DU LIEU"
CONSENT_STATEMENT = (
    "Tôi là cha/mẹ hoặc người giám hộ hợp pháp của trẻ và đã trao đổi công khai với con trước khi cài đặt "
    "OpenGuard Kids. Tôi hiểu ứng dụng chỉ thu thập tên ứng dụng, tên miền cấp 2 và tổng thời lượng (NT2), "
    "luôn hiển thị công khai trên khay hệ thống (NT1) và cam kết không sử dụng để theo dõi người lớn (F5.9)."
)


class StrictDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")


class KidDTO(StrictDTO):
    nickname: str = Field(min_length=1, max_length=48)
    birth_year: int | None = Field(default=None, ge=2006, le=2030)
    badge: str = Field(default="owl", max_length=16)

    @field_validator("nickname")
    @classmethod
    def _nick(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Tên hồ sơ không được để trống.")
        return s

    @field_validator("badge")
    @classmethod
    def _badge(cls, v: str) -> str:
        return v if v in BADGES else "owl"


class PairRequestDTO(StrictDTO):
    password: str = Field(max_length=256)
    consent_accepted: bool
    consent_version: str = Field(max_length=24)


class DirectiveDTO(StrictDTO):
    kind: str  # lock | unlock | add_time
    minutes: int = Field(default=15, ge=1, le=240)
    device_id: str | None = Field(default=None, max_length=36)

    @field_validator("kind")
    @classmethod
    def _kind(cls, v: str) -> str:
        if v not in ("lock", "unlock", "add_time"):
            raise ValueError("Loại lệnh không hợp lệ.")
        return v


class PauseDTO(StrictDTO):
    password: str = Field(max_length=256)
    minutes: int = Field(default=60, ge=0, le=120)


class WipeDTO(StrictDTO):
    password: str = Field(max_length=256)
    confirm_phrase: str = Field(max_length=40)


class DeleteKidDTO(StrictDTO):
    password: str = Field(max_length=256)
    confirm_name: str = Field(max_length=48)


def _iso(t: dt.datetime | None) -> str | None:
    return t.isoformat(timespec="seconds") + "Z" if t else None


def _serialize_device(d: PairedDevice, core: CoreRuntime, today_iso: str) -> dict:
    ws_live = core.broker.device_online(d.id)
    online = ws_live or bool(d.last_seen and d.last_seen > utc_now() - dt.timedelta(seconds=150))
    fresh = d.usage_day == today_iso
    return {
        "id": d.id,
        "label": d.label,
        "online": online,
        "ws_live": ws_live,
        "status": d.status,
        "acked_policy_ver": d.acked_policy_ver,
        "used_today_sec": d.used_today_sec if fresh else 0,
        "remaining_sec": d.remaining_sec if fresh else 0,
        "pending_wipe": d.pending_wipe,
        "last_seen": _iso(d.last_seen),
    }


def serialize_kid(db: Session, kid: KidProfile, core: CoreRuntime) -> dict:
    tz = core.settings.tz_offset_min
    today = local_date(tz)
    today_iso = today.isoformat()
    pol = latest_signed_policy(db, kid.id)
    cfg = extract_config(pol)
    quota_today = cfg["quota"]["weekend_min"] if today.weekday() >= 5 else cfg["quota"]["weekday_min"]
    used_sec = today_active_seconds(db, kid.id, tz)
    devs = list(
        db.scalars(select(PairedDevice).where(PairedDevice.kid_id == kid.id, PairedDevice.revoked.is_(False)).order_by(PairedDevice.created_at))
    )
    open_reqs = db.scalar(select(func.count()).select_from(KidRequest).where(KidRequest.kid_id == kid.id, KidRequest.status == "pending")) or 0
    claimed_quests = db.scalar(select(func.count()).select_from(RewardQuest).where(RewardQuest.kid_id == kid.id, RewardQuest.status == "claimed")) or 0
    return {
        "id": kid.id,
        "nickname": kid.nickname,
        "birth_year": kid.birth_year,
        "badge": kid.badge,
        "policy_version": pol.version if pol else 0,
        "quota_today_min": quota_today,
        "used_today_min": round(used_sec / 60),
        "open_requests": open_reqs,
        "claimed_quests": claimed_quests,
        "devices": [_serialize_device(d, core, today_iso) for d in devs],
    }


@router.get("/meta")
def meta(core: CoreRuntime = Depends(get_runtime)):
    return {
        "consent_text": CONSENT_STATEMENT,
        "consent_version": core.settings.consent_version,
        "categories": CATEGORY_META,
        "schedule_presets": SCHEDULE_PRESETS,
        "nt6_safe_domains": list(NT6_SAFE_DOMAINS),
        "nt6_hotlines": [{"number": n, "label": l} for n, l in NT6_EMERGENCY_HOTLINES],
        "wipe_phrase": WIPE_PHRASE,
    }


@router.get("/stream")
async def parent_sse_stream(request: Request, core: CoreRuntime = Depends(get_runtime)):
    """Real-time Server-Sent Events stream (holds ZERO SQLAlchemy sessions while open!)."""
    with get_database().session() as db:
        ident = load_identity(request, db)
        if ident.role != "parent" or ident.account is None:
            raise HTTPException(403, "Chỉ phụ huynh mới đăng ký luồng sự kiện gia đình.")
        acc_id = ident.account.id

    q = core.broker.subscribe_parent(acc_id)

    async def _gen():
        try:
            yield "event: connected\ndata: {}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    yield await asyncio.wait_for(q.get(), timeout=15.0)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            core.broker.unsubscribe_parent(acc_id, q)

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )


@router.get("/kids")
def list_kids(
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    rows = db.scalars(select(KidProfile).where(KidProfile.account_id == guardian.id).order_by(KidProfile.id))
    return {"items": [serialize_kid(db, k, core) for k in rows]}


@router.post("/kids", status_code=201)
def create_kid(
    dto: KidDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    cnt = db.scalar(select(func.count()).select_from(KidProfile).where(KidProfile.account_id == guardian.id)) or 0
    if cnt >= 20:
        raise HTTPException(400, "Tối đa 20 hồ sơ trẻ trên một tài khoản.")
    kid = KidProfile(account_id=guardian.id, nickname=dto.nickname, birth_year=dto.birth_year, badge=dto.badge)
    db.add(kid)
    db.commit()
    append_entry(
        db, actor_kind="parent", actor_ref=guardian.id, account_id=guardian.id, kid_id=kid.id, ip=peer_ip(request), event_code="kid.created", subject_ref=f"kid:{kid.id}"
    )
    publish_signed_policy(
        db,
        signer=core.signer,
        broker=core.broker,
        kid=kid,
        guardian=guardian,
        config=DEFAULT_POLICY_CONFIG,
        ip=peer_ip(request),
        tz_offset_min=core.settings.tz_offset_min,
    )
    core.broker.notify_parent(guardian.id, "family_changed", {"kid_id": kid.id})
    return serialize_kid(db, kid, core)


@router.patch("/kids/{kid_id}")
def update_kid(
    kid_id: int,
    dto: KidDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    kid = owned_kid(db, guardian, kid_id)
    old = {"birth_year": kid.birth_year, "badge": kid.badge}
    kid.nickname = dto.nickname
    kid.birth_year = dto.birth_year
    kid.badge = dto.badge
    db.commit()
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        kid_id=kid.id,
        ip=peer_ip(request),
        event_code="kid.updated",
        subject_ref=f"kid:{kid.id}",
        before=old,
        after={"birth_year": kid.birth_year, "badge": kid.badge},
    )
    core.broker.notify_parent(guardian.id, "family_changed", {"kid_id": kid.id})
    return serialize_kid(db, kid, core)


@router.post("/kids/{kid_id}/kid-preview")
def issue_kid_preview_ticket(
    kid_id: int,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
):
    kid = owned_kid(db, guardian, kid_id)
    code = random_token(24)
    db.add(KidViewTicket(code_digest=sha256_hex(code), kid_id=kid.id, expires_at=utc_now() + dt.timedelta(minutes=2)))
    db.commit()
    return {"code": code, "expires_in": 120}


@router.post("/kids/{kid_id}/pairing", status_code=201)
def create_pairing_code(
    kid_id: int,
    dto: PairRequestDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    if not core.sensitive_limiter.check(f"pair:{guardian.id}:{peer_ip(request)}"):
        raise HTTPException(429, "Tạo mã quá nhanh. Vui lòng đợi 1 phút.")
    kid = owned_kid(db, guardian, kid_id)
    if not dto.consent_accepted:
        raise HTTPException(400, "Bắt buộc xác nhận đồng thuận minh bạch NT1 trước khi ghép đôi.")
    if dto.consent_version != core.settings.consent_version:
        raise HTTPException(400, "Phiên bản cam kết đã thay đổi, vui lòng tải lại trang.")
    if not verify_secret(dto.password, guardian.password_hash):
        raise HTTPException(403, "Mật khẩu phụ huynh không đúng.")

    raw_code = "".join(secrets.choice(PAIR_ALPHABET) for _ in range(8))
    exp = utc_now() + dt.timedelta(minutes=core.settings.pairing_ttl_minutes)
    ticket = PairingTicket(
        code_digest=sha256_hex(raw_code),
        account_id=guardian.id,
        kid_id=kid.id,
        consent_version=dto.consent_version,
        uninstall_verifier=hash_secret(dto.password),
        expires_at=exp,
    )
    db.add(ticket)
    db.add(ParentConsent(account_id=guardian.id, kid_id=kid.id, version=dto.consent_version, ip=peer_ip(request)))
    db.commit()
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        kid_id=kid.id,
        ip=peer_ip(request),
        event_code="consent.recorded",
        subject_ref=f"kid:{kid.id}",
        after={"version": dto.consent_version},
    )
    return {
        "code": raw_code,
        "formatted": f"{raw_code[:4]}-{raw_code[4:]}",
        "expires_at": _iso(exp),
        "ttl_sec": core.settings.pairing_ttl_minutes * 60,
    }


@router.delete("/devices/{device_id}")
def revoke_device(
    device_id: str,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    dev = owned_device(db, guardian, device_id)
    dev.revoked = True
    dev.refresh_digest = None
    db.execute(delete(DeviceAccessToken).where(DeviceAccessToken.device_id == dev.id))
    db.commit()
    core.broker.kick_device(dev.id, code=4401)
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        kid_id=dev.kid_id,
        ip=peer_ip(request),
        event_code="device.revoked",
        subject_ref=f"device:{dev.id}",
    )
    core.broker.notify_parent(guardian.id, "family_changed", {"kid_id": dev.kid_id})
    return {"ok": True}


@router.post("/kids/{kid_id}/directives")
def send_directive(
    kid_id: int,
    dto: DirectiveDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    kid = owned_kid(db, guardian, kid_id)
    if dto.device_id:
        dev = owned_device(db, guardian, dto.device_id)
        if dev.kid_id != kid.id or dev.revoked:
            raise HTTPException(404, "Thiết bị không thuộc hồ sơ này.")
        targets = [dev]
    else:
        targets = list(
            db.scalars(select(PairedDevice).where(PairedDevice.kid_id == kid.id, PairedDevice.revoked.is_(False)))
        )
    if not targets:
        raise HTTPException(409, "Hồ sơ này chưa có thiết bị ghép đôi.")

    payload = {"by": guardian.full_name}
    if dto.kind == "add_time":
        payload["minutes"] = dto.minutes
    ids: list[int] = []
    live: list[str] = []
    for d in targets:
        cmd = DeviceDirective(device_id=d.id, kind=dto.kind, payload_json=json.dumps(payload, ensure_ascii=False))
        db.add(cmd)
        db.flush()
        ids.append(cmd.id)
        if core.broker.push_to_device(d.id, {"type": "directive", "directive": {"id": cmd.id, "kind": cmd.kind, "payload": payload}}):
            live.append(d.id)
    db.commit()
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        kid_id=kid.id,
        ip=peer_ip(request),
        event_code=f"directive.{dto.kind}",
        subject_ref=f"kid:{kid.id}",
        after=payload,
    )
    return {"directive_ids": ids, "pushed_live": live}


@router.get("/directives/{directive_id}")
def directive_status(
    directive_id: int,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
):
    cmd = db.scalar(
        select(DeviceDirective)
        .join(PairedDevice, PairedDevice.id == DeviceDirective.device_id)
        .where(DeviceDirective.id == directive_id, PairedDevice.account_id == guardian.id)
    )
    if cmd is None:
        raise HTTPException(404, "Không tìm thấy lệnh.")
    latency_ms = None
    if cmd.acked_at and cmd.created_at:
        latency_ms = max(0, round((cmd.acked_at - cmd.created_at).total_seconds() * 1000))
    return {"id": cmd.id, "status": cmd.status, "acked_at": _iso(cmd.acked_at), "latency_ms": latency_ms}


@router.post("/pause")
def set_pause_mode(
    dto: PauseDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    if not core.sensitive_limiter.check(f"pause:{guardian.id}:{peer_ip(request)}"):
        raise HTTPException(429, "Thao tác quá nhanh.")
    if not verify_secret(dto.password, guardian.password_hash):
        raise HTTPException(403, "Mật khẩu phụ huynh không đúng.")
    now = utc_now()
    guardian.pause_until = now + dt.timedelta(minutes=dto.minutes) if dto.minutes > 0 else None
    db.commit()
    code = "pause.enabled" if dto.minutes > 0 else "pause.disabled"
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        ip=peer_ip(request),
        event_code=code,
        subject_ref=f"account:{guardian.id}",
        after={"pause_until": _iso(guardian.pause_until)},
    )
    for kid in db.scalars(select(KidProfile).where(KidProfile.account_id == guardian.id)):
        cur_cfg = extract_config(latest_signed_policy(db, kid.id))
        publish_signed_policy(
            db, signer=core.signer, broker=core.broker, kid=kid, guardian=guardian, config=cur_cfg, ip=peer_ip(request), tz_offset_min=core.settings.tz_offset_min
        )
    core.broker.notify_parent(guardian.id, "pause_changed", {"pause_until": _iso(guardian.pause_until)})
    return {"pause_until": _iso(guardian.pause_until)}


@router.post("/kids/{kid_id}/wipe")
def wipe_kid_history(
    kid_id: int,
    dto: WipeDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    if not core.sensitive_limiter.check(f"wipe:{guardian.id}:{peer_ip(request)}"):
        raise HTTPException(429, "Thao tác quá nhanh.")
    kid = owned_kid(db, guardian, kid_id)
    if dto.confirm_phrase.strip().upper() != WIPE_PHRASE:
        raise HTTPException(400, f"Hãy nhập chính xác cụm từ '{WIPE_PHRASE}'.")
    if not verify_secret(dto.password, guardian.password_hash):
        raise HTTPException(403, "Mật khẩu phụ huynh không đúng.")

    ev_del = db.execute(delete(ActivityEvent).where(ActivityEvent.child_id == kid.id)).rowcount or 0
    du_del = db.execute(delete(DailySummary).where(DailySummary.kid_id == kid.id)).rowcount or 0
    rq_del = db.execute(delete(KidRequest).where(KidRequest.kid_id == kid.id)).rowcount or 0

    devs = list(db.scalars(select(PairedDevice).where(PairedDevice.kid_id == kid.id)))
    pending_names: list[str] = []
    for d in devs:
        d.used_today_sec = 0
        d.remaining_sec = 0
        d.usage_day = ""
        db.execute(delete(DeviceDirective).where(DeviceDirective.device_id == d.id))
        if not d.revoked:
            d.pending_wipe = True
            pending_names.append(d.label)
            cmd = DeviceDirective(device_id=d.id, kind="wipe", payload_json="{}")
            db.add(cmd)
            db.flush()
            core.broker.push_to_device(d.id, {"type": "directive", "directive": {"id": cmd.id, "kind": "wipe", "payload": {}}})
    db.commit()
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        kid_id=kid.id,
        ip=peer_ip(request),
        event_code="data.wiped",
        subject_ref=f"kid:{kid.id}",
        after={"events": ev_del, "daily": du_del, "requests": rq_del},
    )
    core.broker.notify_parent(guardian.id, "family_changed", {"kid_id": kid.id})
    return {"ok": True, "deleted": {"events": ev_del, "daily": du_del, "requests": rq_del}, "pending_devices": pending_names}


@router.post("/kids/{kid_id}/delete")
def delete_kid_profile(
    kid_id: int,
    dto: DeleteKidDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    if not core.sensitive_limiter.check(f"delkid:{guardian.id}:{peer_ip(request)}"):
        raise HTTPException(429, "Thao tác quá nhanh.")
    kid = owned_kid(db, guardian, kid_id)
    if dto.confirm_name.strip() != kid.nickname.strip():
        raise HTTPException(400, "Tên xác nhận không khớp hồ sơ trẻ.")
    if not verify_secret(dto.password, guardian.password_hash):
        raise HTTPException(403, "Mật khẩu phụ huynh không đúng.")

    devs = list(db.scalars(select(PairedDevice).where(PairedDevice.kid_id == kid.id)))
    kick_ids = [d.id for d in devs]
    for d in devs:
        core.broker.push_to_device(d.id, {"type": "directive", "directive": {"id": -1, "kind": "wipe", "payload": {}}})
    db.delete(kid)
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        kid_id=None,
        ip=peer_ip(request),
        event_code="kid.deleted",
        subject_ref=f"kid:{kid_id}",
        commit=False,
    )
    db.commit()
    for did in kick_ids:
        core.broker.kick_device(did, code=4401)
    core.broker.notify_parent(guardian.id, "family_changed", {"kid_id": kid_id})
    return {"ok": True}
