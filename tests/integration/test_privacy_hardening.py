"""Các sửa lỗi sau rà mô hình mối đe dọa/quyền riêng tư: chính sách cache bị sửa → dự phòng thận trọng; xóa dữ liệu
giữ nhật ký kiểm toán và xóa yêu cầu chưa gửi trên agent; ghép lại cùng máy thu hồi bản ghi cũ; xóa hẳn hồ sơ trẻ;
tray_token nằm riêng trong thư mục ipc/."""
from __future__ import annotations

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
    yield parent, cid, agent, tmp_path
    agent.shutdown()
    parent.close()


def test_tampered_cache_falls_back_to_conservative_policy(paired, live_server, certs_dir):
    parent, cid, agent, tmp = paired
    env = agent.store.get("policy_envelope")
    env["body"]["quota"] = {"weekday_min": 1440, "weekend_min": 1440}   # trẻ sửa tệp cache để có cả ngày
    env["body"]["web"]["categories"]["social"] = "allow"
    agent.store.set("policy_envelope", env)
    agent.shutdown()
    restarted = make_agent(live_server.url, tmp / "agent", (certs_dir / "server_pin.txt").read_text().strip())
    try:
        assert restarted.policy.body["quota"]["weekday_min"] == 90           # không phải 1440
        assert restarted.matcher.decide("www.facebook.com").action == "block"
        assert any(i["type"] == "policy_rejected" for i in restarted.store.get("pending_incidents", []))
        assert restarted.sync.sync_once()                                     # có mạng → tải lại chính sách thật
        assert restarted.policy.version >= 1 and restarted.policy.body["child_id"] == cid
    finally:
        restarted.shutdown()


def test_wipe_keeps_audit_and_clears_unsent_child_text(paired):
    parent, cid, agent, _ = paired
    agent.store.set("pending_requests", [{"kind": "more_time", "minutes": 15, "subject": "", "reason": "Em làm bài"}])
    parent.c.put(f"/children/{cid}/policy", json=parent.get_policy(cid)["settings"] | {
        "quota": {"weekday_min": 60, "weekend_min": 90}})
    before = parent.c.get("/audit", params={"child_id": cid}).json()["total"]
    r = parent.c.post(f"/children/{cid}/wipe", json={"password": PARENT_PW, "confirm_text": "XOA DU LIEU"})
    assert r.status_code == 200 and "audit_log" not in r.json()["deleted"]
    items = parent.c.get("/audit", params={"child_id": cid}).json()
    assert items["total"] == before + 1 and items["items"][0]["action"] == "data.wipe"   # chỉ thêm, gắn với trẻ
    assert agent.sync.sync_once()                         # agent nhận lệnh wipe qua heartbeat
    assert agent.store.get("pending_requests", []) == []
    assert any(n["title"] == "Đã xóa dữ liệu" for n in agent.notifications)


def test_repair_same_machine_revokes_old_device(paired, live_server, certs_dir):
    parent, cid, agent, tmp = paired
    old_id = agent.store.get("device_id")
    second = make_agent(live_server.url, tmp / "agent2", (certs_dir / "server_pin.txt").read_text().strip())
    try:
        second.pair(parent.pairing_code(cid))                 # cùng máy (cùng fingerprint) → cài lại
        devices = parent.c.get("/children").json()["items"][0]["devices"]
        assert [d["id"] for d in devices] == [second.store.get("device_id")]
        assert agent.sync.sync_once() is False                # token của bản ghi cũ hết hiệu lực
        actions = [i["action"] for i in parent.c.get("/audit").json()["items"]]
        assert "device.replaced" in actions and old_id != second.store.get("device_id")
    finally:
        second.shutdown()


def test_tray_token_in_separate_ipc_folder(paired):
    _parent, _cid, agent, tmp = paired
    from tests.conftest import free_port
    from ogk_agent.ipc.local_api import LocalApiServer
    api = LocalApiServer(agent, free_port(), tmp / "agent")
    api.start()
    try:
        assert (tmp / "agent" / "ipc" / "tray_token").exists()
        assert not (tmp / "agent" / "tray_token").exists()
    finally:
        api.stop()


def test_delete_child_profile_requires_name_and_password(client):
    from server.app.db import new_session
    from server.app.models import Consent, Device, Policy
    register(client, "del@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Bé Mây"}).json()["id"]
    ver = client.get("/api/v1/meta").json()["consent_version"]
    code = client.post(f"/api/v1/children/{cid}/pairing", json={"password": PARENT_PW, "consent_accepted": True,
                                                                "consent_version": ver}).json()["code"]
    tok = client.post("/api/v1/enroll", json={"code": code, "fingerprint": "fp-del-1234"}).json()["access_token"]
    assert client.post(f"/api/v1/children/{cid}/delete", json={"password": PARENT_PW, "confirm_name": "Sai"}).status_code == 400
    assert client.post(f"/api/v1/children/{cid}/delete", json={"password": "sai-mat-khau-9", "confirm_name": "Bé Mây"}).status_code == 403
    assert client.post(f"/api/v1/children/{cid}/delete", json={"password": PARENT_PW, "confirm_name": "Bé Mây"}).status_code == 200
    assert client.get(f"/api/v1/children/{cid}").status_code == 404
    assert client.get("/api/v1/device/policy", headers={"Authorization": f"Bearer {tok}"}).status_code == 401
    with new_session() as db:
        assert db.query(Policy).filter(Policy.child_id == cid).count() == 0
        assert db.query(Consent).filter(Consent.child_id == cid).count() == 0
        assert db.query(Device).filter(Device.child_id == cid).count() == 0
    assert any(i["action"] == "child.deleted" for i in client.get("/api/v1/audit").json()["items"])
