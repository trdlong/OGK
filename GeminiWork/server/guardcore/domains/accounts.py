"""Accounts domain: Argon2id registration, login + atomic lockout, replay-proof TOTP 2FA, password rotation."""
from __future__ import annotations

import datetime as dt
import json
import re

import pyotp
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth_guards import (
    Identity,
    issue_web_session,
    load_identity,
    peer_ip,
    require_account_identity,
    revoke_peer_sessions,
    terminate_web_session,
)
from ..crypto_engine import (
    check_password_strength,
    dummy_argon2_hash,
    hash_secret,
    verify_secret,
    verify_totp_step,
)
from ..database import db_dependency
from ..ledger import append_entry
from ..runtime_ctx import CoreRuntime, get_runtime
from ..schema_models import Account, DeviceDirective, PairedDevice, utc_now

router = APIRouter(prefix="/auth", tags=["accounts"])
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,63}$")


class StrictDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegisterDTO(StrictDTO):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)
    full_name: str = Field(default="Phụ huynh", min_length=1, max_length=80)

    @field_validator("full_name")
    @classmethod
    def _clean(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Tên hiển thị không được để trống.")
        return s


class LoginDTO(StrictDTO):
    email: str = Field(max_length=254)
    password: str = Field(max_length=256)
    totp: str | None = Field(default=None, max_length=10)


class PasswordOnlyDTO(StrictDTO):
    password: str = Field(max_length=256)


class RotatePasswordDTO(StrictDTO):
    current_password: str = Field(max_length=256)
    new_password: str = Field(max_length=256)


class ActivateTotpDTO(StrictDTO):
    password: str = Field(max_length=256)
    code: str = Field(min_length=6, max_length=8)


def _session_view(ident: Identity | None, acc: Account | None, csrf: str) -> dict:
    now = utc_now()
    return {
        "authenticated": acc is not None or (ident is not None and ident.kid_id is not None),
        "csrf_token": csrf,
        "role": ident.role if ident else (acc.role if acc else None),
        "kid_id": ident.kid_id if ident else None,
        "account": None
        if acc is None
        else {
            "id": acc.id,
            "email": acc.email,
            "full_name": acc.full_name,
            "role": acc.role,
            "totp_active": acc.totp_active,
            "pause_until": acc.pause_until.isoformat(timespec="seconds") + "Z"
            if acc.pause_until and acc.pause_until > now
            else None,
        },
    }


def _limit_auth(request: Request, core: CoreRuntime, bucket: str) -> None:
    if not core.auth_limiter.check(f"{bucket}:{peer_ip(request)}"):
        raise HTTPException(429, "Bạn thao tác quá nhanh. Vui lòng thử lại sau 1 phút.")


def _limit_sensitive(request: Request, core: CoreRuntime, acc_id: int) -> None:
    if not core.sensitive_limiter.check(f"sens:{acc_id}:{peer_ip(request)}"):
        raise HTTPException(429, "Quá nhiều thao tác bảo mật. Vui lòng đợi 1 phút.")


@router.post("/register", status_code=201)
def register(
    dto: RegisterDTO,
    request: Request,
    response: Response,
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    _limit_auth(request, core, "reg")
    email = dto.email.strip().lower()
    if not _EMAIL_RE.match(email) or ".." in email:
        raise HTTPException(422, "Địa chỉ email không hợp lệ.")
    if err := check_password_strength(dto.password):
        raise HTTPException(422, err)
    acc = Account(email=email, full_name=dto.full_name, password_hash=hash_secret(dto.password), role="parent")
    db.add(acc)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email này đã tồn tại trong hệ thống.")
    append_entry(
        db,
        actor_kind="parent",
        actor_ref=acc.id,
        account_id=acc.id,
        ip=peer_ip(request),
        event_code="account.registered",
        subject_ref=f"account:{acc.id}",
    )
    tok = issue_web_session(
        db, response, role=acc.role, account_id=acc.id, hours=core.settings.parent_session_hours, secure=core.settings.cookie_secure
    )
    return _session_view(None, acc, tok.csrf_secret)


@router.post("/login")
def login(
    dto: LoginDTO,
    request: Request,
    response: Response,
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    _limit_auth(request, core, "login")
    ip = peer_ip(request)
    email = dto.email.strip().lower()
    acc = db.scalar(select(Account).where(Account.email == email))
    if acc is None:
        verify_secret(dto.password, dummy_argon2_hash())
        raise HTTPException(401, "Email hoặc mật khẩu không đúng.")

    now = utc_now()
    if acc.locked_until and acc.locked_until > now:
        verify_secret(dto.password, dummy_argon2_hash())
        loc = acc.locked_until + dt.timedelta(minutes=core.settings.tz_offset_min)
        raise HTTPException(423, f"Tài khoản tạm khóa vì nhập sai nhiều lần. Thử lại sau {loc:%H:%M}.")

    ok = verify_secret(dto.password, acc.password_hash)
    step_used: int | None = None
    if ok and acc.totp_active:
        if not dto.totp:
            raise HTTPException(401, detail={"message": "Nhập mã 6 số từ ứng dụng xác thực.", "totp_required": True})
        if acc.totp_secret:
            step_used = verify_totp_step(acc.totp_secret, dto.totp, acc.totp_last_step)
        ok = step_used is not None

    if not ok:
        db.execute(update(Account).where(Account.id == acc.id).values(failed_attempts=Account.failed_attempts + 1))
        db.commit()
        db.refresh(acc)
        tripped = acc.failed_attempts >= core.settings.max_login_failures
        if tripped:
            acc.locked_until = now + dt.timedelta(minutes=core.settings.lockout_minutes)
            acc.failed_attempts = 0
            db.commit()
        append_entry(
            db,
            actor_kind="system",
            actor_ref="auth",
            account_id=acc.id,
            ip=ip,
            event_code="account.locked" if tripped else "account.login_failed",
            subject_ref=f"account:{acc.id}",
        )
        if tripped:
            raise HTTPException(423, f"Nhập sai {core.settings.max_login_failures} lần. Tạm khóa {core.settings.lockout_minutes} phút.")
        raise HTTPException(401, "Email hoặc mật khẩu không đúng.")

    acc.failed_attempts = 0
    acc.locked_until = None
    if step_used is not None:
        acc.totp_last_step = step_used
    db.commit()
    tok = issue_web_session(
        db, response, role=acc.role, account_id=acc.id, hours=core.settings.parent_session_hours, secure=core.settings.cookie_secure
    )
    append_entry(
        db,
        actor_kind=acc.role,
        actor_ref=acc.id,
        account_id=acc.id,
        ip=ip,
        event_code="account.login",
        subject_ref=f"account:{acc.id}",
    )
    return _session_view(None, acc, tok.csrf_secret)


@router.get("/session")
def get_session(request: Request, db: Session = Depends(db_dependency)):
    try:
        ident = load_identity(request, db)
    except HTTPException:
        return {"authenticated": False, "csrf_token": "", "role": None, "kid_id": None, "account": None}
    return _session_view(ident, ident.account, ident.token.csrf_secret)


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    ident: Identity = Depends(load_identity),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    terminate_web_session(db, ident.token, response, secure=core.settings.cookie_secure)
    if ident.account is not None:
        append_entry(
            db,
            actor_kind=ident.role,
            actor_ref=ident.account.id,
            account_id=ident.account.id,
            ip=peer_ip(request),
            event_code="account.logout",
            subject_ref=f"account:{ident.account.id}",
        )
    return {"ok": True}


@router.post("/password")
def rotate_password(
    dto: RotatePasswordDTO,
    request: Request,
    ident: Identity = Depends(require_account_identity),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    acc = ident.account
    assert acc is not None
    _limit_sensitive(request, core, acc.id)
    if not verify_secret(dto.current_password, acc.password_hash):
        raise HTTPException(403, "Mật khẩu hiện tại không đúng.")
    if err := check_password_strength(dto.new_password):
        raise HTTPException(422, err)
    acc.password_hash = hash_secret(dto.new_password)
    db.commit()

    revoked_n = revoke_peer_sessions(db, acc.id, keep_token_id=ident.token.id)
    new_verifier = hash_secret(dto.new_password)
    devs = list(db.scalars(select(PairedDevice).where(PairedDevice.account_id == acc.id, PairedDevice.revoked.is_(False))))
    for d in devs:
        d.uninstall_verifier = new_verifier
        cmd = DeviceDirective(device_id=d.id, kind="sync_verifier", payload_json=json.dumps({"verifier": new_verifier}))
        db.add(cmd)
        db.flush()
        core.broker.push_to_device(d.id, {"type": "directive", "directive": {"id": cmd.id, "kind": cmd.kind, "payload": {"verifier": new_verifier}}})
    db.commit()

    append_entry(
        db,
        actor_kind=acc.role,
        actor_ref=acc.id,
        account_id=acc.id,
        ip=peer_ip(request),
        event_code="account.password_changed",
        subject_ref=f"account:{acc.id}",
        after={"revoked_sessions": revoked_n},
    )
    return {"ok": True, "revoked_sessions": revoked_n}


@router.post("/totp/begin")
def totp_begin(
    dto: PasswordOnlyDTO,
    request: Request,
    ident: Identity = Depends(require_account_identity),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    acc = ident.account
    assert acc is not None
    _limit_sensitive(request, core, acc.id)
    if not verify_secret(dto.password, acc.password_hash):
        raise HTTPException(403, "Mật khẩu hiện tại không đúng.")
    if acc.totp_active:
        raise HTTPException(409, "Bảo mật 2 bước (2FA) đang được bật.")
    secret = pyotp.random_base32()
    acc.totp_secret = secret
    acc.totp_last_step = None
    db.commit()
    append_entry(
        db, actor_kind=acc.role, actor_ref=acc.id, account_id=acc.id, ip=peer_ip(request), event_code="account.totp_setup", subject_ref=f"account:{acc.id}"
    )
    uri = pyotp.TOTP(secret).provisioning_uri(name=acc.email, issuer_name="OpenGuard Kids")
    return {"secret": secret, "otpauth_uri": uri}


@router.post("/totp/confirm")
def totp_confirm(
    dto: ActivateTotpDTO,
    request: Request,
    ident: Identity = Depends(require_account_identity),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    acc = ident.account
    assert acc is not None
    _limit_sensitive(request, core, acc.id)
    if not verify_secret(dto.password, acc.password_hash):
        raise HTTPException(403, "Mật khẩu không đúng.")
    if not acc.totp_secret:
        raise HTTPException(400, "Chưa khởi tạo khóa 2FA.")
    step = verify_totp_step(acc.totp_secret, dto.code, acc.totp_last_step)
    if step is None:
        raise HTTPException(400, "Mã 6 số không đúng hoặc đã dùng. Kiểm tra đồng hồ điện thoại.")
    acc.totp_active = True
    acc.totp_last_step = step
    db.commit()
    revoke_peer_sessions(db, acc.id, keep_token_id=ident.token.id)
    append_entry(
        db, actor_kind=acc.role, actor_ref=acc.id, account_id=acc.id, ip=peer_ip(request), event_code="account.totp_enabled", subject_ref=f"account:{acc.id}"
    )
    return {"ok": True}


@router.post("/totp/disable")
def totp_disable(
    dto: PasswordOnlyDTO,
    request: Request,
    ident: Identity = Depends(require_account_identity),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    acc = ident.account
    assert acc is not None
    _limit_sensitive(request, core, acc.id)
    if not verify_secret(dto.password, acc.password_hash):
        raise HTTPException(403, "Mật khẩu không đúng.")
    acc.totp_active = False
    acc.totp_secret = None
    acc.totp_last_step = None
    db.commit()
    append_entry(
        db, actor_kind=acc.role, actor_ref=acc.id, account_id=acc.id, ip=peer_ip(request), event_code="account.totp_disabled", subject_ref=f"account:{acc.id}"
    )
    return {"ok": True}
