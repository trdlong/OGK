"""API cho phụ huynh: trẻ, thiết bị, ghép đôi, chính sách, lệnh khẩn, yêu cầu, nhiệm vụ, báo cáo,
nhật ký kiểm toán, tạm nghỉ, xóa dữ liệu.

Chống IDOR (F5.6): mọi endpoint có {child_id}/{device_id}/{request_id} đều lấy bản ghi qua hàm
lọc theo parent_id của phiên (owned_child, owned_device, hoặc join với Child.parent_id).
"""
from __future__ import annotations

import datetime as dt
import time

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..context import AppContext, get_ctx
from ..db import get_db
from ..models import AuditLog, Child, ChildRequest, Command, Device, Parent, Task
from ..models.core import utcnow
from ..schemas import (
    ChildIn,
    CommandIn,
    DeleteChildIn,
    PairingIn,
    PauseIn,
    PolicySettingsIn,
    RequestDecisionIn,
    TaskDecisionIn,
    TaskIn,
    WipeIn,
)
from ..security.deps import client_ip, owned_child, owned_device, require_admin, require_parent
from ..security.passwords import verify_password
from ..services import audit, avatar_service, device_service, policy_service, report_service, wipe_service
from ..services.categories import CATEGORY_LABELS_VI
from ..services.device_service import CONSENT_TEXT
from ..services.report_export import report_csv, report_pdf
from ..services.safelist import EMERGENCY_NUMBERS, SAFE_DOMAINS

router = APIRouter(tags=["parent"])

WIPE_CONFIRM_TEXT = "XOA DU LIEU"


def _iso(t: dt.datetime | None) -> str | None:
    return t.isoformat(timespec="seconds") + "Z" if t else None


def _device_dict(dev: Device, ctx: AppContext) -> dict:
    online = ctx.hub.is_online(dev.id) or bool(dev.last_seen and dev.last_seen > utcnow() - dt.timedelta(seconds=150))
    today = report_service.is_local_today(dev.last_seen)
    return {"id": dev.id, "name": dev.name, "online": online, "last_seen": _iso(dev.last_seen),
            "state": dev.state, "policy_version_ack": dev.policy_version_ack,
            # Máy chưa báo gì trong hôm nay thì hai số này là của hôm trước, không được coi là "hôm nay"
            "used_today_sec": dev.used_today_sec if today else 0, "remaining_sec": dev.remaining_sec if today else None,
            "pending_wipe": dev.pending_wipe, "created_at": _iso(dev.created_at)}


def _child_dict(db: Session, child: Child, ctx: AppContext) -> dict:
    pol = policy_service.latest_policy(db, child.id)
    settings = policy_service.policy_settings(pol)
    devices = device_service.child_devices(db, child.id)
    pending = db.scalar(select(func.count()).select_from(ChildRequest)
                        .where(ChildRequest.child_id == child.id, ChildRequest.status == "pending")) or 0
    tasks_pending = db.scalar(select(func.count()).select_from(Task)
                              .where(Task.child_id == child.id, Task.status == "reported")) or 0
    used_sec = max((d.used_today_sec for d in devices if report_service.is_local_today(d.last_seen)), default=0)
    quota_min, bonus_min = report_service.today_quota(db, child.id, settings, devices)
    return {"id": child.id, "display_name": child.display_name, "birth_year": child.birth_year,
            "avatar": child.avatar, "avatar_url": avatar_service.url(child, f"/api/v1/children/{child.id}/avatar"),
            "policy_version": pol.version if pol else 0,
            "quota_today_min": quota_min, "bonus_today_min": bonus_min, "used_today_min": used_sec // 60,
            "devices": [_device_dict(d, ctx) for d in devices],
            "pending_requests": pending, "tasks_to_review": tasks_pending}


