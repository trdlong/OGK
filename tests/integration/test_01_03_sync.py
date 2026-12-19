"""Kịch bản tích hợp 1, 2, 3 (P1, P2, P3, F4.2) với server TLS thật và agent thật.

1. Ghép đôi → nhận chính sách đã ký → heartbeat.
2. Đổi chính sách trên server → agent áp dụng trong 60 giây (thực tế qua WebSocket gần như tức thì).
3. Lệnh khẩn (khóa ngay, cộng 15 phút) qua WebSocket dưới 5 giây.
"""
from __future__ import annotations

import json
import time

import pytest

from tests.integration.helpers import ParentClient, make_agent, wait_until

pytestmark = pytest.mark.integration


@pytest.fixture
def setup(live_server, certs_dir, tmp_path):
    parent = ParentClient(live_server.url, certs_dir / "ca.crt")
    parent.register()
    cid = parent.create_child("Na")
    pin = (certs_dir / "server_pin.txt").read_text().strip()
    agent = make_agent(live_server.url, tmp_path / "agent", pin, certs_dir / "ca.crt")
    yield parent, cid, agent
    agent.shutdown()
    parent.close()


def test_1_pair_policy_heartbeat(setup):
    parent, cid, agent = setup
    assert not agent.paired
    agent.pair(parent.pairing_code(cid))
    assert agent.paired
    assert agent.policy.version >= 1
    assert agent.policy.body["child_id"] == cid
    assert "tongdai111.vn" in agent.policy.safe_domains()  # NT6 nằm trong chính sách đã ký
    assert agent.sync.sync_once()  # heartbeat thành công
    devices = parent.get_policy(cid)["devices"]
    assert len(devices) == 1 and devices[0]["policy_version_ack"] == agent.policy.version
    # Bản ghi đồng ý (P1, Luật 91/2025/QH15 Điều 24) đã được ghi vào nhật ký
    audit = parent.c.get("/audit", params={"action": "consent"}).json()["items"]
    assert audit and audit[0]["action"] == "consent.given"


def test_2_policy_change_applied_within_60s(setup):
    parent, cid, agent = setup
    agent.pair(parent.pairing_code(cid))
    agent.sync.start()
    agent.ws.start()
    wait_until(lambda: agent.ws.connected, 10)
    settings = parent.get_policy(cid)["settings"]
    settings["quota"] = {"weekday_min": 3, "weekend_min": 3}
    t0 = time.monotonic()
    new_ver = parent.put_policy(cid, settings)["version"]
    waited = wait_until(lambda: agent.policy.version == new_ver, 60)
    assert agent.policy.body["quota"]["weekday_min"] == 3
    print(f"Độ trễ áp chính sách: {time.monotonic() - t0:.3f} giây")
    assert waited < 60
    # Dashboard thấy thiết bị đã xác nhận phiên bản mới (heartbeat được kích ngay sau khi áp)
    wait_until(lambda: parent.get_policy(cid)["devices"][0]["policy_version_ack"] == new_ver, 15)


def test_3_emergency_commands_under_5s(setup):
    parent, cid, agent = setup
    agent.pair(parent.pairing_code(cid))
    agent.ws.start()
    wait_until(lambda: agent.ws.connected, 10)
    t0 = time.monotonic()
    parent.command(cid, "lock")
    wait_until(lambda: agent.enforcer.manual_lock, 5)
    lat_lock = time.monotonic() - t0
    assert agent.tick().state == "locked"

    bonus_before = agent.timekeeper.bonus_sec
    t0 = time.monotonic()
    parent.command(cid, "add_time", 15)
    wait_until(lambda: agent.timekeeper.bonus_sec == bonus_before + 900, 5)
    lat_add = time.monotonic() - t0
    assert agent.tick().state == "active"  # cộng giờ cũng gỡ khóa thủ công

    t0 = time.monotonic()
    parent.command(cid, "lock")
    wait_until(lambda: agent.enforcer.manual_lock, 5)
    parent.command(cid, "unlock")
    wait_until(lambda: not agent.enforcer.manual_lock, 5)
    print(f"Độ trễ lệnh khẩn: khóa {lat_lock:.3f}s, cộng giờ {lat_add:.3f}s")
    assert lat_lock < 5 and lat_add < 5
    # Lệnh đã được xác nhận (ack) trên server
    from server.app.db import new_session
    from server.app.models import Command
    with new_session() as db:
        wait_until(lambda: all(c.status == "acked" for c in db.query(Command).all()) or db.expire_all(), 5)


def test_3b_command_still_arrives_via_heartbeat_without_ws(setup):
    """Mất WebSocket: lệnh vẫn đến qua heartbeat (đường dự phòng P3)."""
    parent, cid, agent = setup
    agent.pair(parent.pairing_code(cid))
    parent.command(cid, "lock")
    assert not agent.enforcer.manual_lock
    assert agent.sync.sync_once()
    assert agent.enforcer.manual_lock
    # Lệnh trùng (đến lại qua kênh khác) chỉ thực hiện một lần
    agent.enforcer.manual_lock = False
    assert agent.handle_command({"id": min(agent._processed_cmds), "type": "lock", "payload": {}})
    assert not agent.enforcer.manual_lock


def test_policy_with_tampered_signature_rejected(setup):
    parent, cid, agent = setup
    agent.pair(parent.pairing_code(cid))
    env = agent.api.get_policy()
    env["body"]["quota"]["weekday_min"] = 999
    old = agent.policy.body["quota"]["weekday_min"]
    assert agent.apply_envelope(env) is False
    assert agent.policy.body["quota"]["weekday_min"] == old
    assert any(i["type"] == "policy_rejected" for i in agent.store.get("pending_incidents", []))
    # Sự cố được gửi lên server và ghi vào nhật ký kiểm toán (không vào bảng events)
    assert agent.sync.sync_once()
    items = parent.c.get("/audit", params={"action": "incident"}).json()["items"]
    assert any(i["action"] == "incident.policy_rejected" for i in items)
    assert json.loads(json.dumps(items))  # dữ liệu tuần tự hóa được
