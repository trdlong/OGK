"""API xác thực phụ huynh (F5.1, F5.2): đăng ký, đăng nhập, TOTP, đăng xuất, đổi mật khẩu.

Khóa tạm: 5 lần sai liên tiếp → khóa 15 phút. Rate limit theo IP cho mọi endpoint /auth.
"""
from __future__ import annotations

import datetime as dt
import re

import pyotp
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..context import AppContext, get_ctx
from ..db import get_db
from ..models import Parent, WebSession
from ..models.core import utcnow
from ..schemas import ChangePasswordIn, LoginIn, PasswordIn, RegisterIn, TotpCodeIn
from ..security.deps import Principal, client_ip, current_principal, require_parent
from ..security.passwords import DUMMY_HASH, hash_password, validate_password_policy, verify_password
from ..security.sessions import create_session, revoke_session
from ..services import audit

router = APIRouter(prefix="/auth", tags=["auth"])
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _rate_limit(request: Request, ctx: AppContext) -> None:
    if not ctx.auth_limiter.allow(client_ip(request)):
        raise HTTPException(429, "Bạn thao tác quá nhanh. Vui lòng thử lại sau một phút.")


def _user_payload(p: Principal | None, parent: Parent | None, csrf: str) -> dict:
    return {
        "csrf_token": csrf,
        "role": p.role if p else (parent.role if parent else None),
        "child_id": p.child_id if p else None,
        "parent": None if parent is None else {
            "id": parent.id, "email": parent.email, "display_name": parent.display_name,
            "totp_enabled": parent.totp_enabled,
            "pause_until": parent.pause_until.isoformat(timespec="seconds") + "Z"
            if parent.pause_until and parent.pause_until > utcnow() else None,
        },
    }


@router.post("/register", status_code=201)
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db),
             ctx: AppContext = Depends(get_ctx)):
    _rate_limit(request, ctx)
    email = body.email.strip().lower()
    if not _EMAIL_RE.match(email):
        raise HTTPException(422, "Email không hợp lệ.")
    if err := validate_password_policy(body.password):
        raise HTTPException(422, err)
    if db.scalar(select(Parent).where(Parent.email == email)):
        raise HTTPException(409, "Email này đã được đăng ký.")
    parent = Parent(email=email, display_name=body.display_name.strip(), password_hash=hash_password(body.password))
    db.add(parent)
    db.commit()
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, ip=client_ip(request),
                 action="account.register", target=f"parent:{parent.id}")
    ws = create_session(db, response, role="parent", parent_id=parent.id,
                        hours=ctx.settings.session_hours, secure=ctx.settings.cookie_secure)
    return _user_payload(None, parent, ws.csrf_token)


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db),
          ctx: AppContext = Depends(get_ctx)):
    _rate_limit(request, ctx)
    ip = client_ip(request)
    parent = db.scalar(select(Parent).where(Parent.email == body.email.strip().lower()))
    if parent is None:
        verify_password(body.password, DUMMY_HASH)  # cân bằng thời gian phản hồi
        raise HTTPException(401, "Email hoặc mật khẩu không đúng.")
    now = utcnow()
    if parent.locked_until and parent.locked_until > now:
        local = parent.locked_until + dt.timedelta(hours=7)
        raise HTTPException(423, f"Tài khoản tạm khóa do nhập sai nhiều lần. Thử lại sau {local:%H:%M}.")

    ok = verify_password(body.password, parent.password_hash)
    if ok and parent.totp_enabled:
        if not body.totp:
            raise HTTPException(401, detail={"message": "Nhập mã 6 số từ ứng dụng xác thực.",
                                             "totp_required": True})
        ok = pyotp.TOTP(parent.totp_secret).verify(body.totp.strip(), valid_window=1)
    if not ok:
        parent.failed_logins += 1
        locked = parent.failed_logins >= ctx.settings.login_max_failures
        if locked:
            parent.locked_until = now + dt.timedelta(minutes=ctx.settings.lockout_minutes)
            parent.failed_logins = 0
        db.commit()
        audit.record(db, actor_type="system", actor_id="auth", parent_id=parent.id, ip=ip,
                     action="login.locked" if locked else "login.failed", target=f"parent:{parent.id}")
        if locked:
            raise HTTPException(423, f"Nhập sai {ctx.settings.login_max_failures} lần. Tài khoản tạm khóa "
                                     f"{ctx.settings.lockout_minutes} phút.")
        raise HTTPException(401, "Email hoặc mật khẩu không đúng.")

    parent.failed_logins = 0
    parent.locked_until = None
    db.commit()
    ws = create_session(db, response, role=parent.role, parent_id=parent.id,
                        hours=ctx.settings.session_hours, secure=ctx.settings.cookie_secure)
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, ip=ip,
                 action="login.success", target=f"parent:{parent.id}")
    return _user_payload(None, parent, ws.csrf_token)


