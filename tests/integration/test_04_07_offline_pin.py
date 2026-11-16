"""Kịch bản tích hợp 4 (ngoại tuyến → đệm → đồng bộ lại không trùng, P4/M5) và 7 (sai pin → từ chối, F5.3)."""
from __future__ import annotations

import pytest

from tests.conftest import LiveServer
from tests.integration.helpers import ParentClient, make_agent

pytestmark = pytest.mark.integration


def _count_events(child_id: int) -> int:
    from server.app.db import new_session
    from server.app.models import Event
    with new_session() as db:
        return db.query(Event).filter(Event.child_id == child_id).count()


def test_4_offline_buffer_then_sync_without_duplicates(make_settings, certs_dir, tmp_path):
    srv = LiveServer(make_settings("off"), certs_dir).start()
    parent = ParentClient(srv.url, certs_dir / "ca.crt")
    parent.register()
    cid = parent.create_child("Na")
    pin = (certs_dir / "server_pin.txt").read_text().strip()
    agent = make_agent(srv.url, tmp_path / "agent", pin)
    try:
        agent.pair(parent.pairing_code(cid))
        port = srv.port
        # --- Máy chủ ngừng (mô phỏng mất mạng / server sập) ---
        srv.stop()
        for i in range(5):
            agent.recorder.record("app_stop", f"app{i}.exe", 60)
        assert agent.store.queue_size() == 5
        assert agent.sync.sync_once() is False  # ngoại tuyến: không lỗi, chỉ giữ hàng đợi
        assert agent.store.queue_size() == 5
        # Vẫn áp chính sách cache và vẫn đếm giờ khi ngoại tuyến
        before = agent.timekeeper.used_sec
        agent.tray["last_beat"] = agent.mono()
        agent.tick()
        assert agent.paired and agent.policy.version >= 1
        assert agent.timekeeper.used_sec >= before

        # --- Có mạng trở lại (server chạy lại cùng DB, cùng cổng) ---
        srv2 = LiveServer(srv.settings, certs_dir)
        srv2.port = port
        import uvicorn
        srv2.server = uvicorn.Server(uvicorn.Config(srv2.app, host="127.0.0.1", port=port, log_level="warning",
                                                    ssl_certfile=str(certs_dir / "server.crt"),
                                                    ssl_keyfile=str(certs_dir / "server.key")))
        import threading
        srv2.thread = threading.Thread(target=srv2.server.run, daemon=True)
        srv2.start()
        try:
            batch = agent.store.peek_events(200)
            assert agent.sync.sync_once() is True
            assert agent.store.queue_size() == 0
            assert _count_events(cid) == 5
            # Mô phỏng phản hồi bị mất: gửi lại đúng lô cũ → server nhận ra trùng idem_key
            res = agent.api.post_events(batch)
            assert res["accepted"] == [] and len(res["duplicate"]) == 5
            assert _count_events(cid) == 5
        finally:
            srv2.stop()
    finally:
        agent.shutdown()
        parent.close()


def test_7_agent_rejects_mismatched_pin(live_server, certs_dir, other_certs_dir, tmp_path):
    from ogk_agent.sync.pinning import PinMismatch

    parent = ParentClient(live_server.url, certs_dir / "ca.crt")
    parent.register()
    cid = parent.create_child("Na")
    code = parent.pairing_code(cid)
    wrong_pin = (other_certs_dir / "server_pin.txt").read_text().strip()
    agent = make_agent(live_server.url, tmp_path / "agent", wrong_pin)
    try:
        with pytest.raises(PinMismatch):
            agent.pair(code)
        assert not agent.paired
        # Mã ghép đôi chưa bị tiêu hao vì agent dừng TRƯỚC khi gửi request
        right_pin = (certs_dir / "server_pin.txt").read_text().strip()
        good = make_agent(live_server.url, tmp_path / "agent2", right_pin)
        good.pair(code)
        assert good.paired
        # Sau khi ghép đôi, "đổi chứng chỉ" (pin trên agent không còn khớp) → mọi heartbeat bị từ chối
        good.api.pin = wrong_pin
        assert good.sync.sync_once() is False
        with pytest.raises(PinMismatch):
            good.api.get_policy()
        good.shutdown()
    finally:
        agent.shutdown()
        parent.close()
