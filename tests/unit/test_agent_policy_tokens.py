"""Unit test: agent từ chối chính sách cũ (chống phát lại, F4.3), token thiết bị 15 phút + làm mới + thu hồi
(F5.4), giám sát biểu tượng khay và tự dừng (F5.9)."""
from __future__ import annotations

import datetime as dt

import pytest

from tests.conftest import PARENT_PW, register


def test_agent_rejects_tampered_and_older_policy(tmp_path):
    from ogk_agent.core.policy import PolicyRejected, verify_envelope
    from server.app.security.signing import PolicySigner
    signer = PolicySigner(tmp_path / "k.pem")
    pub = signer.public_key_b64()

    def env(version, child=7, **extra):
        body = {"version": version, "child_id": child, "quota": {"weekday_min": 60, "weekend_min": 90}, **extra}
        return {"body": body, "signature": signer.sign(body)}

    assert verify_envelope(env(5), pub, 7, 4)["version"] == 5
    assert verify_envelope(env(5), pub, 7, 5)["version"] == 5          # nhận lại chính nó: hợp lệ
    with pytest.raises(PolicyRejected) as e:
        verify_envelope(env(3), pub, 7, 5)                              # phát lại bản cũ (lỏng hơn)
    assert e.value.reason == "old_version"
    with pytest.raises(PolicyRejected) as e:
        verify_envelope(env(6, child=8), pub, 7, 5)                     # chính sách của trẻ khác
    assert e.value.reason == "wrong_child"
    bad = env(6)
    bad["body"]["quota"]["weekday_min"] = 999
    with pytest.raises(PolicyRejected) as e:
        verify_envelope(bad, pub, 7, 5)
    assert e.value.reason == "bad_signature"
    other = PolicySigner(tmp_path / "k2.pem")                           # ký bằng khóa khác
    body = {"version": 9, "child_id": 7}
    with pytest.raises(PolicyRejected):
        verify_envelope({"body": body, "signature": other.sign(body)}, pub, 7, 5)


def _enroll(client):
    register(client, "tok@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
    ver = client.get("/api/v1/meta").json()["consent_version"]
    code = client.post(f"/api/v1/children/{cid}/pairing", json={"password": PARENT_PW, "consent_accepted": True,
                                                                "consent_version": ver}).json()["code"]
    return client.post("/api/v1/enroll", json={"code": code, "fingerprint": "fp-tok-123"}).json()


def test_device_token_expiry_refresh_and_revocation(client):
    from server.app.db import new_session
    from server.app.models import AccessToken
    enr = _enroll(client)
    assert enr["expires_in"] == 15 * 60
    h = {"Authorization": f"Bearer {enr['access_token']}"}
    assert client.get("/api/v1/device/policy", headers=h).status_code == 200
    with new_session() as db:  # giả lập 16 phút sau
        for t in db.query(AccessToken).all():
            t.expires_at = t.expires_at - dt.timedelta(minutes=16)
        db.commit()
    assert client.get("/api/v1/device/policy", headers=h).status_code == 401
    r = client.post("/api/v1/device/token/refresh", json={"device_id": enr["device_id"], "refresh_token": enr["refresh_token"]})
    assert r.status_code == 200
    new = r.json()
    assert client.get("/api/v1/device/policy", headers={"Authorization": f"Bearer {new['access_token']}"}).status_code == 200
    # refresh token cũ đã bị xoay vòng → không dùng lại được
    assert client.post("/api/v1/device/token/refresh", json={"device_id": enr["device_id"],
                                                             "refresh_token": enr["refresh_token"]}).status_code == 401
    # Phụ huynh gỡ thiết bị → mọi token bị thu hồi ngay
    assert client.delete(f"/api/v1/devices/{enr['device_id']}").status_code == 200
    assert client.get("/api/v1/device/policy", headers={"Authorization": f"Bearer {new['access_token']}"}).status_code == 401
    assert client.post("/api/v1/device/token/refresh", json={"device_id": enr["device_id"],
                                                             "refresh_token": new["refresh_token"]}).status_code == 401


class FakePlatform:
    name = "dev"
    machine_secret_scope = False

    def __init__(self):
        self.launches = 0

    def launch_tray(self):
        self.launches += 1
        return True

    def session_locked(self):
        return False

    def active_session_id(self):
        return None

    def user_signed_in(self):
        return True

    def disconnect_session(self):
        pass

    def current_user_is_admin(self):
        return False

    def fingerprint(self):
        return "fp"


def test_tray_watchdog_relaunch_then_self_stop(tmp_path):
    """F5.9: mất tín hiệu biểu tượng 15 giây → mở lại Tray; 60 giây → ngừng thu thập và tự dừng."""
    from ogk_agent.config import AgentConfig
    from ogk_agent.runtime import AgentRuntime

    clock = {"t": 1000.0}
    cfg = AgentConfig(data_dir=str(tmp_path), pin_sha256="00" * 32, enable_dns=False, enable_apps=False)
    plat = FakePlatform()
    rt = AgentRuntime(cfg, plat, mono=lambda: clock["t"], secrets=_MemSecrets(), tray_required=True)
    rt.tray_beat({"icon_visible": True, "idle_sec": 0})
    assert rt.collecting()
    clock["t"] += 10
    rt._watch_tray(clock["t"])
    assert plat.launches == 0 and rt.collecting()
    clock["t"] += 10                     # 20 giây không có nhịp tim
    rt._watch_tray(clock["t"])
    assert plat.launches == 1 and not rt.collecting()
    assert any(i["type"] == "tray_missing" for i in rt.store.get("pending_incidents", []))
    clock["t"] += 45                     # 65 giây
    rt._watch_tray(clock["t"])
    assert rt.self_stop
    assert any(i["type"] == "agent_self_stop" for i in rt.store.get("pending_incidents", []))
    # Biểu tượng hiện nhưng báo icon_visible=False cũng không được thu
    rt.self_stop = False
    rt.tray_beat({"icon_visible": False})
    assert not rt.collecting()


class _MemSecrets:
    def __init__(self):
        self.d = {}

    def load(self):
        return dict(self.d)

    def save(self, s):
        self.d = dict(s)

    def clear(self):
        self.d = {}
