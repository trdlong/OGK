"""Tạo/hủy phiên đăng nhập phía máy chủ và đặt cookie an toàn (F5.2).

Cookie `ogk_session`: HttpOnly (JavaScript không đọc được → XSS không lấy cắp được phiên),
Secure (chỉ gửi qua HTTPS), SameSite=Lax (trình duyệt không gửi cookie trong POST từ trang khác),
hạn 12 giờ. Mã CSRF đồng bộ được trả trong thân JSON để SPA gửi lại qua header X-CSRF-Token.
"""
from __future__ import annotations

import datetime as dt
import secrets

from fastapi import Response
from sqlalchemy.orm import Session

from ..models import WebSession
from ..models.core import utcnow
from .crypto import new_token, sha256_hex
from .deps import cookie_name_for_role


def create_session(db: Session, response: Response, *, role: str, parent_id: int | None = None,
                   child_id: int | None = None, hours: int = 12, secure: bool = True) -> WebSession:
    token = new_token()
    ws = WebSession(token_hash=sha256_hex(token), role=role, parent_id=parent_id, child_id=child_id,
                    csrf_token=secrets.token_urlsafe(32),
                    expires_at=utcnow() + dt.timedelta(hours=hours))
    db.add(ws)
    db.commit()
    response.set_cookie(cookie_name_for_role(role), token, max_age=hours * 3600, httponly=True, secure=secure,
                        samesite="lax", path="/")
    return ws


def revoke_session(db: Session, ws: WebSession, response: Response) -> None:
    """Đăng xuất: hủy phiên PHÍA MÁY CHỦ (cookie bị đánh cắp cũng vô dụng) và xóa cookie."""
    ws.revoked = True
    db.commit()
    response.delete_cookie(cookie_name_for_role(ws.role), path="/")