# ---------------- Thông tin chung ----------------
@router.get("/meta")
def meta(ctx: AppContext = Depends(get_ctx)):
    """Dữ liệu tĩnh cho giao diện: nội dung đồng ý, nhãn nhóm, mẫu lịch, danh sách NT6."""
    return {"consent_text": CONSENT_TEXT, "consent_version": ctx.settings.consent_version,
            "category_labels": CATEGORY_LABELS_VI,
            "schedule_templates": policy_service.SCHEDULE_TEMPLATES,
            "safe_domains": list(SAFE_DOMAINS),
            "emergency_numbers": [{"number": n, "label": l} for n, l in EMERGENCY_NUMBERS],
            "wipe_confirm_text": WIPE_CONFIRM_TEXT}


# ---------------- Trẻ ----------------
@router.get("/children")
def list_children(parent: Parent = Depends(require_parent), db: Session = Depends(get_db),
                  ctx: AppContext = Depends(get_ctx)):
    children = db.scalars(select(Child).where(Child.parent_id == parent.id).order_by(Child.id))
    return {"items": [_child_dict(db, c, ctx) for c in children]}


@router.post("/children", status_code=201)
def create_child(body: ChildIn, request: Request, parent: Parent = Depends(require_parent),
                 db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    count = db.scalar(select(func.count()).select_from(Child).where(Child.parent_id == parent.id)) or 0
    if count >= 20:
        raise HTTPException(400, "Tối đa 20 hồ sơ trẻ cho mỗi tài khoản.")
    child = Child(parent_id=parent.id, display_name=body.display_name.strip(), birth_year=body.birth_year)
    avatar_service.apply(child, body.avatar, body.avatar_image)
    db.add(child)
    db.commit()
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=child.id,
                 ip=client_ip(request), action="child.created", target=f"child:{child.id}")
    policy_service.publish_policy(db, signer=ctx.signer, hub=ctx.hub, child=child, parent=parent,
                                  settings=policy_service.policy_settings(None), ip=client_ip(request))
    return _child_dict(db, child, ctx)


@router.get("/children/{child_id}")
def get_child(child_id: int, parent: Parent = Depends(require_parent), db: Session = Depends(get_db),
              ctx: AppContext = Depends(get_ctx)):
    return _child_dict(db, owned_child(db, parent, child_id), ctx)


@router.patch("/children/{child_id}")
def update_child(child_id: int, body: ChildIn, request: Request, parent: Parent = Depends(require_parent),
                 db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    child = owned_child(db, parent, child_id)
    old = {"birth_year": child.birth_year, "avatar": child.avatar}
    child.display_name, child.birth_year = body.display_name.strip(), body.birth_year
    avatar_service.apply(child, body.avatar, body.avatar_image)
    db.commit()
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=child.id,
                 ip=client_ip(request), action="child.updated", target=f"child:{child.id}",
                 old=old, new={"birth_year": child.birth_year, "avatar": child.avatar})
    return _child_dict(db, child, ctx)


@router.get("/children/{child_id}/avatar")
def child_avatar(child_id: int, parent: Parent = Depends(require_parent), db: Session = Depends(get_db)):
    """Ảnh đại diện đã tải lên; chỉ phụ huynh của trẻ này xem được (F5.6)."""
    raw, mime = avatar_service.content(owned_child(db, parent, child_id))
    return Response(raw, media_type=mime)


# ---------------- Ghép đôi, thiết bị ----------------
@router.post("/children/{child_id}/pairing", status_code=201)
def create_pairing(child_id: int, body: PairingIn, request: Request, parent: Parent = Depends(require_parent),
                   db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    """P1: phụ huynh đọc nội dung đồng ý, tick đồng ý, nhập lại mật khẩu → nhận mã 8 ký tự."""
    child = owned_child(db, parent, child_id)
    if not body.consent_accepted:
        raise HTTPException(400, "Cần đồng ý với nội dung trước khi tạo mã ghép đôi.")
    if body.consent_version != ctx.settings.consent_version:
        raise HTTPException(400, "Nội dung đồng ý đã thay đổi, vui lòng tải lại trang.")
    if not verify_password(body.password, parent.password_hash):
        raise HTTPException(403, "Mật khẩu không đúng.")
    code, pc = device_service.create_pairing(db, ctx.settings, parent, child, body.password,
                                             body.consent_version, client_ip(request))
    return {"code": code, "expires_at": _iso(pc.expires_at), "ttl_seconds": ctx.settings.pairing_minutes * 60}


@router.delete("/devices/{device_id}")
def remove_device(device_id: str, request: Request, parent: Parent = Depends(require_parent),
                  db: Session = Depends(get_db)):
    dev = owned_device(db, parent, device_id)
    device_service.revoke_device(db, dev)
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=dev.child_id,
                 ip=client_ip(request), action="device.removed", target=f"device:{dev.id}")
    return {"ok": True}


