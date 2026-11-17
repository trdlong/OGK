"""P5 chính sách hết hạn (fail-closed có giới hạn / fail-open) và các sửa lỗi sau khi rà giao thức:
hạn refresh token 90 ngày, WebSocket kiểm thông điệp đầu, xác nhận lệnh sai kiểu → 422, vai trò admin."""
from __future__ import annotations

import datetime as dt
import json
import ssl
import time

import pytest

from tests.conftest import PARENT_PW, register
from tests.integration.helpers import ParentClient, make_agent

pytestmark = pytest.mark.integration


@pytest.fixture
def paired(live_server, certs_dir, tmp_path):
    parent = ParentClient(live_server.url, certs_dir / "ca.crt")
    parent.register()
    cid = parent.create_child("Na")
    agent = make_agent(live_server.url, tmp_path / "agent", (certs_dir / "server_pin.txt").read_text().strip())
    agent.pair(parent.pairing_code(cid))
    yield parent, cid, agent
    agent.shutdown()
    parent.close()


def _set_offline_mode(parent, cid, mode: str, days: int = 7, block_education: bool = False):
    s = parent.get_policy(cid)["settings"]
    s["offline"] = {"expiry_days": days, "mode": mode}
    if block_education:
        s["web"]["categories"]["education"] = "block"
    parent.put_policy(cid, s)


def test_p5_fail_closed_limited_keeps_rules_but_opens_education(paired):
    parent, cid, agent = paired
    _set_offline_mode(parent, cid, "fail_closed_limited", block_education=True)
    assert agent.sync.sync_once()
    assert agent.matcher.decide("olm.vn").action == "block"           # còn hạn: theo luật phụ huynh
    agent.store.set("last_sync_ts", agent.clock.trusted_now() - 8 * 86400)  # 8 ngày không đồng bộ
    assert agent.expired() and agent.expired_limited()
    agent.tray["last_beat"] = agent.mono()
    agent.tick()
    assert agent.matcher.decide("olm.vn").action == "allow"           # giáo dục luôn mở khi hết hạn
    assert agent.matcher.decide("www.facebook.com").action == "block"  # các luật khác vẫn giữ
    assert agent.matcher.decide("tongdai111.vn").action == "allow"    # NT6
    incidents = [i for i in agent.store.get("pending_incidents", []) if i["type"] == "policy_expired"]
    assert len(incidents) == 1 and incidents[0]["mode"] == "fail_closed_limited"
    agent.tick()                                                        # chỉ báo một lần
    assert len([i for i in agent.store.get("pending_incidents", []) if i["type"] == "policy_expired"]) == 1
    assert any(n["title"] == "Luật đã hết hạn" for n in agent.notifications)
    # Có mạng lại: sự cố được gửi lên nhật ký kiểm toán, hết trạng thái hết hạn
    assert agent.sync.sync_once()
    assert not agent.expired()
    assert any(i["action"] == "incident.policy_expired" for i in parent.c.get("/audit").json()["items"])


def test_p5_fail_open_disables_all_enforcement(paired):
    parent, cid, agent = paired
    _set_offline_mode(parent, cid, "fail_open")
    assert agent.sync.sync_once()
    agent.enforcer.lock_now()
    agent.store.set("last_sync_ts", agent.clock.trusted_now() - 8 * 86400)
    agent.tray["last_beat"] = agent.mono()
    d = agent.tick()
    assert d.state == "paused" and d.reason == "expired_open"
    assert agent.status_dict()["state_text"].startswith("Luật đã hết hạn")
    assert agent.resolver.filtering_enabled() is False                 # không lọc DNS
    assert agent.apps.enforcement_enabled() is False                   # không chặn ứng dụng


def test_heartbeat_interval_follows_server(paired):
    _parent, _cid, agent = paired
    assert agent.sync.sync_once()
    assert agent.sync.interval == 60.0
    base = {"server_time": time.time(), "commands": [], "policy_version": 0}
    agent.on_heartbeat(dict(base, heartbeat_seconds=5), 0.0)
    assert agent.sync.interval == 10.0          # chặn dưới 10 s
    agent.on_heartbeat(dict(base, heartbeat_seconds=1000), 0.0)
    assert agent.sync.interval == 300.0         # chặn trên 300 s


