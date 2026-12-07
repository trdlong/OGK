"""Dialogue domain: NT3 two-way child requests (smart app/domain unblock) + F1.7 reward quests."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..auth_guards import owned_kid, peer_ip, require_parent
from ..catalog import normalize_domain
from ..database import db_dependency
from ..ledger import append_entry
from ..policy_store import extract_config, latest_signed_policy, publish_signed_policy
from ..reporting import serialize_request
from ..runtime_ctx import CoreRuntime, get_runtime
from ..schema_models import Account, DeviceDirective, KidProfile, KidRequest, PairedDevice, RewardQuest, utc_now
from .policies import PolicyConfigDTO

router = APIRouter(tags=["dialogue"])


class StrictDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RequestReplyDTO(StrictDTO):
    approve: bool
    reply_text: str = Field(min_length=1, max_length=300)
    minutes: int | None = Field(default=None, ge=1, le=240)

    @field_validator("reply_text")
    @classmethod
    def _msg(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Bắt buộc ghi lời nhắn phản hồi gửi cho con (NT3).")
        return s


class QuestCreateDTO(StrictDTO):
    title: str = Field(min_length=1, max_length=120)
    bonus_minutes: int = Field(default=15, ge=5, le=120)

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Tên nhiệm vụ không được để trống.")
        return s


class QuestDecisionDTO(StrictDTO):
    approve: bool


def _serialize_quest(q: RewardQuest, kid_name: str = "") -> dict:
    return {
        "id": q.id,
        "kid_id": q.kid_id,
        "kid_name": kid_name,
        "title": q.title,
        "bonus_minutes": q.bonus_minutes,
        "status": q.status,
        "created_at": q.created_at.isoformat(timespec="seconds") + "Z",
        "claimed_at": q.claimed_at.isoformat(timespec="seconds") + "Z" if q.claimed_at else None,
        "decided_at": q.decided_at.isoformat(timespec="seconds") + "Z" if q.decided_at else None,
    }


def _push_directive_all(db: Session, core: CoreRuntime, kid_id: int, kind: str, payload: dict) -> None:
    devs = list(db.scalars(select(PairedDevice).where(PairedDevice.kid_id == kid_id, PairedDevice.revoked.is_(False))))
    for d in devs:
        cmd = DeviceDirective(device_id=d.id, kind=kind, payload_json=json.dumps(payload, ensure_ascii=False))
        db.add(cmd)
        db.flush()
        core.broker.push_to_device(d.id, {"type": "directive", "directive": {"id": cmd.id, "kind": kind, "payload": payload}})
    db.commit()


@router.get("/requests")
def list_requests(
    status: str | None = None,
    kid_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
):
    q = select(KidRequest).join(KidProfile, KidProfile.id == KidRequest.kid_id).where(KidProfile.account_id == guardian.id)
    if status:
        q = q.where(KidRequest.status == status)
    if kid_id:
        q = q.where(KidRequest.kid_id == kid_id)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(q.order_by(KidRequest.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    names = {k.id: k.nickname for k in db.scalars(select(KidProfile).where(KidProfile.account_id == guardian.id))}
    return {"items": [serialize_request(r, names.get(r.kid_id, "")) for r in rows], "total": total}


@router.post("/requests/{req_id}/reply")
def reply_request(
    req_id: int,
    dto: RequestReplyDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    req = db.scalar(
        select(KidRequest)
        .join(KidProfile, KidProfile.id == KidRequest.kid_id)
        .where(KidRequest.id == req_id, KidProfile.account_id == guardian.id)
    )
    if req is None:
        raise HTTPException(404, "Không tìm thấy yêu cầu.")

    target_status = "approved" if dto.approve else "rejected"
    res = db.execute(
        update(KidRequest)
        .where(KidRequest.id == req.id, KidRequest.status == "pending")
        .values(status=target_status, reply_text=dto.reply_text, decided_at=utc_now())
    )
    if (res.rowcount or 0) != 1:
        db.rollback()
        raise HTTPException(409, "Yêu cầu này đã được phản hồi trước đó.")
    db.commit()
    db.refresh(req)

    kid = db.get(KidProfile, req.kid_id)
    assert kid is not None

    if dto.approve and req.kind == "more_time":
        mins = dto.minutes or req.minutes or 15
        _push_directive_all(db, core, req.kid_id, "add_time", {"minutes": mins, "by": guardian.full_name, "req_id": req.id})
    elif dto.approve and req.kind == "wrong_block" and req.subject:
        cfg = extract_config(latest_signed_policy(db, req.kid_id))
        subj = req.subject.strip().lower()
        mutated = False
        if subj.endswith(".exe"):
            cfg["apps"]["block"] = [r for r in cfg["apps"]["block"] if r.get("name", "").lower() != subj]
            if not any(r.get("name", "").lower() == subj for r in cfg["apps"]["allow"]):
                cfg["apps"]["allow"].append({"name": subj, "sha256": None, "group": None, "reason": ""})
            mutated = True
        else:
            try:
                dom = normalize_domain(subj)
                if dom not in cfg["web"]["allow"]:
                    cfg["web"]["allow"].append(dom)
                cfg["web"]["block"] = [x for x in cfg["web"]["block"] if x != dom]
                mutated = True
            except ValueError:
                mutated = False
        if mutated:
            clean = PolicyConfigDTO.model_validate(cfg).model_dump()
            publish_signed_policy(
                db, signer=core.signer, broker=core.broker, kid=kid, guardian=guardian, config=clean, ip=peer_ip(request), tz_offset_min=core.settings.tz_offset_min
            )

    _push_directive_all(db, core, req.kid_id, "request_reply", serialize_request(req, kid.nickname))
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        kid_id=req.kid_id,
        ip=peer_ip(request),
        event_code=f"request.{req.status}",
        subject_ref=f"request:{req.id}",
        after={"kind": req.kind, "reply": req.reply_text},
    )
    core.broker.notify_parent(guardian.id, "dialogue_changed", {"kid_id": req.kid_id})
    return serialize_request(req, kid.nickname)


@router.get("/quests")
def list_quests(
    kid_id: int | None = None,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
):
    q = select(RewardQuest).join(KidProfile, KidProfile.id == RewardQuest.kid_id).where(KidProfile.account_id == guardian.id)
    if kid_id:
        q = q.where(RewardQuest.kid_id == kid_id)
    rows = db.scalars(q.order_by(RewardQuest.created_at.desc()).limit(100))
    names = {k.id: k.nickname for k in db.scalars(select(KidProfile).where(KidProfile.account_id == guardian.id))}
    return {"items": [_serialize_quest(r, names.get(r.kid_id, "")) for r in rows]}


@router.post("/quests/{kid_id}", status_code=201)
def create_quest(
    kid_id: int,
    dto: QuestCreateDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    kid = owned_kid(db, guardian, kid_id)
    q = RewardQuest(kid_id=kid.id, title=dto.title, bonus_minutes=dto.bonus_minutes)
    db.add(q)
    db.commit()
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        kid_id=kid.id,
        ip=peer_ip(request),
        event_code="quest.created",
        subject_ref=f"quest:{q.id}",
        after={"title": q.title, "bonus_minutes": q.bonus_minutes},
    )
    core.broker.notify_parent(guardian.id, "dialogue_changed", {"kid_id": kid.id})
    return _serialize_quest(q, kid.nickname)


@router.post("/quests/{quest_id}/decide")
def decide_quest(
    quest_id: int,
    dto: QuestDecisionDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    q = db.scalar(
        select(RewardQuest)
        .join(KidProfile, KidProfile.id == RewardQuest.kid_id)
        .where(RewardQuest.id == quest_id, KidProfile.account_id == guardian.id)
    )
    if q is None:
        raise HTTPException(404, "Không tìm thấy nhiệm vụ.")
    next_st = "rewarded" if dto.approve else "declined"
    res = db.execute(
        update(RewardQuest)
        .where(RewardQuest.id == q.id, RewardQuest.status == "claimed")
        .values(status=next_st, decided_at=utc_now())
    )
    if (res.rowcount or 0) != 1:
        db.rollback()
        raise HTTPException(409, "Nhiệm vụ chưa được con báo xong hoặc đã xử lý trước đó.")
    db.commit()
    db.refresh(q)

    if dto.approve:
        _push_directive_all(db, core, q.kid_id, "add_time", {"minutes": q.bonus_minutes, "by": guardian.full_name, "quest_id": q.id})

    append_entry(
        db,
        actor_kind="parent",
        actor_ref=guardian.id,
        account_id=guardian.id,
        kid_id=q.kid_id,
        ip=peer_ip(request),
        event_code=f"quest.{q.status}",
        subject_ref=f"quest:{q.id}",
        after={"bonus_minutes": q.bonus_minutes if dto.approve else 0},
    )
    core.broker.notify_parent(guardian.id, "dialogue_changed", {"kid_id": q.kid_id})
    return _serialize_quest(q)
