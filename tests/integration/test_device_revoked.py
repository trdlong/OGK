"""F5.4: bố mẹ gỡ thiết bị trên dashboard → agent quay về "chưa ghép đôi" (không kẹt thử lại mãi với token đã bị
thu hồi), bỏ khóa, xóa token/khóa công khai/hàng đợi, rồi ghép đôi lại được bằng mã mới."""
from __future__ import annotations

import pytest

from tests.integration.helpers import ParentClient, make_agent

pytestmark = pytest.mark.integration


def test_removed_device_returns_to_unpaired_and_can_repair(live_server, certs_dir, tmp_path):
    parent = ParentClient(live_server.url, certs_dir / "ca.crt")
    parent.register()
    cid = parent.create_child("Na")
    agent = make_agent(live_server.url, tmp_path / "agent", (certs_dir / "server_pin.txt").read_text().strip())
    try:
        agent.pair(parent.pairing_code(cid))
        assert agent.sync.sync_once()
        parent.command(cid, "lock")
        assert agent.sync.sync_once()
        assert agent.tick().state == "locked"
        agent.recorder.record("override_granted", "test")  # một sự kiện còn nằm trong hàng đợi
        agent.timekeeper.used_sec, agent.timekeeper.group_used = 720.0, {"games": 300.0}  # hồ sơ này đã dùng 12 phút
        agent.timekeeper.add_bonus(900)

        device_id = agent.store.get("device_id")
        assert parent.c.delete(f"/devices/{device_id}").status_code == 200
        # Access token cũ bị từ chối → refresh cũng bị 401 → agent nhận ra đã bị gỡ
        assert agent.sync.sync_once() is False
        assert not agent.paired and not agent.api.paired
        assert agent.tick().state == "unpaired"  # không còn khóa máy
        for key in ("device_id", "child_id", "policy_pubkey", "policy_envelope", "uninstall_verifier"):
            assert agent.store.get(key) is None, key
        assert agent.store.queue_size() == 0
        # Số phút đã dùng thuộc hồ sơ vừa gỡ, không để lại trên máy
        assert agent.timekeeper.used_sec == 0
        assert agent.store.load_usage(agent.timekeeper.day) == {"used_sec": 0.0, "groups": {}, "bonus_sec": 0.0}
        assert any(n["title"] == "Đã ngắt kết nối với bố mẹ" for n in agent.notifications)
        agent.on_revoked("lần hai")  # heartbeat và WebSocket cùng phát hiện: lần sau không làm gì
        # Chưa ghép đôi: xin thêm giờ bị báo lỗi ngay (Tray hiện cho trẻ), không âm thầm xếp hàng gửi mãi
        res = agent.request_more_time(15, "Em đang làm dở bài tập")
        assert res["ok"] is False and not agent.store.get("pending_requests")

        # Ghép đôi lại bằng mã mới: giờ dùng máy tính từ 0, kể cả khi máy còn bộ đếm cũ do bản trước để lại
        agent.timekeeper.used_sec = 720.0
        agent.pair(parent.pairing_code(cid))
        assert agent.paired and agent.sync.sync_once()
        assert agent.timekeeper.used_sec < 60
        assert parent.c.get(f"/children/{cid}").json()["used_today_min"] == 0
        assert agent.store.get("device_id") != device_id
    finally:
        agent.shutdown()
        parent.close()
