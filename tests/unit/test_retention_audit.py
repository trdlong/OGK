"""Unit test F3.4 (tự xóa sau 90 ngày), F4.4 (nhật ký chỉ-thêm, diễn đạt lại cho trẻ), F5.1 rate limit."""
from __future__ import annotations

import datetime as dt
import uuid

from tests.conftest import register


def test_retention_purges_older_than_90_days(client):
    from server.app.db import new_session
    from server.app.jobs.retention import purge_expired
    from server.app.models import AuditLog, Child, Device, Event
    from server.app.models.core import utcnow

    register(client, "ret@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
    with new_session() as db:
        child = db.get(Child, cid)
        dev = Device(child_id=cid, parent_id=child.parent_id, fingerprint="fp")
        db.add(dev)
        db.commit()
        for days in (1, 89, 91, 200):
            db.add(Event(idem_key=str(uuid.uuid4()), ts=utcnow() - dt.timedelta(days=days), device_id=dev.id,
                         child_id=cid, type="app_stop", subject="a.exe", duration_sec=1))
        db.add(AuditLog(parent_id=child.parent_id, actor_type="system", actor_id="t", action="old",
                        ts=utcnow() - dt.timedelta(days=120)))
        db.commit()
        counts = purge_expired(db, 90)
        assert counts["events"] == 2 and counts["audit_log"] == 1
        assert db.query(Event).count() == 2


def test_audit_has_no_update_or_delete_api(app):
    routes = [(getattr(r, "path", ""), getattr(r, "methods", set())) for r in app.router.routes]
    from fastapi.routing import APIRoute

    def all_routes(router):
        for r in router.routes:
            if isinstance(r, APIRoute):
                yield r
            elif hasattr(r, "original_router"):
                yield from all_routes(r.original_router)
            elif hasattr(r, "routes"):
                yield from all_routes(r)
    audit_routes = [r for r in all_routes(app.router) if "audit" in r.path]
    assert audit_routes, routes
    for r in audit_routes:
        assert r.methods <= {"GET", "HEAD"}, f"{r.path} không được có thao tác ghi"


def test_policy_change_audited_with_old_new_and_friendly_text(client):
    register(client, "aud@example.com", name="Mẹ")
    cid = client.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
    pol = client.get(f"/api/v1/children/{cid}/policy").json()["settings"]
    pol["quota"] = {"weekday_min": 60, "weekend_min": 90}
    client.put(f"/api/v1/children/{cid}/policy", json=pol)
    row = next(i for i in client.get("/api/v1/audit").json()["items"] if i["action"] == "policy.quota")
    assert '"weekday_min": 90' in row["old_value"] and '"weekday_min": 60' in row["new_value"]
    assert row["ip"]  # có IP
    from server.app.db import new_session
    from server.app.models import AuditLog
    from server.app.services.audit import friendly_text
    with new_session() as db:
        text = friendly_text(db.get(AuditLog, row["id"]), "Mẹ")
    assert "Mẹ đổi giờ chơi ngày thường từ 90 phút thành 60 phút" in text


def test_rate_limiter_sliding_window():
    from server.app.security.ratelimit import SlidingWindowLimiter
    lim = SlidingWindowLimiter(3, 60)
    assert all(lim.allow("1.2.3.4", now=t) for t in (0, 1, 2))
    assert not lim.allow("1.2.3.4", now=3)
    assert lim.allow("5.6.7.8", now=3)       # IP khác không bị ảnh hưởng
    assert lim.allow("1.2.3.4", now=61)      # hết cửa sổ 60 giây


def test_totp_login_flow(client):
    import pyotp
    from tests.conftest import PARENT_PW
    register(client, "totp@example.com")
    secret = client.post("/api/v1/auth/totp/setup", json={}).json()["secret"]
    assert client.post("/api/v1/auth/totp/enable", json={"code": "000000"}).status_code == 400
    assert client.post("/api/v1/auth/totp/enable", json={"code": pyotp.TOTP(secret).now()}).status_code == 200
    client.post("/api/v1/auth/logout")
    client.headers.pop("X-CSRF-Token", None)
    r = client.post("/api/v1/auth/login", json={"email": "totp@example.com", "password": PARENT_PW})
    assert r.status_code == 401 and r.json()["detail"]["totp_required"]
    r = client.post("/api/v1/auth/login", json={"email": "totp@example.com", "password": PARENT_PW,
                                                "totp": pyotp.TOTP(secret).now()})
    assert r.status_code == 200


def _all_action_codes() -> set[str]:
    """Mọi mã hành động server có thể ghi: chuỗi cố định trong mã + các mã sinh động (sự cố, lệnh, trạng thái)."""
    import pathlib
    import re
    from server.app.routers.device import INCIDENT_TYPES
    codes: set[str] = set()
    for p in pathlib.Path("server/app").rglob("*.py"):
        codes |= set(re.findall(r'action="([a-z_]+\.[a-z_]+)"', p.read_text(encoding="utf-8")))
    codes |= {"pause.start", "pause.stop", "policy.quota", "policy.schedule", "policy.web", "policy.apps", "policy.update"}
    codes |= {f"incident.{k}" for k in INCIDENT_TYPES} | {"incident.uninstall_denied"}
    codes |= {f"command.{t}" for t in ("lock", "unlock", "add_time")}
    codes |= {f"request.{s}" for s in ("approved", "rejected")} | {f"task.{s}" for s in ("approved", "rejected")}
    return {c for c in codes if not c.startswith("login.")}  # login.* không hiện cho trẻ


def test_child_audit_never_shows_raw_action_codes():
    """NT5: trẻ đọc câu tiếng Việt, không bao giờ thấy mã kiểu 'task.created' hay 'incident.clock_tamper'."""
    from server.app.models import AuditLog
    from server.app.services.audit import _ACTION_TEXT, friendly_text
    codes = _all_action_codes()
    assert len(codes) >= 30
    missing = sorted(c for c in codes if c not in _ACTION_TEXT)
    assert not missing, f"thiếu câu cho trẻ: {missing}"
    ts = dt.datetime(2026, 12, 8, 3, 0, 0)
    for code in sorted(codes) + ["future.unknown_thing", "incident.new_kind"]:
        text = friendly_text(AuditLog(ts=ts, actor_type="parent", actor_id="1", action=code), "Mẹ")
        assert code not in text and "." not in text.rstrip(".").split(",", 1)[1], text


def test_child_actor_is_em_not_parent_name():
    from server.app.models import AuditLog
    from server.app.services.audit import friendly_text
    row = AuditLog(ts=dt.datetime(2026, 12, 8, 3, 0, 0), actor_type="child", actor_id="7", action="task.reported")
    assert friendly_text(row, "Mẹ") == "Thứ Ba 08/12, Em báo đã làm xong nhiệm vụ."
