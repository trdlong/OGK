"""Kịch bản tích hợp 6 — "Xóa toàn bộ dữ liệu của con tôi" xóa ĐỒNG THỜI trên server và trong cache agent (F3.4),
kèm kiểm tra báo cáo dùng chung cho phụ huynh/trẻ (NT5) và xuất PDF/CSV (F3.6)."""
from __future__ import annotations

import pytest

from tests.conftest import PARENT_PW
from tests.integration.helpers import ParentClient, make_agent, wait_until

pytestmark = pytest.mark.integration


def _count(model, **filters) -> int:
    from server.app.db import new_session
    with new_session() as db:
        q = db.query(model)
        for k, v in filters.items():
            q = q.filter(getattr(model, k) == v)
        return q.count()


def test_6_wipe_server_and_agent(live_server, certs_dir, tmp_path):
    from server.app.models import ChildRequest, DailyUsage, Device, Event

    parent = ParentClient(live_server.url, certs_dir / "ca.crt")
    parent.register()
    cid = parent.create_child("Na")
    pin = (certs_dir / "server_pin.txt").read_text().strip()
    agent = make_agent(live_server.url, tmp_path / "agent", pin, certs_dir / "ca.crt")
    try:
        agent.pair(parent.pairing_code(cid))
        for i in range(3):
            agent.recorder.record("app_stop", f"app{i}.exe", 120)
        agent.request_more_time(15, "Em làm dở bài")
        assert agent.sync.sync_once()
        assert _count(Event, child_id=cid) >= 3 and _count(DailyUsage, child_id=cid) == 1
        assert _count(ChildRequest, child_id=cid) == 1
        # Dữ liệu chưa gửi vẫn còn trong cache agent
        agent.recorder.record("app_stop", "chua-gui.exe", 30)
        assert agent.store.queue_size() == 1

        # Sai cụm xác nhận hoặc sai mật khẩu → từ chối
        assert parent.c.post(f"/children/{cid}/wipe", json={"password": PARENT_PW, "confirm_text": "xoa"}).status_code == 400
        assert parent.c.post(f"/children/{cid}/wipe", json={"password": "sai-mat-khau-1", "confirm_text": "XOA DU LIEU"}).status_code == 403

        # Máy trẻ đang "tắt" (chưa kết nối WS) → server xóa xong, thiết bị ở trạng thái chờ xác nhận
        r = parent.c.post(f"/children/{cid}/wipe", json={"password": PARENT_PW, "confirm_text": "XOA DU LIEU"})
        assert r.status_code == 200, r.text
        assert _count(Event, child_id=cid) == 0 and _count(DailyUsage, child_id=cid) == 0
        assert _count(ChildRequest, child_id=cid) == 0
        status = parent.c.get(f"/children/{cid}/wipe-status").json()
        assert [d["id"] for d in status["pending_devices"]] == [agent.store.get("device_id")]

        # Máy trẻ bật lại → nhận lệnh wipe qua WebSocket → xóa cache → xác nhận
        agent.ws.start()
        wait_until(lambda: agent.store.queue_size() == 0, 10)
        assert agent.store.get("requests_cache", []) == []  # yêu cầu cũ trong cache cũng bị xóa
        wait_until(lambda: parent.c.get(f"/children/{cid}/wipe-status").json()["pending_devices"] == [], 10)
        assert _count(Device, child_id=cid) == 1  # thiết bị và chính sách vẫn giữ để máy tiếp tục được bảo vệ
        # Nhật ký kiểm toán ghi lại việc xóa (không chứa dữ liệu của trẻ)
        assert any(i["action"] == "data.wipe" for i in parent.c.get("/audit").json()["items"])
    finally:
        agent.shutdown()
        parent.close()


def test_reports_shared_csv_pdf(client):
    from tests.conftest import register
    register(client, "rep@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Bé Ngọc Ánh"}).json()["id"]
    meta = client.get("/api/v1/meta").json()
    code = client.post(f"/api/v1/children/{cid}/pairing", json={"password": PARENT_PW, "consent_accepted": True,
                                                                "consent_version": meta["consent_version"]}).json()["code"]
    tok = client.post("/api/v1/enroll", json={"code": code, "fingerprint": "fp-report-1"}).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    import time
    client.post("/api/v1/device/events", headers=h, json={"events": [
        {"idem_key": "rep-0001", "ts": time.time(), "type": "app_stop", "subject": "scratch.exe", "duration_sec": 600},
        {"idem_key": "rep-0002", "ts": time.time(), "type": "domain_query", "subject": "olm.vn", "duration_sec": 300},
        {"idem_key": "rep-0003", "ts": time.time(), "type": "blocked_domain", "subject": "tiktok.com"},
        # Windows/Edge tự chạy ngầm, thời lượng dài hơn hẳn: không được chiếm bảng xếp hạng của trẻ
        {"idem_key": "rep-0004", "ts": time.time(), "type": "app_stop", "subject": "WidgetBoard.exe", "duration_sec": 3600},
        {"idem_key": "rep-0005", "ts": time.time(), "type": "domain_query", "subject": "mshome.net", "duration_sec": 3600},
        {"idem_key": "rep-0006", "ts": time.time(), "type": "blocked_domain", "subject": "msn.com"},
    ]})
    client.post("/api/v1/device/heartbeat", headers=h, json={"policy_version": 1, "state": "active", "used_today_sec": 1500,
                                                              "remaining_sec": 3900, "day": time.strftime("%Y-%m-%d")})
    rep = client.get(f"/api/v1/children/{cid}/report").json()
    assert [(a["subject"], a["minutes"]) for a in rep["top_apps"]] == [("scratch.exe", 10)]
    assert [d["subject"] for d in rep["top_domains"]] == ["olm.vn"]
    assert rep["blocked"]["domains"] == 2  # bố mẹ chủ động chặn thì vẫn đếm, kể cả tên miền nền
    # Trẻ xem CÙNG bộ báo cáo (NT5)
    code2 = client.post("/api/v1/device/child-login-code", headers=h).json()["code"]
    from fastapi.testclient import TestClient
    with TestClient(client.app, base_url="https://testserver") as kid:
        kid.post("/api/v1/child/login", json={"code": code2})
        kid_rep = kid.get("/api/v1/child/report").json()
    assert kid_rep["top_domains"] == rep["top_domains"]
    assert kid_rep["top_apps"] == rep["top_apps"] and kid_rep["blocked"] == rep["blocked"]
    # CSV: UTF-8 có BOM, đúng tiếng Việt
    csv_bytes = client.get(f"/api/v1/children/{cid}/report.csv").content
    assert csv_bytes.startswith(b"\xef\xbb\xbf")
    text = csv_bytes.decode("utf-8-sig")
    assert "Bé Ngọc Ánh" in text and "scratch.exe" in text
    # PDF: hợp lệ và nhúng phông Be Vietnam Pro
    pdf = client.get(f"/api/v1/children/{cid}/report.pdf").content
    assert pdf.startswith(b"%PDF") and b"BeVietnamPro" in pdf
