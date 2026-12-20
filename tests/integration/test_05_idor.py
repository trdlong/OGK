"""Kịch bản tích hợp 5 — IDOR giữa hai phụ huynh (F5.6).

Phụ huynh B không đọc/sửa được dữ liệu của phụ huynh A dù biết ID; mọi trường hợp trả 404.
Vai trò child-view chỉ đọc dữ liệu của chính mình.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.conftest import PARENT_PW, register

pytestmark = pytest.mark.integration


def _pair(client, cid: int) -> str:
    meta = client.get("/api/v1/meta").json()
    return client.post(f"/api/v1/children/{cid}/pairing",
                       json={"password": PARENT_PW, "consent_accepted": True,
                             "consent_version": meta["consent_version"]}).json()["code"]


def test_parent_b_cannot_access_parent_a(app):
    with TestClient(app, base_url="https://testserver") as a, TestClient(app, base_url="https://testserver") as b:
        register(a, "a@example.com", name="Mẹ A")
        register(b, "b@example.com", name="Bố B")
        cid = a.post("/api/v1/children", json={"display_name": "Con của A"}).json()["id"]
        enr = a.post("/api/v1/enroll", json={"code": _pair(a, cid), "fingerprint": "fp-a-123456"}).json()
        dev_id = enr["device_id"]
        a.post(f"/api/v1/children/{cid}/tasks", json={"title": "Đọc sách", "reward_minutes": 10})
        h = {"Authorization": f"Bearer {enr['access_token']}"}
        req_id = a.post("/api/v1/device/requests", json={"kind": "more_time", "minutes": 15}, headers=h).json()["id"]

        # B đọc
        assert b.get(f"/api/v1/children/{cid}").status_code == 404
        assert b.get(f"/api/v1/children/{cid}/policy").status_code == 404
        assert b.get(f"/api/v1/children/{cid}/report").status_code == 404
        assert b.get(f"/api/v1/children/{cid}/report.csv").status_code == 404
        assert b.get(f"/api/v1/children/{cid}/tasks").status_code == 404
        assert b.get("/api/v1/children").json()["items"] == []
        assert b.get("/api/v1/requests").json()["items"] == []
        assert all(r["child_id"] != cid for r in b.get("/api/v1/audit").json()["items"])
        # B sửa / ra lệnh
        pol = a.get(f"/api/v1/children/{cid}/policy").json()["settings"]
        assert b.put(f"/api/v1/children/{cid}/policy", json=pol).status_code == 404
        assert b.patch(f"/api/v1/children/{cid}", json={"display_name": "X"}).status_code == 404
        assert b.post(f"/api/v1/children/{cid}/commands", json={"type": "lock"}).status_code == 404
        assert b.post(f"/api/v1/requests/{req_id}/decision",
                      json={"approve": True, "message": "ok"}).status_code == 404
        assert b.delete(f"/api/v1/devices/{dev_id}").status_code == 404
        assert b.post(f"/api/v1/children/{cid}/wipe",
                      json={"password": PARENT_PW, "confirm_text": "XOA DU LIEU"}).status_code == 404
        # A vẫn làm được bình thường
        assert a.get(f"/api/v1/children/{cid}").status_code == 200


def test_child_view_reads_only_own_data(app):
    with TestClient(app, base_url="https://testserver") as p, TestClient(app, base_url="https://testserver") as kid:
        register(p, "p@example.com")
        c1 = p.post("/api/v1/children", json={"display_name": "Anh"}).json()["id"]
        c2 = p.post("/api/v1/children", json={"display_name": "Em"}).json()["id"]
        enr = p.post("/api/v1/enroll", json={"code": _pair(p, c1), "fingerprint": "fp-c1-12345"}).json()
        h = {"Authorization": f"Bearer {enr['access_token']}"}
        code = kid.post("/api/v1/device/child-login-code", headers=h).json()["code"]
        r = kid.post("/api/v1/child/login", json={"code": code})
        assert r.status_code == 200
        kid.headers["X-CSRF-Token"] = r.json()["csrf_token"]
        me = kid.get("/api/v1/child/me").json()
        assert me["display_name"] == "Anh"
        # "Hôm nay em còn": lấy số máy của trẻ vừa báo (đã gồm giờ bố mẹ cho thêm) — cùng con số trên Tray
        hb = {"policy_version": 0, "state": "active", "used_today_sec": 600, "remaining_sec": 5400,
              "day": "2026-11-22"}
        assert kid.post("/api/v1/device/heartbeat", headers=h, json=hb).status_code == 200
        t = kid.get("/api/v1/child/me").json()["time"]
        assert t["from_device"] is True and t["remaining_min"] == 90 and t["quota_min"] > 0
        # child-view không gọi được API của phụ huynh
        assert kid.get(f"/api/v1/children/{c2}").status_code == 403
        assert kid.get("/api/v1/children").status_code == 403
        # mã đăng nhập chỉ dùng được một lần
        assert kid.post("/api/v1/child/login", json={"code": code}).status_code == 401


def test_child_page_in_same_browser_does_not_log_parent_out(app):
    """Demo một máy: mở trang của trẻ trong cùng trình duyệt với dashboard. Hai vai trò dùng hai cookie riêng,
    phụ huynh vẫn dùng được dashboard (trước đây cookie trẻ đè lên → "Chức năng này dành cho phụ huynh")."""
    with TestClient(app, base_url="https://testserver") as browser:
        parent_csrf = register(browser, "same@example.com")
        cid = browser.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
        enr = browser.post("/api/v1/enroll", json={"code": _pair(browser, cid), "fingerprint": "fp-same-1234"}).json()
        h = {"Authorization": f"Bearer {enr['access_token']}"}
        code = browser.post("/api/v1/device/child-login-code", headers=h).json()["code"]
        r = browser.post("/api/v1/child/login", json={"code": code})
        assert r.status_code == 200
        set_cookie = r.headers["set-cookie"].lower()  # cookie của trẻ cũng HttpOnly, Secure, SameSite=Lax
        assert set_cookie.startswith("ogk_child_session=") and "httponly" in set_cookie and "secure" in set_cookie \
            and "samesite=lax" in set_cookie
        child_csrf = r.json()["csrf_token"]
        assert browser.cookies.get("ogk_session") and browser.cookies.get("ogk_child_session")
        # Trang của trẻ chạy với phiên trẻ
        assert browser.get("/api/v1/child/me").json()["display_name"] == "Na"
        # Dashboard phụ huynh vẫn chạy với phiên phụ huynh, kể cả thao tác ghi (CSRF của phiên phụ huynh)
        assert browser.get("/api/v1/children").status_code == 200
        assert browser.get("/api/v1/auth/me").json()["role"] == "parent"
        r = browser.post("/api/v1/children", json={"display_name": "Bin"}, headers={"X-CSRF-Token": parent_csrf})
        assert r.status_code in (200, 201)
        # CSRF của phiên này không dùng được cho phiên kia
        assert browser.post("/api/v1/children", json={"display_name": "X"},
                            headers={"X-CSRF-Token": child_csrf}).status_code == 403
        # Trẻ đăng xuất/hết phiên không ảnh hưởng phụ huynh và ngược lại
        browser.cookies.delete("ogk_child_session")
        assert browser.get("/api/v1/children").status_code == 200
