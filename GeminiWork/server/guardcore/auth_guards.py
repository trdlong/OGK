"""RBAC dependencies, session cookies, and query-level anti-IDOR helpers (F5.1, F5.2, F5.6)."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .crypto_engine import random_token, sha256_hex
from .database import db_dependency
from .middleware import COOKIE_NAME
from .schema_models import Account, DeviceAccessToken, KidProfile, PairedDevice, WebToken, utc_now


def peer_ip(request: Request) -> str:
    return request.client.host if request.client else ""


def issue_web_session(
    db: Session,
    response: Response,
    *,
    role: str,
    account_id: int | None = None,
    kid_id: int | None = None,
    hours: int = 12,
    secure: bool = True,
) -> WebToken:
    raw = random_token(32)
    csrf = random_token(24)
    tok = WebToken(
        token_digest=sha256_hex(raw),
        csrf_secret=csrf,
        role=role,
        account_id=account_id,
        kid_id=kid_id,
        expires_at=utc_now() + dt.timedelta(hours=hours),
    )
    db.add(tok)
    db.commit()
    response.set_cookie(
        key=COOKIE_NAME,
        value=raw,
        max_age=hours * 3600,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )
    return tok


def terminate_web_session(db: Session, tok: WebToken, response: Response, *, secure: bool = True) -> None:
    tok.revoked = True
    db.commit()
    response.delete_cookie(key=COOKIE_NAME, path="/", httponly=True, secure=secure, samesite="lax")


def revoke_peer_sessions(db: Session, account_id: int, *, keep_token_id: int) -> int:
    res = db.execute(
        update(WebToken)
        .where(WebToken.account_id == account_id, WebToken.id != keep_token_id, WebToken.revoked.is_(False))
        .values(revoked=True)
    )
    db.commit()
    return int(res.rowcount or 0)


@dataclass
class Identity:
    token: WebToken
    account: Account | None
    kid_id: int | None

    @property
    def role(self) -> str:
        if self.token.role in ("parent", "admin") and self.account is not None:
            return self.account.role
        return self.token.role


def load_identity(request: Request, db: Session = Depends(db_dependency)) -> Identity:
    sid = request.cookies.get(COOKIE_NAME)
    if not sid:
        raise HTTPException(401, "Vui lòng đăng nhập.")
    tok = db.scalar(select(WebToken).where(WebToken.token_digest == sha256_hex(sid)))
    if tok is None or tok.revoked or tok.expires_at < utc_now():
        raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn.")
    acc = db.get(Account, tok.account_id) if tok.account_id else None
    return Identity(token=tok, account=acc, kid_id=tok.kid_id)


def require_parent(ident: Identity = Depends(load_identity)) -> Account:
    # Strict F5.6 separation: admin NEVER accesses parent/kid PII endpoints!
    if ident.role != "parent" or ident.account is None:
        raise HTTPException(403, "Chức năng này chỉ dành cho phụ huynh.")
    return ident.account


def require_account_identity(ident: Identity = Depends(load_identity)) -> Identity:
    if ident.role not in ("parent", "admin") or ident.account is None:
        raise HTTPException(403, "Chỉ tài khoản đã xác thực mới được phép thao tác.")
    return ident


def require_admin(ident: Identity = Depends(load_identity)) -> Account:
    if ident.role != "admin" or ident.account is None:
        raise HTTPException(403, "Chức năng này chỉ dành cho quản trị viên Lab.")
    return ident.account


def require_kid_portal(ident: Identity = Depends(load_identity)) -> int:
    if ident.role != "child-view" or ident.kid_id is None:
        raise HTTPException(403, "Trang này chỉ dành cho hồ sơ trẻ.")
    return ident.kid_id


def owned_kid(db: Session, guardian: Account, kid_id: int) -> KidProfile:
    kid = db.scalar(select(KidProfile).where(KidProfile.id == kid_id, KidProfile.account_id == guardian.id))
    if kid is None:
        raise HTTPException(404, "Không tìm thấy hồ sơ trẻ.")
    return kid


def owned_device(db: Session, guardian: Account, device_id: str) -> PairedDevice:
    dev = db.scalar(select(PairedDevice).where(PairedDevice.id == device_id, PairedDevice.account_id == guardian.id))
    if dev is None:
        raise HTTPException(404, "Không tìm thấy thiết bị.")
    return dev


def resolve_device_token(db: Session, bearer: str) -> PairedDevice:
    if not bearer:
        raise HTTPException(401, "Thiếu token thiết bị.")
    row = db.get(DeviceAccessToken, sha256_hex(bearer))
    if row is None or row.expires_at < utc_now():
        raise HTTPException(401, "Token thiết bị không hợp lệ hoặc đã hết hạn.")
    dev = db.get(PairedDevice, row.device_id)
    if dev is None or dev.revoked:
        raise HTTPException(401, "Thiết bị đã bị thu hồi.")
    return dev


def require_device_bearer(request: Request, db: Session = Depends(db_dependency)) -> PairedDevice:
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        raise HTTPException(401, "Thiếu Bearer token thiết bị.")
    return resolve_device_token(db, auth[7:].strip())