# ---------------- Chính sách ----------------
@router.get("/children/{child_id}/policy")
def get_policy(child_id: int, parent: Parent = Depends(require_parent), db: Session = Depends(get_db),
               ctx: AppContext = Depends(get_ctx)):
    child = owned_child(db, parent, child_id)
    pol = policy_service.latest_policy(db, child.id)
    devices = device_service.child_devices(db, child.id)
    return {"version": pol.version if pol else 0, "settings": policy_service.policy_settings(pol),
            "devices": [{"id": d.id, "name": d.name, "policy_version_ack": d.policy_version_ack} for d in devices],
            "safe_domains": list(SAFE_DOMAINS)}


@router.put("/children/{child_id}/policy")
def put_policy(child_id: int, body: PolicySettingsIn, request: Request, parent: Parent = Depends(require_parent),
               db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    child = owned_child(db, parent, child_id)
    settings = body.model_dump()
    pol = policy_service.publish_policy(db, signer=ctx.signer, hub=ctx.hub, child=child, parent=parent,
                                        settings=settings, ip=client_ip(request))
    return {"version": pol.version, "message": "Đã lưu — sẽ áp dụng trên máy của con trong vòng 1 phút."}


# ---------------- Lệnh khẩn ----------------
@router.post("/children/{child_id}/commands")
def send_command(child_id: int, body: CommandIn, request: Request, parent: Parent = Depends(require_parent),
                 db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    """P3/F4.2: khóa (ngay hoặc sau 60 giây), mở khóa (giữ giới hạn hoặc đến hết hôm nay), cộng phút — đẩy qua WebSocket < 5 giây."""
    child = owned_child(db, parent, child_id)
    devices = device_service.child_devices(db, child.id)
    if not devices:
        raise HTTPException(409, "Trẻ này chưa có thiết bị nào được ghép đôi.")
    payload = {"minutes": body.minutes} if body.type == "add_time" else {}
    if body.type == "unlock":
        payload["scope"] = body.scope
    if body.type == "lock" and body.delay_sec:
        payload["delay_sec"] = body.delay_sec
    payload["by"] = parent.display_name
    ids = [device_service.send_command(db, ctx.hub, d, body.type, payload).id for d in devices]
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=child.id,
                 ip=client_ip(request), action=f"command.{body.type}", target=f"child:{child.id}",
                 new=payload)
    return {"command_ids": ids, "delivered_live": [d.id for d in devices if ctx.hub.is_online(d.id)]}


@router.get("/commands/{command_id}")
def command_status(command_id: int, parent: Parent = Depends(require_parent), db: Session = Depends(get_db)):
    cmd = db.scalar(select(Command).join(Device, Device.id == Command.device_id)
                    .where(Command.id == command_id, Device.parent_id == parent.id))
    if cmd is None:
        raise HTTPException(404, "Không tìm thấy.")
    return {"id": cmd.id, "status": cmd.status, "acked_at": _iso(cmd.acked_at)}


# ---------------- Yêu cầu của trẻ (NT3) ----------------
@router.get("/requests")
def list_requests(status: str | None = None, child_id: int | None = None, page: int = Query(1, ge=1),
                  page_size: int = Query(20, ge=1, le=100), parent: Parent = Depends(require_parent),
                  db: Session = Depends(get_db)):
    q = select(ChildRequest).join(Child, Child.id == ChildRequest.child_id).where(Child.parent_id == parent.id)
    if status:
        q = q.where(ChildRequest.status == status)
    if child_id:
        q = q.where(ChildRequest.child_id == child_id)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(q.order_by(ChildRequest.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    names = {c.id: c.display_name for c in db.scalars(select(Child).where(Child.parent_id == parent.id))}
    items = []
    for r in rows:
        d = report_service.request_dict(r)
        d["child_name"] = names.get(r.child_id, "")
        items.append(d)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/requests/{request_id}/decision")
def decide_request(request_id: int, body: RequestDecisionIn, request: Request,
                   parent: Parent = Depends(require_parent), db: Session = Depends(get_db),
                   ctx: AppContext = Depends(get_ctx)):
    req = db.scalar(select(ChildRequest).join(Child, Child.id == ChildRequest.child_id)
                    .where(ChildRequest.id == request_id, Child.parent_id == parent.id))
    if req is None:
        raise HTTPException(404, "Không tìm thấy.")
    if req.status != "pending":
        raise HTTPException(409, "Yêu cầu này đã được trả lời.")
    req.status = "approved" if body.approve else "rejected"
    req.response_message = body.message.strip()
    req.responded_at = utcnow()
    db.commit()
    child = db.get(Child, req.child_id)
    devices = device_service.child_devices(db, req.child_id)
    if body.approve and req.kind == "more_time":
        minutes = body.minutes or req.minutes or 15
        for d in devices:
            device_service.send_command(db, ctx.hub, d, "add_time", {"minutes": minutes, "by": parent.display_name,
                                                                     "request_id": req.id})
    elif body.approve and req.kind == "wrong_block" and req.subject:
        settings = policy_service.policy_settings(policy_service.latest_policy(db, req.child_id))
        if policy_service.allow_subject(settings, req.subject):
            policy_service.publish_policy(db, signer=ctx.signer, hub=ctx.hub, child=child, parent=parent,
                                          settings=settings, ip=client_ip(request))
    # Luôn gửi phản hồi về máy trẻ để Tray UI hiện lời nhắn (NT3)
    for d in devices:
        device_service.send_command(db, ctx.hub, d, "request_update", report_service.request_dict(req))
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=req.child_id,
                 ip=client_ip(request), action=f"request.{req.status}", target=f"request:{req.id}",
                 new={"kind": req.kind, "message": req.response_message})
    return report_service.request_dict(req)


# ---------------- Báo cáo (F3.2, F3.6) ----------------
@router.get("/children/{child_id}/report")
def get_report(child_id: int, days: int = Query(7, ge=1, le=90), parent: Parent = Depends(require_parent),
               db: Session = Depends(get_db)):
    child = owned_child(db, parent, child_id)
    return report_service.build_report(db, child.id, days)


@router.get("/children/{child_id}/report.csv")
def get_report_csv(child_id: int, parent: Parent = Depends(require_parent), db: Session = Depends(get_db)):
    child = owned_child(db, parent, child_id)
    data = report_csv(db, child)
    return Response(data, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="ogk-bao-cao-tuan-{child.id}.csv"'})


@router.get("/children/{child_id}/report.pdf")
def get_report_pdf(child_id: int, parent: Parent = Depends(require_parent), db: Session = Depends(get_db)):
    child = owned_child(db, parent, child_id)
    data = report_pdf(db, child)
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="ogk-bao-cao-tuan-{child.id}.pdf"'})


# ---------------- Nhiệm vụ thưởng giờ (F1.7) ----------------
def _task_dict(t: Task) -> dict:
    return {"id": t.id, "child_id": t.child_id, "title": t.title, "reward_minutes": t.reward_minutes,
            "status": t.status, "created_at": _iso(t.created_at), "reported_at": _iso(t.reported_at),
            "decided_at": _iso(t.decided_at)}


@router.get("/children/{child_id}/tasks")
def list_tasks(child_id: int, parent: Parent = Depends(require_parent), db: Session = Depends(get_db)):
    child = owned_child(db, parent, child_id)
    rows = db.scalars(select(Task).where(Task.child_id == child.id).order_by(Task.created_at.desc()).limit(100))
    return {"items": [_task_dict(t) for t in rows]}


@router.post("/children/{child_id}/tasks", status_code=201)
def create_task(child_id: int, body: TaskIn, request: Request, parent: Parent = Depends(require_parent),
                db: Session = Depends(get_db)):
    child = owned_child(db, parent, child_id)
    t = Task(child_id=child.id, title=body.title.strip(), reward_minutes=body.reward_minutes)
    db.add(t)
    db.commit()
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=child.id,
                 ip=client_ip(request), action="task.created", target=f"task:{t.id}",
                 new={"title": t.title, "reward_minutes": t.reward_minutes})
    return _task_dict(t)


@router.post("/tasks/{task_id}/decision")
def decide_task(task_id: int, body: TaskDecisionIn, request: Request, parent: Parent = Depends(require_parent),
                db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    t = db.scalar(select(Task).join(Child, Child.id == Task.child_id)
                  .where(Task.id == task_id, Child.parent_id == parent.id))
    if t is None:
        raise HTTPException(404, "Không tìm thấy.")
    if t.status != "reported":
        raise HTTPException(409, "Nhiệm vụ chưa được báo hoàn thành hoặc đã duyệt.")
    t.status = "approved" if body.approve else "rejected"
    t.decided_at = utcnow()
    db.commit()
    if body.approve:
        for d in device_service.child_devices(db, t.child_id):
            device_service.send_command(db, ctx.hub, d, "add_time",
                                        {"minutes": t.reward_minutes, "by": parent.display_name, "task_id": t.id})
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=t.child_id,
                 ip=client_ip(request), action=f"task.{t.status}", target=f"task:{t.id}",
                 new={"reward_minutes": t.reward_minutes if body.approve else 0})
    return _task_dict(t)


# ---------------- Nhật ký kiểm toán (F4.4) ----------------
def audit_dict(row: AuditLog, names: dict[int, str]) -> dict:
    return {"id": row.id, "ts": _iso(row.ts), "actor_type": row.actor_type, "actor_id": row.actor_id,
            "ip": row.ip, "action": row.action, "target": row.target, "child_id": row.child_id,
            "child_name": names.get(row.child_id or -1, ""), "old_value": row.old_value, "new_value": row.new_value}


@router.get("/audit")
def list_audit(child_id: int | None = None, action: str | None = None, page: int = Query(1, ge=1),
               page_size: int = Query(20, ge=1, le=100), parent: Parent = Depends(require_parent),
               db: Session = Depends(get_db)):
    """Chỉ đọc. Không có endpoint sửa/xóa nhật ký."""
    q = select(AuditLog).where(AuditLog.parent_id == parent.id)
    if child_id:
        q = q.where(AuditLog.child_id == child_id)
    if action:
        q = q.where(AuditLog.action.startswith(action))
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(q.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size))
    names = {c.id: c.display_name for c in db.scalars(select(Child).where(Child.parent_id == parent.id))}
    return {"items": [audit_dict(r, names) for r in rows], "total": total, "page": page, "page_size": page_size}


# ---------------- Tạm nghỉ của phụ huynh (F4.6) ----------------
@router.post("/settings/pause")
def set_pause(body: PauseIn, request: Request, parent: Parent = Depends(require_parent),
              db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    if not verify_password(body.password, parent.password_hash):
        raise HTTPException(403, "Mật khẩu không đúng.")
    old = _iso(parent.pause_until)
    parent.pause_until = utcnow() + dt.timedelta(minutes=body.minutes) if body.minutes > 0 else None
    db.commit()
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, ip=client_ip(request),
                 action="pause.start" if body.minutes > 0 else "pause.stop", target=f"parent:{parent.id}",
                 old=old, new=_iso(parent.pause_until))
    for child in parent.children:  # nhật ký riêng cho từng trẻ để trẻ cũng xem được (NT5)
        audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=child.id,
                     ip=client_ip(request), action="pause.start" if body.minutes > 0 else "pause.stop",
                     target=f"child:{child.id}", new=_iso(parent.pause_until), commit=False)
    db.commit()
    policy_service.republish_all(db, ctx.signer, ctx.hub, parent, ip=client_ip(request))
    return {"pause_until": _iso(parent.pause_until)}