def test_ws_closes_revoked_device_on_recheck(paired, live_server, certs_dir, monkeypatch):
    """Thiết bị bị phụ huynh gỡ trong lúc đang nối WebSocket → lần kiểm lại kế tiếp đóng với mã 4401."""
    from websockets.exceptions import ConnectionClosed
    from websockets.sync.client import connect
    from server.app.routers import device as device_router
    monkeypatch.setattr(device_router, "WS_RECHECK_SECONDS", 1.0)
    parent, _cid, agent = paired
    ctx = ssl.create_default_context(cafile=str(certs_dir / "ca.crt"))
    uri = f"wss://localhost:{live_server.port}/api/v1/device/ws"
    with connect(uri, ssl=ctx, proxy=None, open_timeout=10) as ws:
        ws.send(json.dumps({"type": "auth", "token": agent.api.access_token()}))
        assert json.loads(ws.recv(timeout=5))["type"] == "hello"
        assert parent.c.delete(f"/devices/{agent.store.get('device_id')}").status_code == 200
        with pytest.raises(ConnectionClosed) as exc:
            while True:
                ws.recv(timeout=5)
        assert exc.value.rcvd is not None and exc.value.rcvd.code == 4401


def test_refresh_token_expires_after_90_days(client):
    from server.app.db import new_session
    from server.app.models import Device
    register(client, "rx@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
    ver = client.get("/api/v1/meta").json()["consent_version"]
    code = client.post(f"/api/v1/children/{cid}/pairing", json={"password": PARENT_PW, "consent_accepted": True,
                                                                "consent_version": ver}).json()["code"]
    enr = client.post("/api/v1/enroll", json={"code": code, "fingerprint": "fp-rx-12345"}).json()
    with new_session() as db:
        dev = db.get(Device, enr["device_id"])
        assert dev.refresh_expires_at is not None
        dev.refresh_expires_at = dev.refresh_expires_at - dt.timedelta(days=91)
        db.commit()
    r = client.post("/api/v1/device/token/refresh", json={"device_id": enr["device_id"], "refresh_token": enr["refresh_token"]})
    assert r.status_code == 401 and "hết hạn" in r.json()["detail"]
    h = {"Authorization": f"Bearer {enr['access_token']}"}
    assert client.post("/api/v1/device/commands/ack", json={"ids": ["x"]}, headers=h).status_code == 422
    assert client.post("/api/v1/device/commands/ack", json={"ids": [1, 2]}, headers=h).status_code == 200


def test_ws_requires_auth_message_type(paired, live_server, certs_dir):
    from websockets.sync.client import connect
    _parent, _cid, agent = paired
    ctx = ssl.create_default_context(cafile=str(certs_dir / "ca.crt"))
    uri = f"wss://localhost:{live_server.port}/api/v1/device/ws"
    from websockets.exceptions import ConnectionClosed
    with connect(uri, ssl=ctx, proxy=None, open_timeout=10) as ws:
        ws.send(json.dumps({"type": "hello", "token": agent.api.access_token()}))  # sai loại thông điệp
        with pytest.raises(ConnectionClosed) as exc:
            ws.recv(timeout=5)
        assert exc.value.rcvd is not None and exc.value.rcvd.code == 4401
    with connect(uri, ssl=ctx, proxy=None, open_timeout=10) as ws:
        ws.send(json.dumps({"type": "auth", "token": agent.api.access_token()}))
        assert json.loads(ws.recv(timeout=5))["type"] == "hello"
        ws.send(json.dumps({"type": "ack", "ids": "khong-phai-danh-sach"}))  # dữ liệu sai: bỏ qua, không rớt kết nối
        ws.send(json.dumps({"type": "ping"}))
        assert json.loads(ws.recv(timeout=5))["type"] == "pong"


def test_admin_role_overview_without_personal_data(client):
    from server.app.db import new_session
    from server.app.models import Parent
    register(client, "adm@example.com")
    assert client.get("/api/v1/admin/overview").status_code == 403   # phụ huynh thường không xem được
    with new_session() as db:
        p = db.query(Parent).filter(Parent.email == "adm@example.com").one()
        p.role = "admin"
        db.commit()
    client.post("/api/v1/auth/logout")
    client.headers.pop("X-CSRF-Token", None)
    r = client.post("/api/v1/auth/login", json={"email": "adm@example.com", "password": PARENT_PW})
    client.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    data = client.get("/api/v1/admin/overview").json()
    assert set(data) == {"parents", "children", "devices_active"}
    time.sleep(0)
