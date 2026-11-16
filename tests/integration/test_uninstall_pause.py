"""F4.5 gỡ cài đặt hợp pháp (mật khẩu phụ huynh, trực tuyến và ngoại tuyến) và F4.6 tạm nghỉ của phụ huynh."""
from __future__ import annotations

import pytest

from tests.conftest import PARENT_PW, LiveServer
from tests.integration.helpers import ParentClient, make_agent, wait_until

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


def test_uninstall_requires_parent_password_online(paired, monkeypatch):
    from ogk_agent.__main__ import cmd_uninstall
    parent, cid, agent = paired
    monkeypatch.setattr("getpass.getpass", lambda prompt="": "sai-mat-khau-123")
    assert cmd_uninstall(agent) == 2
    assert agent.paired  # vẫn còn ghép đôi
    monkeypatch.setattr("getpass.getpass", lambda prompt="": PARENT_PW)
    assert cmd_uninstall(agent) == 0
    actions = [i["action"] for i in parent.c.get("/audit").json()["items"]]
    assert "device.uninstalled" in actions and "incident.uninstall_denied" in actions
    devices = parent.c.get("/children").json()["items"][0]["devices"]
    assert devices == []  # thiết bị đã bị thu hồi


def test_uninstall_offline_uses_local_argon2_verifier(make_settings, certs_dir, tmp_path, monkeypatch):
    from ogk_agent.__main__ import cmd_uninstall
    srv = LiveServer(make_settings("un"), certs_dir).start()
    parent = ParentClient(srv.url, certs_dir / "ca.crt")
    parent.register()
    cid = parent.create_child("Na")
    agent = make_agent(srv.url, tmp_path / "a", (certs_dir / "server_pin.txt").read_text().strip())
    try:
        agent.pair(parent.pairing_code(cid))
        assert agent.store.get("uninstall_verifier").startswith("$argon2id$")  # chỉ bản băm, không phải mật khẩu
        srv.stop()  # ngoại tuyến
        monkeypatch.setattr("getpass.getpass", lambda prompt="": "doan-mo-123456")
        assert cmd_uninstall(agent) == 2
        monkeypatch.setattr("getpass.getpass", lambda prompt="": PARENT_PW)
        assert cmd_uninstall(agent) == 0
        assert any(i["type"] == "uninstall" for i in agent.store.get("pending_incidents", []))
    finally:
        agent.shutdown()
        parent.close()


def test_parent_pause_reaches_agent(paired):
    parent, cid, agent = paired
    agent.ws.start()
    wait_until(lambda: agent.ws.connected, 10)
    assert parent.c.post("/settings/pause", json={"password": "sai-mat-khau-0", "minutes": 120}).status_code == 403
    r = parent.c.post("/settings/pause", json={"password": PARENT_PW, "minutes": 120})
    assert r.status_code == 200 and r.json()["pause_until"]
    wait_until(lambda: agent.is_paused(), 10)
    agent.enforcer.lock_now()
    assert agent.tick().state == "paused"                        # tạm nghỉ thắng cả khóa thủ công
    assert agent.matcher.decide("www.facebook.com").action == "allow"
    assert agent.status_dict()["pause_until"] is not None         # Tray hiện "tạm tắt đến HH:MM"
    # Trẻ thấy việc tạm nghỉ trong nhật ký của mình (NT5)
    assert any(i["action"] == "pause.start" for i in parent.c.get("/audit", params={"child_id": cid}).json()["items"])
    parent.c.post("/settings/pause", json={"password": PARENT_PW, "minutes": 0})
    wait_until(lambda: not agent.is_paused(), 10)
    assert agent.tick().state == "locked"