# ---------------- Xóa toàn bộ dữ liệu (F3.4) ----------------
@router.post("/children/{child_id}/wipe")
def wipe(child_id: int, body: WipeIn, request: Request, parent: Parent = Depends(require_parent),
         db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    child = owned_child(db, parent, child_id)
    if body.confirm_text.strip().upper() != WIPE_CONFIRM_TEXT:
        raise HTTPException(400, f"Hãy gõ đúng '{WIPE_CONFIRM_TEXT}' để xác nhận.")
    if not verify_password(body.password, parent.password_hash):
        raise HTTPException(403, "Mật khẩu không đúng.")
    return wipe_service.wipe_child_data(db, ctx.hub, parent, child, client_ip(request))


@router.post("/children/{child_id}/delete")
def delete_child(child_id: int, body: DeleteChildIn, request: Request, parent: Parent = Depends(require_parent),
                 db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    """Xóa HẲN hồ sơ trẻ: thu hồi mọi thiết bị (gửi lệnh xóa cache trước), rồi xóa hồ sơ cùng mọi dữ liệu liên quan
    (sự kiện, chính sách, bản ghi đồng ý, nhiệm vụ, yêu cầu — khóa ngoại ON DELETE CASCADE). Chỉ giữ một dòng
    kiểm toán "child.deleted" ở mức phụ huynh (không có tên trẻ)."""
    child = owned_child(db, parent, child_id)
    if body.confirm_name.strip() != child.display_name.strip():
        raise HTTPException(400, "Hãy gõ đúng tên hồ sơ để xác nhận.")
    if not verify_password(body.password, parent.password_hash):
        raise HTTPException(403, "Mật khẩu không đúng.")
    for dev in device_service.child_devices(db, child.id):
        # Lệnh xóa cache gửi trực tiếp qua WebSocket (máy đang tắt sẽ không nhận được — hạn chế đã ghi trong
        # PRIVACY.md mục 5). id âm, duy nhất, để agent không bỏ qua do trùng id.
        ctx.hub.notify(dev.id, {"type": "command", "command": {"id": -int(time.time() * 1000), "type": "wipe",
                                                               "payload": {}}})
        device_service.revoke_device(db, dev)
    db.delete(child)
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=None,
                 ip=client_ip(request), action="child.deleted", target=f"child:{child_id}", commit=False)
    db.commit()
    return {"ok": True}


@router.get("/children/{child_id}/wipe-status")
def wipe_status(child_id: int, parent: Parent = Depends(require_parent), db: Session = Depends(get_db)):
    child = owned_child(db, parent, child_id)
    devs = device_service.child_devices(db, child.id)
    return {"pending_devices": [{"id": d.id, "name": d.name} for d in devs if d.pending_wipe]}


# ---------------- Quản trị (vai trò admin, F5.6) ----------------
@router.get("/admin/overview")
def admin_overview(admin: Parent = Depends(require_admin), db: Session = Depends(get_db)):
    """Chỉ số vận hành tổng quát — KHÔNG trả dữ liệu cá nhân của trẻ hay sự kiện sử dụng."""
    return {"parents": db.scalar(select(func.count()).select_from(Parent)) or 0,
            "children": db.scalar(select(func.count()).select_from(Child)) or 0,
            "devices_active": db.scalar(select(func.count()).select_from(Device).where(Device.revoked.is_(False))) or 0}