@router.post("/logout")
def logout(response: Response, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    revoke_session(db, p.session, response)
    return {"ok": True}


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    """Trạng thái đăng nhập. Chưa đăng nhập trả 200 với authenticated=false (tránh lỗi 401 giả trên console)."""
    try:
        p = current_principal(request, db)
    except HTTPException:
        return {"authenticated": False, "role": None, "child_id": None, "parent": None, "csrf_token": ""}
    return {"authenticated": True, **_user_payload(p, p.parent, p.session.csrf_token)}


@router.post("/change-password")
def change_password(body: ChangePasswordIn, request: Request, parent: Parent = Depends(require_parent),
                    p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    if not verify_password(body.old_password, parent.password_hash):
        raise HTTPException(403, "Mật khẩu hiện tại không đúng.")
    if err := validate_password_policy(body.new_password):
        raise HTTPException(422, err)
    parent.password_hash = hash_password(body.new_password)
    # Đổi mật khẩu thường vì nghi bị lộ → đăng xuất mọi trình duyệt khác, chỉ giữ phiên đang dùng.
    db.execute(update(WebSession).where(WebSession.parent_id == parent.id, WebSession.role != "child-view",
                                        WebSession.id != p.session.id).values(revoked=True))
    db.commit()
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, ip=client_ip(request),
                 action="account.password_changed", target=f"parent:{parent.id}")
    return {"ok": True}


@router.post("/totp/setup")
def totp_setup(parent: Parent = Depends(require_parent), db: Session = Depends(get_db)):
    """Sinh bí mật TOTP mới (chưa bật). Bí mật được mã hóa AES-GCM trong DB."""
    if parent.totp_enabled:
        raise HTTPException(409, "Xác thực hai yếu tố đã bật.")
    secret = pyotp.random_base32()
    parent.totp_secret = secret
    db.commit()
    uri = pyotp.TOTP(secret).provisioning_uri(name=parent.email, issuer_name="OGK")
    return {"secret": secret, "otpauth_uri": uri}


@router.post("/totp/enable")
def totp_enable(body: TotpCodeIn, request: Request, parent: Parent = Depends(require_parent),
                db: Session = Depends(get_db)):
    if not parent.totp_secret or not pyotp.TOTP(parent.totp_secret).verify(body.code.strip(), valid_window=1):
        raise HTTPException(400, "Mã không đúng. Kiểm tra giờ trên điện thoại và thử lại.")
    parent.totp_enabled = True
    db.commit()
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, ip=client_ip(request),
                 action="account.totp_enabled", target=f"parent:{parent.id}")
    return {"ok": True}


@router.post("/totp/disable")
def totp_disable(body: PasswordIn, request: Request, parent: Parent = Depends(require_parent),
                 db: Session = Depends(get_db)):
    if not verify_password(body.password, parent.password_hash):
        raise HTTPException(403, "Mật khẩu không đúng.")
    parent.totp_enabled = False
    parent.totp_secret = None
    db.commit()
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, ip=client_ip(request),
                 action="account.totp_disabled", target=f"parent:{parent.id}")
    return {"ok": True}
