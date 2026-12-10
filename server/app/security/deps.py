"""Dependency xác thực và phân quyền cho FastAPI (F5.2, F5.4, F5.6).

- Phụ huynh: cookie phiên `ogk_session`; trẻ (child-view): cookie riêng `ogk_child_session` → bảng sessions.
- Thiết bị: header `Authorization: Bearer <access token>` → bảng access_tokens.
- Chống IDOR (F5.6): mọi truy vấn dữ liệu trẻ đi qua `owned_child()` lọc theo parent_id NGAY
  trong câu truy vấn; ID không thuộc mình trả 404 (không lộ là ID có tồn tại).
"""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import AccessToken, Child, Device, Parent, WebSession
from ..models.core import utcnow
from .crypto import sha256_hex

SESSION_COOKIE = "ogk_session"  # phụ huynh/quản trị
# Trang của trẻ dùng cookie RIÊNG: demo trên một máy (hoặc bố mẹ mở trang của con trên máy mình) thì đăng nhập
# child-view không còn ghi đè phiên phụ huynh trong cùng trình duyệt (trước đây dashboard báo "dành cho phụ huynh").
CHILD_SESSION_COOKIE = "ogk_child_session"
CHILD_API_PREFIX = "/api/v1/child/"


def cookie_name_for_role(role: str) -> str:
    return CHILD_SESSION_COOKIE if role == "child-view" else SESSION_COOKIE


def session_token(request: Request) -> str | None:
    """Mã phiên dùng cho request này: API của trẻ ưu tiên cookie trẻ, còn lại ưu tiên cookie phụ huynh.

    Thiếu cookie ưu tiên thì dùng cookie kia, để vai trò sai vẫn bị từ chối bằng 403 rõ ràng (vd trẻ gọi API phụ huynh).
    Middleware CSRF và current_principal cùng gọi hàm này nên luôn kiểm cùng một phiên.
    """
    first, second = SESSION_COOKIE, CHILD_SESSION_COOKIE
    if request.url.path.startswith(CHILD_API_PREFIX):
        first, second = second, first
    return request.cookies.get(first) or request.cookies.get(second)


def client_ip(request: Request) -> str:
    """IP của client (không tin X-Forwarded-For vì server không đứng sau proxy)."""
    return request.client.host if request.client else ""


def load_session(db: Session, token: str | None) -> WebSession | None:
    """Tìm phiên còn hiệu lực theo mã trong cookie."""
    if not token:
        return None
    ws = db.scalar(select(WebSession).where(WebSession.token_hash == sha256_hex(token)))
    if ws is None or ws.revoked or ws.expires_at < utcnow():
        return None
    return ws


@dataclass
class Principal:
    """Người đang gọi API: phiên + phụ huynh (nếu vai trò parent/admin) hoặc trẻ (child-view)."""

    session: WebSession
    parent: Parent | None
    child_id: int | None

    @property
    def role(self) -> str:
        return self.session.role


def current_principal(request: Request, db: Session = Depends(get_db)) -> Principal:
    ws = load_session(db, session_token(request))
    if ws is None:
        raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn.")
    parent = db.get(Parent, ws.parent_id) if ws.parent_id else None
    return Principal(session=ws, parent=parent, child_id=ws.child_id)


def require_parent(p: Principal = Depends(current_principal)) -> Parent:
    """Chỉ cho vai trò parent/admin."""
    if p.role not in ("parent", "admin") or p.parent is None:
        raise HTTPException(403, "Chức năng này dành cho phụ huynh.")
    return p.parent


def require_admin(p: Principal = Depends(current_principal)) -> Parent:
    if p.role != "admin" or p.parent is None:
        raise HTTPException(403, "Chức năng này dành cho quản trị.")
    return p.parent


def require_child_view(p: Principal = Depends(current_principal)) -> int:
    """Vai trò child-view chỉ đọc dữ liệu của chính trẻ đó. Trả về child_id."""
    if p.role != "child-view" or p.child_id is None:
        raise HTTPException(403, "Trang này dành cho em.")
    return p.child_id


def owned_child(db: Session, parent: Parent, child_id: int) -> Child:
    """Lấy trẻ CHỈ KHI thuộc phụ huynh hiện tại (lọc ở tầng truy vấn) — chống IDOR."""
    child = db.scalar(select(Child).where(Child.id == child_id, Child.parent_id == parent.id))
    if child is None:
        raise HTTPException(404, "Không tìm thấy.")
    return child


def owned_device(db: Session, parent: Parent, device_id: str) -> Device:
    dev = db.scalar(select(Device).where(Device.id == device_id, Device.parent_id == parent.id))
    if dev is None:
        raise HTTPException(404, "Không tìm thấy.")
    return dev


def current_device(request: Request, db: Session = Depends(get_db)) -> Device:
    """Xác thực thiết bị bằng access token (F5.4). Thiết bị bị thu hồi → 401."""
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        raise HTTPException(401, "Thiếu access token.")
    return device_from_token(db, auth[7:].strip())


def device_from_token(db: Session, token: str) -> Device:
    row = db.get(AccessToken, sha256_hex(token))
    if row is None or row.expires_at < utcnow():
        raise HTTPException(401, "Access token không hợp lệ hoặc đã hết hạn.")
    dev = db.get(Device, row.device_id)
    if dev is None or dev.revoked:
        raise HTTPException(401, "Thiết bị đã bị thu hồi.")
    return dev
