"""API cho trang web của trẻ — vai trò child-view (NT5, F3.3, mục 8.3).

- Đăng nhập bằng mã ngắn hạn do agent xin (trẻ không cần mật khẩu).
- CHỈ ĐỌC dữ liệu của chính mình (child_id lấy từ phiên, không lấy từ URL → không thể IDOR).
- Thao tác ghi duy nhất: báo đã làm xong nhiệm vụ (F1.7).
"""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..context import AppContext, get_ctx
from ..db import get_db
from ..models import AuditLog, Child, ChildLoginCode, Parent, Task
from ..models.core import utcnow
from ..schemas import ChildLoginIn
from ..security.crypto import sha256_hex
from ..security.deps import Principal, client_ip, current_principal, require_child_view
from ..security.sessions import create_session
from ..services import audit, avatar_service, device_service, policy_service, report_service

router = APIRouter(prefix="/child", tags=["child"])


@router.post("/login")
def child_login(body: ChildLoginIn, request: Request, response: Response, db: Session = Depends(get_db),
                ctx: AppContext = Depends(get_ctx)):
    if not ctx.auth_limiter.allow("child:" + client_ip(request)):
        raise HTTPException(429, "Em thử lại sau một phút nhé.")
    row = db.scalar(select(ChildLoginCode).where(ChildLoginCode.code_hash == sha256_hex(body.code.strip())))
    if row is None or row.used or row.expires_at < utcnow():
        raise HTTPException(401, "Mã đã hết hạn. Em bấm lại vào biểu tượng OGK để mở trang nhé.")
    row.used = True
    db.commit()
    ws = create_session(db, response, role="child-view", child_id=row.child_id, hours=2,
                        secure=ctx.settings.cookie_secure)
    return {"csrf_token": ws.csrf_token, "role": "child-view", "child_id": row.child_id}


def _rules_summary(settings: dict, labels: dict) -> dict:
    web = settings["web"]["categories"]
    return {
        "weekday_min": settings["quota"]["weekday_min"],
        "weekend_min": settings["quota"]["weekend_min"],
        "schedule": settings["schedule"],
        "categories": web,
        "games_budget_min": settings["app_groups"].get("games", {}).get("budget_min"),
        "eye_break": settings.get("eye_break", {}).get("enabled", True),
    }


def _time_today(db: Session, child_id: int, settings: dict, version: int, minutes_today: int) -> dict:
    """Hạn mức và thời gian còn lại hôm nay cho trang của trẻ.

    Ưu tiên số máy của trẻ vừa báo (đã tính giờ bố mẹ cho thêm, thưởng nhiệm vụ) — cùng con số trẻ thấy trên
    "Màn hình của em". Máy không báo trong 15 phút gần đây thì ước lượng = hạn mức − số phút đã ghi nhận.
    """
    devices = device_service.child_devices(db, child_id)
    quota, bonus = report_service.today_quota(settings, version, devices)
    limits = {"quota_min": quota, "bonus_min": bonus}
    fresh = [d for d in devices
             if d.last_seen and d.last_seen > utcnow() - dt.timedelta(minutes=15) and d.remaining_sec is not None
             and report_service.is_local_today(d.last_seen)]
    if fresh:
        dev = max(fresh, key=lambda d: d.last_seen)
        return limits | {"remaining_min": max(0, dev.remaining_sec // 60), "from_device": True}
    return limits | {"remaining_min": max(0, quota - minutes_today), "from_device": False}


@router.get("/session")
def child_session(p: Principal = Depends(current_principal), _child_id: int = Depends(require_child_view)):
    """Trang của trẻ tải lại: còn phiên không, và mã CSRF của PHIÊN TRẺ. Không dùng /auth/me vì đường dẫn đó ưu tiên
    phiên phụ huynh đang mở trong cùng trình duyệt (demo một máy)."""
    return {"csrf_token": p.session.csrf_token, "child_id": p.child_id}


@router.get("/me")
def me(child_id: int = Depends(require_child_view), db: Session = Depends(get_db)):
    child = db.get(Child, child_id)
    parent = db.get(Parent, child.parent_id)
    pol = policy_service.latest_policy(db, child_id)
    settings = policy_service.policy_settings(pol)
    today = report_service.today_report(db, child_id)
    return {"display_name": child.display_name, "avatar": child.avatar,
            "avatar_url": avatar_service.url(child, "/api/v1/child/avatar"), "rule_owner": parent.display_name,
            "today": today, "time": _time_today(db, child_id, settings, pol.version if pol else 0, today["minutes_today"]),
            "rules": _rules_summary(settings, {}),
            "pause_until": parent.pause_until.isoformat(timespec="seconds") + "Z"
            if parent.pause_until and parent.pause_until > utcnow() else None}


@router.get("/avatar")
def my_avatar(child_id: int = Depends(require_child_view), db: Session = Depends(get_db)):
    """Ảnh đại diện của chính trẻ đang đăng nhập (child_id lấy từ phiên, không lấy từ URL)."""
    raw, mime = avatar_service.content(db.get(Child, child_id))
    return Response(raw, media_type=mime)


@router.get("/report")
def report(child_id: int = Depends(require_child_view), db: Session = Depends(get_db)):
    """Cùng bộ báo cáo phụ huynh xem (NT5)."""
    return report_service.build_report(db, child_id, 7)


@router.get("/audit")
def child_audit(child_id: int = Depends(require_child_view), db: Session = Depends(get_db)):
    """Nhật ký thay đổi luật, diễn đạt lại dễ hiểu cho trẻ."""
    child = db.get(Child, child_id)
    parent = db.get(Parent, child.parent_id)
    rows = db.scalars(select(AuditLog).where(AuditLog.child_id == child_id,
                                             AuditLog.action.not_like("login.%"))
                      .order_by(AuditLog.id.desc()).limit(50))
    return {"items": [{"id": r.id, "ts": r.ts.isoformat(timespec="seconds") + "Z",
                       "text": audit.friendly_text(r, parent.display_name), "action": r.action} for r in rows]}


@router.get("/requests")
def child_requests(child_id: int = Depends(require_child_view), db: Session = Depends(get_db)):
    return {"items": report_service.request_list(db, child_id, 20)}


@router.get("/tasks")
def child_tasks(child_id: int = Depends(require_child_view), db: Session = Depends(get_db)):
    rows = db.scalars(select(Task).where(Task.child_id == child_id).order_by(Task.created_at.desc()).limit(50))
    return {"items": [{"id": t.id, "title": t.title, "reward_minutes": t.reward_minutes, "status": t.status}
                      for t in rows]}


@router.post("/tasks/{task_id}/report")
def report_task(task_id: int, request: Request, child_id: int = Depends(require_child_view),
                db: Session = Depends(get_db)):
    t = db.scalar(select(Task).where(Task.id == task_id, Task.child_id == child_id))
    if t is None:
        raise HTTPException(404, "Không tìm thấy nhiệm vụ.")
    if t.status not in ("assigned", "rejected"):  # bố mẹ chưa duyệt thì em làm lại rồi báo lại được
        raise HTTPException(409, "Nhiệm vụ này đã được báo rồi.")
    t.status = "reported"
    t.reported_at = utcnow()
    db.commit()
    child = db.get(Child, child_id)
    audit.record(db, actor_type="child", actor_id=child_id, parent_id=child.parent_id, child_id=child_id,
                 ip=client_ip(request), action="task.reported", target=f"task:{t.id}")
    return {"id": t.id, "status": t.status}
