"""Chặng C — CÓ THÌ TỐT: F1.7 nhiệm vụ thưởng giờ (đủ luồng giao → báo xong → duyệt → cộng phút trên máy trẻ),
F3.7 nhắc nghỉ mắt 20-20-20 (bật/tắt bằng chính sách)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.integration.helpers import ParentClient, make_agent, wait_until

pytestmark = pytest.mark.integration


@pytest.fixture
def paired(live_server, certs_dir, tmp_path):
    parent = ParentClient(live_server.url, certs_dir / "ca.crt")
    parent.register()
    cid = parent.create_child("Na")
    agent = make_agent(live_server.url, tmp_path / "agent", (certs_dir / "server_pin.txt").read_text().strip())
    agent.pair(parent.pairing_code(cid))
    yield parent, cid, agent, live_server
    agent.shutdown()
    parent.close()


def test_f17_task_reward_full_flow(paired, certs_dir):
    import httpx
    parent, cid, agent, srv = paired
    t = parent.c.post(f"/children/{cid}/tasks", json={"title": "Dọn bàn học", "reward_minutes": 20}).json()
    assert t["status"] == "assigned"
    # Phụ huynh không duyệt được khi trẻ chưa báo xong
    assert parent.c.post(f"/tasks/{t['id']}/decision", json={"approve": True}).status_code == 409
    # Trẻ đăng nhập trang của mình bằng mã do agent xin, báo đã làm xong
    code = agent.api.child_login_code()["code"]
    kid = httpx.Client(base_url=srv.url + "/api/v1", verify=str(certs_dir / "ca.crt"))
    r = kid.post("/child/login", json={"code": code})
    kid.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    tasks = kid.get("/child/tasks").json()["items"]
    assert tasks[0]["title"] == "Dọn bàn học"
    assert kid.post(f"/child/tasks/{t['id']}/report").json()["status"] == "reported"
    assert kid.post(f"/child/tasks/{t['id']}/report").status_code == 409   # không báo hai lần
    kid.close()
    # Phụ huynh duyệt → máy trẻ được cộng 20 phút trong ngày
    agent.ws.start()
    wait_until(lambda: agent.ws.connected, 10)
    bonus = agent.timekeeper.bonus_sec
    assert parent.c.post(f"/tasks/{t['id']}/decision", json={"approve": True}).json()["status"] == "approved"
    wait_until(lambda: agent.timekeeper.bonus_sec == bonus + 20 * 60, 5)
    wait_until(lambda: any(n["title"] == "Thêm giờ" for n in agent.notifications), 5)
    assert any(i["action"] == "task.approved" for i in parent.c.get("/audit").json()["items"])


def test_f37_eye_break_reminder_and_toggle(paired):
    parent, cid, agent, _ = paired
    agent.tray["last_beat"] = agent.mono()
    agent.tray["icon_visible"] = True
    agent.status = agent.tick()
    agent.timekeeper.continuous_active_sec = 20 * 60          # đã dùng liên tục 20 phút
    agent.tick()
    notes = [n for n in agent.notifications if n["kind"] == "eye_break"]
    assert len(notes) == 1 and "20 giây" in notes[0]["message"]
    assert agent.timekeeper.continuous_active_sec < 60          # đếm lại từ đầu sau khi nhắc
    # Tắt trong chính sách → không nhắc nữa
    s = parent.get_policy(cid)["settings"]
    s["eye_break"] = {"enabled": False, "interval_min": 20}
    parent.put_policy(cid, s)
    assert agent.sync.sync_once()
    agent.timekeeper.continuous_active_sec = 25 * 60
    agent.tick()
    assert len([n for n in agent.notifications if n["kind"] == "eye_break"]) == 1
    # Không thao tác (nhàn rỗi) thì bộ đếm liên tục về 0
    agent.timekeeper.continuous_active_sec = 10 * 60
    agent.timekeeper.tick(agent.mono() + 1, active=False)
    assert agent.timekeeper.continuous_active_sec == 0
    TestClient  # noqa: B018  (giữ import cho người đọc: test dùng HTTPS thật thay cho TestClient)
