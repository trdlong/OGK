"""Kiểm thử mảng Thời gian thực, API cục bộ (Local IPC) và luồng yêu cầu của trẻ (P3, NT3, F5.7, F5.9)."""
from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request

from ogk_agent.ipc.local_api import LocalApiServer
from ogk_agent.sync.api_client import DeviceRevoked
from ogk_agent.sync.ws_client import WsClient
from tests.conftest import PARENT_PW, free_port, register


class _DummyRuntime:
    def __init__(self):
        self.paired = True
        self.beats = 0
        self.more_time_calls = []
        self.wrong_block_calls = []

    def status_dict(self, after: int = 0):
        return {"state": "active", "paired": self.paired, "after": after}

    def list_requests(self):
        return []

    def tray_beat(self, data: dict):
        self.beats += 1

    def request_more_time(self, minutes: int, reason: str):
        self.more_time_calls.append((minutes, reason))
        return {"ok": True, "minutes": minutes}

    def report_wrong_block(self, domain: str, reason: str):
        self.wrong_block_calls.append((domain, reason))
        return {"ok": True, "domain": domain}

    def child_web_url(self):
        return "https://localhost:8443/#/child/login?code=test"

    def pair(self, code: str):
        self.paired = True


def _http_call(port: int, method: str, path: str, token: str | None = None, body: dict | None = None):
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["X-OGK-Token"] = token
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def test_local_api_rejects_bad_token_and_rate_limits_requests(tmp_path):
    rt = _DummyRuntime()
    port = free_port()
    srv = LocalApiServer(rt, port, tmp_path, rate_limit=3, rate_window=60.0)
    srv.start()
    try:
        info = json.loads((tmp_path / "ipc" / "tray_token").read_text(encoding="utf-8"))
        token = info["token"]
        assert info["port"] == port

        # Sai hoặc thiếu X-OGK-Token → 401
        code, _ = _http_call(port, "GET", "/status", token=None)
        assert code == 401
        code, _ = _http_call(port, "GET", "/status", token="sai-token")
        assert code == 401

        # /status và /tray/beat KHÔNG bị giới hạn tần suất (đảm bảo F5.9 không bị gián đoạn)
        for _ in range(6):
            c1, _ = _http_call(port, "GET", "/status", token=token)
            c2, _ = _http_call(port, "POST", "/tray/beat", token=token, body={"icon_visible": True})
            assert c1 == 200 and c2 == 200
        assert rt.beats == 6

        # /requests/more-time: 3 lần đầu thành công, lần thứ 4 → 429
        for i in range(3):
            code, res = _http_call(port, "POST", "/requests/more-time", token=token,
                                   body={"minutes": 15, "reason": f"Ly do {i}"})
            assert code == 200 and res["ok"] is True
        code, res = _http_call(port, "POST", "/requests/more-time", token=token,
                               body={"minutes": 15, "reason": "Spam"})
        assert code == 429
        assert "nhanh" in res["detail"]

        # /requests/wrong-block dùng bộ đếm riêng và cũng chặn khi vượt ngưỡng
        for i in range(3):
            code, _ = _http_call(port, "POST", "/requests/wrong-block", token=token,
                                 body={"domain": "olm.vn", "reason": f"Hoc {i}"})
            assert code == 200
        code, _ = _http_call(port, "POST", "/requests/wrong-block", token=token,
                             body={"domain": "olm.vn", "reason": "Spam"})
        assert code == 429
    finally:
        srv.stop()


def test_local_api_validates_more_time_minutes(tmp_path):
    rt = _DummyRuntime()
    port = free_port()
    srv = LocalApiServer(rt, port, tmp_path)
    srv.start()
    try:
        token = srv.token
        code_ok, _ = _http_call(port, "POST", "/requests/more-time", token=token, body={"minutes": 30, "reason": "On tap"})
        assert code_ok == 200
        code_bad, res = _http_call(port, "POST", "/requests/more-time", token=token, body={"minutes": 90, "reason": "Qua muc"})
        assert code_bad == 400
        assert "15" in res["detail"] and "30" in res["detail"]
    finally:
        srv.stop()


def test_ws_client_reconnects_quickly_after_4401_refresh():
    events: list[str] = []
    done = threading.Event()

    class _FakeApi:
        def __init__(self):
            self.refreshes = 0

        def access_token(self):
            return "tok"

        def refresh(self):
            self.refreshes += 1
            events.append(f"refresh:{self.refreshes}")
            if self.refreshes >= 2:
                raise DeviceRevoked(401, "Thiết bị đã bị gỡ")

    class _FakeHandler:
        def on_revoked(self, detail: str):
            events.append(f"revoked:{detail}")
            done.set()

    api = _FakeApi()
    handler = _FakeHandler()
    ws = WsClient(api, handler, max_backoff=10.0)
    attempts = {"n": 0}

    def fake_session():
        attempts["n"] += 1
        events.append(f"session:{attempts['n']}")
        if attempts["n"] <= 2:
            raise RuntimeError("received 4401 (private use)")
        ws.stop()

    ws._session = fake_session  # type: ignore[method-assign]
    t0 = time.monotonic()
    ws.start()
    assert done.wait(3.0), f"Không nhận sự kiện thu hồi kịp thời: {events}"
    ws.stop()
    ws.join(timeout=3.0)
    elapsed = time.monotonic() - t0
    # Sau 4401 đầu tiên, refresh thành công phải nối lại nhanh (< 1 giây thay vì chờ backoff đầy đủ)
    assert events[:4] == ["session:1", "refresh:1", "session:2", "refresh:2"]
    assert any(e.startswith("revoked:") for e in events)
    assert elapsed < 1.5


def test_child_request_decision_requires_message_and_updates_status(client):
    register(client, "nt3@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Bé Minh Anh"}).json()["id"]
    meta = client.get("/api/v1/meta").json()
    code = client.post(f"/api/v1/children/{cid}/pairing", json={
        "password": PARENT_PW,
        "consent_accepted": True,
        "consent_version": meta["consent_version"],
    }).json()["code"]
    tok = client.post("/api/v1/enroll", json={"code": code, "fingerprint": "fp-nt3-1"}).json()["access_token"]
    req = client.post("/api/v1/device/requests", headers={"Authorization": f"Bearer {tok}"}, json={
        "kind": "more_time",
        "minutes": 15,
        "reason": "Em đang nộp bài tập Toán",
    })
    assert req.status_code == 201
    rid = req.json()["id"]

    # Dashboard Tổng quan đọc danh sách yêu cầu đang chờ theo status=pending
    pending = client.get("/api/v1/requests", params={"status": "pending"}).json()["items"]
    assert len(pending) == 1 and pending[0]["id"] == rid and pending[0]["child_id"] == cid

    # NT3: không được phép duyệt/từ chối mà thiếu lời nhắn phản hồi
    bad = client.post(f"/api/v1/requests/{rid}/decision", json={"approve": True, "message": "", "minutes": 15})
    assert bad.status_code == 422

    # Duyệt kèm lời nhắn → chuyển sang approved và không còn trong danh sách pending
    ok = client.post(f"/api/v1/requests/{rid}/decision", json={
        "approve": True,
        "message": "Bố đồng ý thêm 15 phút, nộp xong nghỉ nhé!",
        "minutes": 15,
    })
    assert ok.status_code == 200
    assert ok.json()["status"] == "approved"
    assert client.get("/api/v1/requests", params={"status": "pending"}).json()["items"] == []
