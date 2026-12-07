"""Agent gateway domain: enrollment, rotating tokens, heartbeat, NT2 7-field event ingestion, uninstall & WebSocket."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import math
import re
import time

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth_guards import peer_ip, require_device_bearer, resolve_device_token
from ..catalog import is_safe_nt2_subject
from ..crypto_engine import random_token, safe_equals, sha256_hex, verify_secret
from ..database import db_dependency, get_database
from ..ledger import append_entry
from ..policy_store import DEFAULT_POLICY_CONFIG, latest_signed_policy, publish_signed_policy, signed_envelope
from ..reporting import local_date, serialize_request
from ..runtime_ctx import CoreRuntime, get_runtime
from ..schema_models import (
    ALLOWED_EVENT_TYPES,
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
    SignedPolicy,
    utc_now,
)

router = APIRouter(prefix="/agent", tags=["agent"])

WS_RECHECK_SEC = 30.0
_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_VALID_STATUSES = frozenset({"active", "grace", "locked", "paused", "unpaired"})
_INCIDENT_ALLOW = frozenset({"clock_tamper", "policy_rejected", "tray_missing", "agent_self_stop", "uninstall"})


class StrictDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EnrollDTO(StrictDTO):
    code: str = Field(min_length=8, max_length=16)
    fingerprint: str = Field(min_length=8, max_length=200)
    label: str = Field(default="Máy tính của con", max_length=80)
    agent_version: str = Field(default="3.0.0", max_length=24)

    @field_validator("code")
    @classmethod
    def _norm(cls, v: str) -> str:
        c = v.strip().upper().replace("-", "").replace(" ", "")
        if len(c) != 8:
            raise ValueError("Mã ghép đôi cần đúng 8 ký tự.")
        return c


class RefreshDTO(StrictDTO):
    device_id: str = Field(min_length=8, max_length=36)
    refresh_token: str = Field(min_length=16, max_length=200)


class HeartbeatDTO(StrictDTO):
    policy_version: int = Field(ge=0)
    status: str = Field(max_length=16)
    used_today_sec: int = Field(ge=0, le=86400)
    remaining_sec: int = Field(ge=-86400, le=172800)
    day: str = Field(max_length=10)
    agent_version: str = Field(default="3.0.0", max_length=24)
    acked_ids: list[int] = Field(default_factory=list, max_length=100)
    incidents: list[dict] = Field(default_factory=list, max_length=30)

    @field_validator("status")
    @classmethod
    def _st(cls, v: str) -> str:
        if v not in _VALID_STATUSES:
            raise ValueError("Trạng thái thiết bị không hợp lệ.")
        return v

    @field_validator("day")
    @classmethod
    def _day(cls, v: str) -> str:
        if not _DAY_RE.match(v):
            raise ValueError("Định dạng ngày phải là YYYY-MM-DD.")
        return v


class EventDTO(StrictDTO):
    idem_key: str = Field(min_length=8, max_length=64)
    ts: float
    type: str
    subject: str = Field(max_length=120)
    duration_sec: int = Field(default=0, ge=0, le=86400)
    policy_id: int | None = None

    @field_validator("ts")
    @classmethod
    def _ts(cls, v: float) -> float:
        if not math.isfinite(v) or v < 1577836800.0 or v > 4102444800.0:
            raise ValueError("Dấu thời gian không hợp lệ.")
        return v


class EventBatchDTO(StrictDTO):
    events: list[EventDTO] = Field(max_length=500)


class AgentKidRequestDTO(StrictDTO):
    kind: str  # more_time | wrong_block
    minutes: int = Field(default=0, ge=0, le=60)
    subject: str = Field(default="", max_length=120)
    reason: str = Field(default="", max_length=240)

    @model_validator(mode="after")
    def _validate(self) -> AgentKidRequestDTO:
        if self.kind not in ("more_time", "wrong_block"):
            raise ValueError("Loại yêu cầu không hợp lệ.")
        if self.kind == "more_time":
            self.minutes = self.minutes or 15
            self.subject = ""
        else:
            self.minutes = 0
            self.subject = self.subject.strip().lower()
            if not self.subject:
                raise ValueError("Cần nhập tên miền hoặc tên ứng dụng bị chặn nhầm.")
        return self


class UninstallDTO(StrictDTO):
    password: str = Field(max_length=256)


def _mint_device_tokens(db: Session, core: CoreRuntime, dev: PairedDevice) -> tuple[str, str, int]:
    # Revoke prior access tokens on rotation so stolen access token dies immediately
    db.execute(delete(DeviceAccessToken).where(DeviceAccessToken.device_id == dev.id))
    access = random_token(32)
    refresh = random_token(40)
    ttl_sec = core.settings.access_ttl_minutes * 60
    now = utc_now()
    db.add(DeviceAccessToken(token_digest=sha256_hex(access), device_id=dev.id, expires_at=now + dt.timedelta(seconds=ttl_sec)))
    dev.refresh_digest = sha256_hex(refresh)
    dev.refresh_expires = now + dt.timedelta(days=core.settings.refresh_ttl_days)
    db.commit()
    return access, refresh, ttl_sec


def _pending_directives(db: Session, device_id: str) -> list[dict]:
    rows = db.scalars(
        select(DeviceDirective)
        .where(DeviceDirective.device_id == device_id, DeviceDirective.status == "pending")
        .order_by(DeviceDirective.id.asc())
        .limit(50)
    )
    return [{"id": r.id, "kind": r.kind, "payload": json.loads(r.payload_json or "{}")} for r in rows]


def _ack_directives(db: Session, dev: PairedDevice, ids: list[int], commit: bool = True) -> list[int]:
    if not ids:
        return []
    now = utc_now()
    rows = list(
        db.scalars(
            select(DeviceDirective).where(
                DeviceDirective.device_id == dev.id,
                DeviceDirective.id.in_(ids),
                DeviceDirective.status == "pending",
            )
        )
    )
    acked: list[int] = []
    for r in rows:
        r.status = "acked"
        r.acked_at = now
        acked.append(r.id)
        if r.kind == "wipe":
            dev.pending_wipe = False
    if commit:
        db.commit()
    return acked


@router.post("/enroll")
def enroll_device(
    dto: EnrollDTO,
    request: Request,
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    ip = peer_ip(request)
    if not core.auth_limiter.check(f"enroll:{ip}"):
        raise HTTPException(429, "Thử quá nhiều lần, vui lòng đợi 1 phút.")
    digest = sha256_hex(dto.code)
    now = utc_now()
    # Atomic single-use redemption prevents concurrent double-enrollment
    res = db.execute(
        update(PairingTicket)
        .where(PairingTicket.code_digest == digest, PairingTicket.redeemed.is_(False), PairingTicket.expires_at >= now)
        .values(redeemed=True)
    )
    if (res.rowcount or 0) != 1:
        db.rollback()
        raise HTTPException(401, "Mã ghép đôi không đúng, đã hết hạn hoặc đã được sử dụng.")
    ticket = db.get(PairingTicket, digest)
    assert ticket is not None

    fp_hash = sha256_hex(dto.fingerprint)
    # Re-enrolling same physical device cleanly replaces prior active record
    old_devs = list(
        db.scalars(
            select(PairedDevice).where(
                PairedDevice.kid_id == ticket.kid_id,
                PairedDevice.hw_fingerprint == fp_hash,
                PairedDevice.revoked.is_(False),
            )
        )
    )
    for old in old_devs:
        old.revoked = True
        db.execute(delete(DeviceAccessToken).where(DeviceAccessToken.device_id == old.id))
        core.broker.kick_device(old.id, code=4401)

    dev = PairedDevice(
        account_id=ticket.account_id,
        kid_id=ticket.kid_id,
        label=dto.label.strip() or "Máy tính của con",
        hw_fingerprint=fp_hash,
        uninstall_verifier=ticket.uninstall_verifier,
        agent_version=dto.agent_version,
        status="active",
        last_seen=now,
    )
    db.add(dev)
    db.commit()

    access, refresh, ttl = _mint_device_tokens(db, core, dev)
    pol = latest_signed_policy(db, dev.kid_id)
    if pol is None:
        kid = db.get(KidProfile, dev.kid_id)
        acc = db.get(Account, dev.account_id)
        assert kid is not None and acc is not None
        pol = publish_signed_policy(
            db, signer=core.signer, broker=None, kid=kid, guardian=acc, config=DEFAULT_POLICY_CONFIG, actor_kind="system", tz_offset_min=core.settings.tz_offset_min
        )

    append_entry(
        db,
        actor_kind="device",
        actor_ref=dev.id,
        account_id=dev.account_id,
        kid_id=dev.kid_id,
        ip=ip,
        event_code="device.enrolled",
        subject_ref=f"device:{dev.id}",
        after={"label": dev.label},
    )
    core.broker.notify_parent(dev.account_id, "family_changed", {"kid_id": dev.kid_id, "device_id": dev.id})
    return {
        "device_id": dev.id,
        "kid_id": dev.kid_id,
        "access_token": access,
        "refresh_token": refresh,
        "expires_in": ttl,
        "policy_public_key": core.signer.public_key_b64(),
        "policy": signed_envelope(pol),
        "uninstall_verifier": ticket.uninstall_verifier,
        "server_time": time.time(),
        "heartbeat_sec": core.settings.heartbeat_interval_sec,
    }


@router.post("/token/refresh")
def refresh_tokens(
    dto: RefreshDTO,
    request: Request,
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    if not core.auth_limiter.check(f"ref:{peer_ip(request)}"):
        raise HTTPException(429, "Quá nhiều yêu cầu làm mới token.")
    dev = db.get(PairedDevice, dto.device_id)
    if (
        dev is None
        or dev.revoked
        or not dev.refresh_digest
        or not dev.refresh_expires
        or dev.refresh_expires < utc_now()
        or not safe_equals(sha256_hex(dto.refresh_token), dev.refresh_digest)
    ):
        raise HTTPException(401, "Refresh token không hợp lệ hoặc thiết bị đã bị thu hồi.")
    access, refresh, ttl = _mint_device_tokens(db, core, dev)
    return {"access_token": access, "refresh_token": refresh, "expires_in": ttl}


@router.get("/policy")
def fetch_policy(
    dev: PairedDevice = Depends(require_device_bearer),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    pol = latest_signed_policy(db, dev.kid_id)
    if pol is None:
        raise HTTPException(404, "Chưa có chính sách.")
    return {"policy": signed_envelope(pol), "public_key": core.signer.public_key_b64(), "server_time": time.time()}


@router.post("/heartbeat")
def heartbeat(
    dto: HeartbeatDTO,
    request: Request,
    dev: PairedDevice = Depends(require_device_bearer),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    now = utc_now()
    tz = core.settings.tz_offset_min
    dev.last_seen = now
    dev.status = dto.status
    dev.used_today_sec = dto.used_today_sec
    dev.remaining_sec = dto.remaining_sec
    dev.acked_policy_ver = dto.policy_version
    dev.agent_version = dto.agent_version

    try:
        parsed = dt.date.fromisoformat(dto.day)
        today = local_date(tz)
        if abs((parsed - today).days) <= 2:
            day_iso = parsed.isoformat()
            dev.usage_day = day_iso
            row = db.scalar(select(DailySummary).where(DailySummary.device_id == dev.id, DailySummary.day == day_iso))
            if row is None:
                db.add(DailySummary(kid_id=dev.kid_id, device_id=dev.id, day=day_iso, used_sec=dto.used_today_sec))
            else:
                row.used_sec = max(row.used_sec, dto.used_today_sec)
                row.updated_at = now
    except ValueError:
        pass

    _ack_directives(db, dev, dto.acked_ids, commit=False)
    ip = peer_ip(request)
    for inc in dto.incidents:
        kind = str(inc.get("type", ""))[:32]
        if kind in _INCIDENT_ALLOW:
            append_entry(
                db,
                actor_kind="device",
                actor_ref=dev.id,
                account_id=dev.account_id,
                kid_id=dev.kid_id,
                ip=ip,
                event_code=f"incident.{kind}",
                subject_ref=f"device:{dev.id}",
                after={k: v for k, v in inc.items() if k != "type" and isinstance(v, (int, float, bool, str))},
                commit=False,
            )
    db.commit()

    pol = latest_signed_policy(db, dev.kid_id)
    core.broker.notify_parent(dev.account_id, "heartbeat", {"kid_id": dev.kid_id, "device_id": dev.id})
    return {
        "server_time": time.time(),
        "policy_version": pol.version if pol else 0,
        "directives": _pending_directives(db, dev.id),
    }


@router.post("/events")
def ingest_events(
    dto: EventBatchDTO,
    dev: PairedDevice = Depends(require_device_bearer),
    db: Session = Depends(db_dependency),
):
    if not dto.events:
        return {"accepted": [], "duplicate": [], "rejected": []}
    keys = [e.idem_key for e in dto.events]
    existing = set(
        db.scalars(select(ActivityEvent.idem_key).where(ActivityEvent.device_id == dev.id, ActivityEvent.idem_key.in_(keys)))
    )
    valid_pids = set(db.scalars(select(SignedPolicy.id).where(SignedPolicy.kid_id == dev.kid_id)))

    accepted, duplicate, rejected = [], [], []
    seen: set[str] = set()
    for e in dto.events:
        if e.idem_key in existing or e.idem_key in seen:
            duplicate.append(e.idem_key)
            continue
        if e.type not in ALLOWED_EVENT_TYPES or not is_safe_nt2_subject(e.subject, e.type):
            rejected.append(e.idem_key)
            continue
        try:
            ts = dt.datetime.fromtimestamp(e.ts, dt.timezone.utc).replace(tzinfo=None)
        except (OSError, OverflowError, ValueError):
            rejected.append(e.idem_key)
            continue
        seen.add(e.idem_key)
        ev = ActivityEvent(
            idem_key=e.idem_key,
            ts=ts,
            device_id=dev.id,
            child_id=dev.kid_id,
            type=e.type,
            subject=e.subject.strip().lower()[:120],
            duration_sec=e.duration_sec if e.type in ("app_stop", "domain_query") else 0,
            policy_id=e.policy_id if e.policy_id in valid_pids else None,
        )
        try:
            with db.begin_nested():
                db.add(ev)
                db.flush()
            accepted.append(e.idem_key)
        except IntegrityError:
            duplicate.append(e.idem_key)
    db.commit()
    return {"accepted": accepted, "duplicate": duplicate, "rejected": rejected}


@router.post("/requests", status_code=201)
def submit_kid_request(
    dto: AgentKidRequestDTO,
    dev: PairedDevice = Depends(require_device_bearer),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    if dto.kind == "wrong_block" and not is_safe_nt2_subject(dto.subject):
        raise HTTPException(422, "Tên miền hoặc tên ứng dụng không hợp lệ.")
    req = KidRequest(
        kid_id=dev.kid_id,
        device_id=dev.id,
        kind=dto.kind,
        minutes=dto.minutes,
        subject=dto.subject,
        reason=dto.reason.strip()[:240],
    )
    db.add(req)
    db.commit()
    core.broker.notify_parent(dev.account_id, "dialogue_changed", {"kid_id": dev.kid_id})
    return serialize_request(req)


@router.post("/kid-ticket")
def mint_kid_portal_ticket(
    dev: PairedDevice = Depends(require_device_bearer),
    db: Session = Depends(db_dependency),
):
    code = random_token(24)
    db.add(KidViewTicket(code_digest=sha256_hex(code), kid_id=dev.kid_id, expires_at=utc_now() + dt.timedelta(minutes=2)))
    db.commit()
    return {"code": code, "expires_in": 120}


@router.post("/uninstall")
def verify_and_uninstall(
    dto: UninstallDTO,
    request: Request,
    dev: PairedDevice = Depends(require_device_bearer),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    ip = peer_ip(request)
    if not core.uninstall_limiter.check(f"uninst:{dev.id}:{ip}"):
        raise HTTPException(429, "Nhập sai quá nhiều lần. Vui lòng đợi 5 phút.")
    acc = db.get(Account, dev.account_id)
    if acc is None or not verify_secret(dto.password, acc.password_hash):
        raise HTTPException(403, "Mật khẩu phụ huynh không đúng.")

    dev.revoked = True
    dev.refresh_digest = None
    db.execute(delete(DeviceAccessToken).where(DeviceAccessToken.device_id == dev.id))
    db.commit()
    core.broker.kick_device(dev.id, code=4401)
    append_entry(
        db,
        actor_kind="device",
        actor_ref=dev.id,
        account_id=dev.account_id,
        kid_id=dev.kid_id,
        ip=ip,
        event_code="device.uninstalled",
        subject_ref=f"device:{dev.id}",
    )
    core.broker.notify_parent(dev.account_id, "family_changed", {"kid_id": dev.kid_id})
    return {"ok": True}


# ---------- WebSocket Urgent Channel (<5s, wall-clock 30s revocation recheck) ----------
def _ws_auth(token: str) -> tuple[str, int, int, list[dict]]:
    with get_database().session() as db:
        dev = resolve_device_token(db, token)
        return dev.id, dev.account_id, dev.kid_id, _pending_directives(db, dev.id)


def _ws_still_valid(token: str) -> bool:
    with get_database().session() as db:
        try:
            resolve_device_token(db, token)
            return True
        except HTTPException:
            return False


def _ws_ack(device_id: str, ids: list[int]) -> list[int]:
    with get_database().session() as db:
        dev = db.get(PairedDevice, device_id)
        if dev is None or dev.revoked:
            return []
        return _ack_directives(db, dev, ids)


@router.websocket("/ws")
async def agent_websocket(ws: WebSocket):
    core: CoreRuntime = ws.app.state.core
    ip = ws.client.host if ws.client else ""
    if not core.auth_limiter.check(f"ws:{ip}"):
        await ws.close(code=4429)
        return
    await ws.accept()
    try:
        hello = await asyncio.wait_for(ws.receive_json(), timeout=10.0)
    except Exception:
        await ws.close(code=4401)
        return
    if not isinstance(hello, dict) or hello.get("type") != "auth":
        await ws.close(code=4401)
        return
    token = str(hello.get("token", ""))
    try:
        dev_id, acc_id, kid_id, pending = await asyncio.to_thread(_ws_auth, token)
    except HTTPException:
        await ws.close(code=4401)
        return

    sock = core.broker.bind_device(dev_id, ws)
    core.broker.notify_parent(acc_id, "device_presence", {"kid_id": kid_id, "device_id": dev_id, "online": True})
    last_check = time.monotonic()

    try:
        await core.broker.send_socket(sock, {"type": "ready", "server_time": time.time()})
        for d in pending:
            await core.broker.send_socket(sock, {"type": "directive", "directive": d})

        while True:
            rem = max(1.0, WS_RECHECK_SEC - (time.monotonic() - last_check))
            try:
                msg = await asyncio.wait_for(ws.receive_json(), timeout=rem)
            except asyncio.TimeoutError:
                msg = None

            if time.monotonic() - last_check >= WS_RECHECK_SEC:
                ok = await asyncio.to_thread(_ws_still_valid, token)
                last_check = time.monotonic()
                if not ok:
                    await ws.close(code=4401)
                    return

            if not isinstance(msg, dict):
                continue
            mtype = msg.get("type")
            if mtype == "ping":
                await core.broker.send_socket(sock, {"type": "pong", "server_time": time.time()})
            elif mtype == "ack":
                raw_ids = msg.get("ids", [])
                if isinstance(raw_ids, list):
                    clean_ids = [int(x) for x in raw_ids[:50] if isinstance(x, int)]
                    acked = await asyncio.to_thread(_ws_ack, dev_id, clean_ids)
                    if acked:
                        core.broker.notify_parent(acc_id, "directive_acked", {"kid_id": kid_id, "ids": acked})
    except (WebSocketDisconnect, RuntimeError, ValueError):
        pass
    finally:
        core.broker.unbind_device(dev_id, sock)
        core.broker.notify_parent(acc_id, "device_presence", {"kid_id": kid_id, "device_id": dev_id, "online": False})
