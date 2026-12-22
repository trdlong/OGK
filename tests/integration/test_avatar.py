"""Hình đại diện của trẻ (F4.1, F5.5, F5.6, NT2): hình có sẵn, ảnh tải lên, quyền xem và xóa.

Ảnh thử là hình vuông một màu do Pillow tạo, không phải ảnh người thật (C4).
"""
from __future__ import annotations

import base64
import datetime as dt
import io
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from server.app.db import new_session
from server.app.models import ChildLoginCode
from server.app.models.core import utcnow
from server.app.security.crypto import sha256_hex
from server.app.services.avatar_service import AVATAR_KINDS, MAX_IMAGE_BYTES
from tests.conftest import PARENT_PW, register

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[2]


def _img(fmt: str = "JPEG", exif: bool = False) -> bytes:
    buf = io.BytesIO()
    kw = {}
    if exif:
        e = Image.Exif()
        e[0x010F] = "May anh thu"
        kw["exif"] = e
    Image.new("RGB", (64, 64), "#3377cc").save(buf, fmt, **kw)
    return buf.getvalue()


def _url(raw: bytes, mime: str = "image/jpeg") -> str:
    return f"data:{mime};base64,{base64.b64encode(raw).decode()}"


@pytest.fixture
def parent(client):
    register(client, "avatar@example.com")
    return client


def _add(c, **kw):
    return c.post("/api/v1/children", json={"display_name": "Na", **kw})


def test_builtin_kinds_match_dashboard_files(parent):
    """Mỗi tên hình server chấp nhận phải có tệp hình ở dashboard; tên lạ bị từ chối."""
    files = {p.stem for p in (ROOT / "dashboard" / "src" / "img" / "avatars").glob("*.svg")}
    assert files == set(AVATAR_KINDS)
    for kind in ("cat", "sun"):
        body = _add(parent, avatar=kind).json()
        assert body["avatar"] == kind and body["avatar_url"] is None
    assert _add(parent, avatar="khong-co").status_code == 422
    assert _add(parent, avatar="photo").status_code == 400  # chọn "photo" mà không gửi ảnh


@pytest.mark.parametrize("fmt,mime", [("PNG", "image/png"), ("JPEG", "image/jpeg"), ("WEBP", "image/webp")])
def test_upload_and_view(parent, fmt, mime):
    raw = _img(fmt)
    body = _add(parent, avatar="photo", avatar_image=_url(raw, mime)).json()
    r = parent.get(body["avatar_url"])
    assert r.status_code == 200 and r.content == raw and r.headers["content-type"] == mime
    assert r.headers["x-content-type-options"] == "nosniff"


def test_reject_bad_images(parent):
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    bad = {
        "svg": _url(svg, "image/svg+xml"),
        "svg giả làm png": _url(svg, "image/png"),
        "quá lớn": _url(b"\xff\xd8\xff" + b"0" * MAX_IMAGE_BYTES),
        "còn EXIF": _url(_img("JPEG", exif=True)),
        "base64 hỏng": "data:image/png;base64,@@@",
        "địa chỉ ngoài": "https://example.com/a.png",
    }
    for ten, value in bad.items():
        assert _add(parent, avatar="photo", avatar_image=value).status_code == 400, ten


def test_edit_keeps_or_drops_photo(parent):
    cid = _add(parent, avatar="photo", avatar_image=_url(_img())).json()["id"]
    kept = parent.patch(f"/api/v1/children/{cid}", json={"display_name": "Na 2", "avatar": "photo"}).json()
    assert kept["display_name"] == "Na 2" and kept["avatar_url"]
    new = parent.patch(f"/api/v1/children/{cid}", json={"display_name": "Na 2", "avatar": "photo",
                                                        "avatar_image": _url(_img("PNG"), "image/png")}).json()
    assert new["avatar_url"] != kept["avatar_url"]  # mã phiên bản đổi để trình duyệt tải ảnh mới
    gone = parent.patch(f"/api/v1/children/{cid}", json={"display_name": "Na 2", "avatar": "fox"}).json()
    assert gone["avatar_url"] is None
    assert parent.get(f"/api/v1/children/{cid}/avatar").status_code == 404


def test_other_parent_cannot_view(parent, app):
    url = _add(parent, avatar="photo", avatar_image=_url(_img())).json()["avatar_url"]
    with TestClient(app, base_url="https://testserver") as other:
        register(other, "khac@example.com")
        assert other.get(url).status_code == 404


def test_child_sees_own_photo(parent, app):
    """Trẻ đăng nhập bằng mã ngắn hạn thì xem được ảnh của mình, nhưng không gọi được đường dẫn của phụ huynh."""
    raw = _img()
    cid = _add(parent, avatar="photo", avatar_image=_url(raw)).json()["id"]
    code = "ma-thu-" + "x" * 24
    with new_session() as db:
        db.add(ChildLoginCode(code_hash=sha256_hex(code), child_id=cid, expires_at=utcnow() + dt.timedelta(minutes=2)))
        db.commit()
    with TestClient(app, base_url="https://testserver") as kid:
        assert kid.get("/api/v1/child/avatar").status_code == 401
        assert kid.post("/api/v1/child/login", json={"code": code}).status_code == 200
        me = kid.get("/api/v1/child/me").json()
        assert kid.get(me["avatar_url"]).content == raw
        assert kid.get(f"/api/v1/children/{cid}/avatar").status_code == 403


def test_encrypted_and_removed_on_wipe(parent, app):
    raw = _img()
    cid = _add(parent, avatar="photo", avatar_image=_url(raw)).json()["id"]
    con = sqlite3.connect(app.state.ctx.settings.db_path)
    stored = con.execute("select avatar_image from children where id=?", (cid,)).fetchone()[0]
    assert stored.startswith("v1:") and base64.b64encode(raw).decode()[:40] not in stored
    r = parent.post(f"/api/v1/children/{cid}/wipe", json={"password": PARENT_PW, "confirm_text": "XOA DU LIEU"})
    assert r.status_code == 200
    assert con.execute("select avatar, avatar_image from children where id=?", (cid,)).fetchone() == ("cat", None)
    con.close()
