"""API cho OGK-Agent (P1–P5): ghép đôi, làm mới token, heartbeat, chính sách, sự kiện, lệnh,
yêu cầu của trẻ, mã đăng nhập cho trang web của trẻ, gỡ cài đặt hợp pháp, WebSocket lệnh khẩn.

Xác thực bằng Bearer token (không dùng cookie) nên không cần CSRF.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import time

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..context import AppContext, get_ctx
from ..db import get_db, new_session
from ..models import ChildLoginCode, ChildRequest, DailyUsage, Device, Parent
from ..models.core import utcnow
from ..schemas import DeviceRequestIn, EnrollIn, EventBatchIn, HeartbeatIn, RefreshIn, UninstallIn
from ..security.crypto import new_token, sha256_hex
from ..security.deps import client_ip, current_device, device_from_token
from ..security.passwords import verify_password
from ..services import audit, device_service, event_service, policy_service, report_service

router = APIRouter(tags=["device"])

# Sự cố hệ thống agent được phép báo (ghi vào nhật ký kiểm toán, không vào bảng events)
# Sau bao nhiêu giây không có tin từ agent thì kiểm lại token/thiết bị trên WebSocket (đóng 4401 nếu bị gỡ).
WS_RECHECK_SECONDS = 30.0

INCIDENT_TYPES = {"clock_tamper", "agent_self_stop", "policy_rejected", "policy_expired",
                  "tray_missing", "admin_user_warning", "uninstall"}


@router.post("/enroll")
def enroll(body: EnrollIn, request: Request, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    """P1: đổi mã ghép đôi lấy device_id + token + khóa công khai ký chính sách + chính sách."""
    if not ctx.auth_limiter.allow("enroll:" + client_ip(request)):
        raise HTTPException(429, "Thử quá nhiều lần, vui lòng đợi một phút.")
    dev, pc = device_service.enroll(db, ctx.settings, body.code, body.fingerprint, body.device_name,
                                    body.agent_version, client_ip(request))
    access, refresh, ttl = device_service.issue_tokens(db, ctx.settings, dev)
    pol = policy_service.latest_policy(db, dev.child_id)
    if pol is None:
        parent = db.get(Parent, dev.parent_id)
        pol = policy_service.publish_policy(db, signer=ctx.signer, hub=None, child=dev.child, parent=parent,
                                            settings=policy_service.policy_settings(None), actor="system")
    return {"device_id": dev.id, "child_id": dev.child_id, "access_token": access, "refresh_token": refresh,
            "expires_in": ttl, "policy_public_key": ctx.signer.public_key_b64(),
            "policy": policy_service.envelope(pol), "uninstall_verifier": pc.uninstall_verifier,
            "server_time": time.time(), "heartbeat_seconds": ctx.settings.heartbeat_seconds}


@router.post("/device/token/refresh")
def refresh_token(body: RefreshIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    _dev, access, refresh, ttl = device_service.refresh(db, ctx.settings, body.device_id, body.refresh_token)
    return {"access_token": access, "refresh_token": refresh, "expires_in": ttl}


@router.post("/device/heartbeat")
def heartbeat(body: HeartbeatIn, request: Request, dev: Device = Depends(current_device),
              db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    """P2: nhận trạng thái; trả phiên bản chính sách mới nhất, giờ máy chủ và lệnh đang chờ."""
    dev.last_seen = utcnow()
    dev.state = body.state[:16]
    dev.used_today_sec = body.used_today_sec
    dev.remaining_sec = body.remaining_sec
    dev.policy_version_ack = body.policy_version
    if body.agent_version:
        dev.agent_version = body.agent_version
    # Lưu tổng thời lượng theo ngày (giờ tin cậy phía agent) cho biểu đồ
    try:
        dt.date.fromisoformat(body.day)
        row = db.scalar(select(DailyUsage).where(DailyUsage.device_id == dev.id, DailyUsage.day == body.day))
        if row is None:
            db.add(DailyUsage(child_id=dev.child_id, device_id=dev.id, day=body.day, used_sec=body.used_today_sec))
        else:
            row.used_sec = max(row.used_sec, body.used_today_sec)
            row.updated_at = utcnow()
    except ValueError:
        pass
    db.commit()
    device_service.ack_commands(db, dev, body.acked_commands)
    for inc in body.incidents:
        _record_incident(db, dev, inc, client_ip(request))
    pol = policy_service.latest_policy(db, dev.child_id)
    return {"policy_version": pol.version if pol else 0, "server_time": time.time(),
            "commands": device_service.pending_commands(db, dev),
            "heartbeat_seconds": ctx.settings.heartbeat_seconds}


def _record_incident(db: Session, dev: Device, inc: dict, ip: str) -> None:
    kind = str(inc.get("type", ""))[:40]
    if kind not in INCIDENT_TYPES:
        return
    detail = {k: v for k, v in inc.items() if k != "type" and isinstance(v, (str, int, float, bool))}
    audit.record(db, actor_type="device", actor_id=dev.id, parent_id=dev.parent_id, child_id=dev.child_id,
                 ip=ip, action=f"incident.{kind}", target=f"device:{dev.id}",
                 new=json.dumps(detail, ensure_ascii=False)[:500])


@router.post("/device/incidents")
def incidents(body: dict, request: Request, dev: Device = Depends(current_device), db: Session = Depends(get_db)):
    """Báo sự cố ngay (ví dụ agent sắp tự dừng vì không hiển thị được biểu tượng — F5.9)."""
    items = body.get("incidents", [])
    if not isinstance(items, list) or len(items) > 50:
        raise HTTPException(422, "Dữ liệu sự cố không hợp lệ.")
    for inc in items:
        if isinstance(inc, dict):
            _record_incident(db, dev, inc, client_ip(request))
    return {"ok": True}


@router.get("/device/policy")
def get_policy(dev: Device = Depends(current_device), db: Session = Depends(get_db)):
    pol = policy_service.latest_policy(db, dev.child_id)
    if pol is None:
        raise HTTPException(404, "Chưa có chính sách.")
    return policy_service.envelope(pol)


@router.post("/device/events")
def post_events(body: EventBatchIn, dev: Device = Depends(current_device), db: Session = Depends(get_db)):
    """P4: nhận lô sự kiện; trùng idem_key thì bỏ qua (không đếm trùng)."""
    return event_service.ingest_events(db, dev, body.events)


def _parse_ids(raw) -> list[int]:
    """Danh sách id lệnh từ agent; dữ liệu sai kiểu → 422 thay vì lỗi 500."""
    if not isinstance(raw, list) or len(raw) > 100 or not all(isinstance(x, int) and not isinstance(x, bool) for x in raw):
        raise HTTPException(422, "Danh sách id lệnh không hợp lệ.")
    return raw


@router.post("/device/commands/ack")
def ack(body: dict, dev: Device = Depends(current_device), db: Session = Depends(get_db)):
    ids = _parse_ids(body.get("ids", []))
    device_service.ack_commands(db, dev, ids)
    return {"ok": True}


@router.post("/device/requests", status_code=201)
def create_request(body: DeviceRequestIn, request: Request, dev: Device = Depends(current_device),
                   db: Session = Depends(get_db)):
    """NT3: trẻ xin thêm giờ hoặc báo chặn nhầm từ Tray UI."""
    if body.kind == "wrong_block" and body.subject and not event_service.subject_is_safe(body.subject):
        raise HTTPException(422, "Chỉ gửi tên miền hoặc tên ứng dụng, không gửi địa chỉ trang.")
    req = ChildRequest(child_id=dev.child_id, device_id=dev.id, kind=body.kind,
                       minutes=body.minutes if body.kind == "more_time" else 0,
                       subject=body.subject.strip().lower(), reason=body.reason.strip())
    db.add(req)
    db.commit()
    return report_service.request_dict(req)


@router.get("/device/requests")
def list_requests(dev: Device = Depends(current_device), db: Session = Depends(get_db)):
    return {"items": report_service.request_list(db, dev.child_id, 20)}


@router.post("/device/child-login-code")
def child_login_code(dev: Device = Depends(current_device), db: Session = Depends(get_db)):
    """Cấp mã ngắn hạn (2 phút, dùng 1 lần) để Tray mở trang web của trẻ không cần mật khẩu."""
    code = new_token(24)
    db.add(ChildLoginCode(code_hash=sha256_hex(code), child_id=dev.child_id,
                          expires_at=utcnow() + dt.timedelta(minutes=2)))
    db.commit()
    return {"code": code, "expires_in": 120}


@router.post("/device/uninstall")
def uninstall(body: UninstallIn, request: Request, dev: Device = Depends(current_device),
              db: Session = Depends(get_db)):
    """F4.5: gỡ hợp pháp — mật khẩu phụ huynh đúng thì ghi kiểm toán và thu hồi thiết bị."""
    parent = db.get(Parent, dev.parent_id)
    if not ctxless_limiter_allow(request) or parent is None or not verify_password(body.password, parent.password_hash):
        audit.record(db, actor_type="device", actor_id=dev.id, parent_id=dev.parent_id, child_id=dev.child_id,
                     ip=client_ip(request), action="incident.uninstall_denied", target=f"device:{dev.id}")
        raise HTTPException(403, "Mật khẩu phụ huynh không đúng.")
    audit.record(db, actor_type="device", actor_id=dev.id, parent_id=dev.parent_id, child_id=dev.child_id,
                 ip=client_ip(request), action="device.uninstalled", target=f"device:{dev.id}")
    device_service.revoke_device(db, dev)
    return {"ok": True}


_uninstall_attempts: dict[str, list[float]] = {}


def ctxless_limiter_allow(request: Request, limit: int = 5, window: float = 300.0) -> bool:
    """Giới hạn 5 lần thử mật khẩu gỡ cài đặt / 5 phút / IP (chống dò mật khẩu từ máy trẻ)."""
    ip = client_ip(request)
    now = time.monotonic()
    hits = [t for t in _uninstall_attempts.get(ip, []) if t > now - window]
    if len(hits) >= limit:
        _uninstall_attempts[ip] = hits
        return False
    hits.append(now)
    _uninstall_attempts[ip] = hits
    return True


@router.websocket("/device/ws")
async def device_ws(websocket: WebSocket):
    """P3: kênh lệnh khẩn. Agent kiểm tra ghim chứng chỉ TRƯỚC, rồi mới gửi token ở thông điệp đầu."""
    ctx: AppContext = websocket.app.state.ctx
    await websocket.accept()
    try:
        first = await asyncio.wait_for(websocket.receive_json(), timeout=10)
    except Exception:
        await websocket.close(code=4401)
        return
    device_id = None
    if not isinstance(first, dict) or first.get("type") != "auth":
        await websocket.close(code=4401)
        return
    token = str(first.get("token", ""))
    try:
        with new_session() as db:
            dev = device_from_token(db, token)
            device_id, child_id = dev.id, dev.child_id
            pending = device_service.pending_commands(db, dev)
    except HTTPException:
        await websocket.close(code=4401)
        return
    ctx.hub.register(device_id, websocket)
    try:
        # Đọc phiên bản luật SAU khi đã đăng ký vào hub: luật đổi đúng lúc máy con đang nối lại cũng không bị sót.
        with new_session() as db:
            pol = policy_service.latest_policy(db, child_id)
            version = pol.version if pol else 0
        await websocket.send_json({"type": "hello", "server_time": time.time(), "policy_version": version})
        for cmd in pending:  # giao ngay các lệnh còn chờ
            await websocket.send_json({"type": "command", "command": cmd})
        while True:
            try:
                msg = await asyncio.wait_for(websocket.receive_json(), timeout=WS_RECHECK_SECONDS)
            except asyncio.TimeoutError:
                # Mỗi 30 giây không có tin: kiểm lại token/thiết bị — thiết bị bị gỡ hoặc token hết hạn thì đóng.
                with new_session() as db:
                    try:
                        device_from_token(db, token)
                    except HTTPException:
                        await websocket.close(code=4401)
                        return
                continue
            if not isinstance(msg, dict):
                continue
            if msg.get("type") == "ack":
                try:
                    ids = _parse_ids(msg.get("ids", []))
                except HTTPException:
                    continue
                with new_session() as db:
                    dev = db.get(Device, device_id)
                    if dev is not None:
                        device_service.ack_commands(db, dev, ids)
            elif msg.get("type") == "ping":
                await websocket.send_json({"type": "pong", "server_time": time.time()})
    except (WebSocketDisconnect, RuntimeError, ValueError):
        pass
    finally:
        ctx.hub.unregister(device_id, websocket)
