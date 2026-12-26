"""Lỗi tìm thấy khi rà soát ngày 23/12/2026, mỗi bài thử tái hiện một lỗi (P3, P4, F1.4, F3.2, F4.2, NT3)."""
from __future__ import annotations

import datetime as dt

import pytest
from sqlalchemy import select

from ogk_agent.core.enforcer import Enforcer
from tests.conftest import PARENT_PW, register
from tests.integration.helpers import ParentClient, make_agent, wait_until


@pytest.fixture
def paired(live_server, certs_dir, tmp_path):
    ca = certs_dir / "ca.crt"
    parent = ParentClient(live_server.url, ca)
    parent.register()
    cid = parent.create_child()
    agent = make_agent(live_server.url, tmp_path / "agent", (certs_dir / "server_pin.txt").read_text().strip(), ca)
    agent.pair(parent.pairing_code(cid))
    yield parent, cid, agent
    agent.shutdown()
    parent.close()


@pytest.fixture
def device(client):
    """Phụ huynh + trẻ + thiết bị qua TestClient; trả (client, id trẻ, header của thiết bị)."""
    register(client)
    cid = client.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
    ver = client.get("/api/v1/meta").json()["consent_version"]
    code = client.post(f"/api/v1/children/{cid}/pairing",
                       json={"password": PARENT_PW, "consent_accepted": True, "consent_version": ver}).json()["code"]
    tok = client.post("/api/v1/enroll", json={"code": code, "fingerprint": "fp-ra-soat"}).json()["access_token"]
    return client, cid, {"Authorization": f"Bearer {tok}"}


def _beat(client, h, used=1200, remaining=4200, version=1):
    r = client.post("/api/v1/device/heartbeat", headers=h, json={
        "policy_version": version, "state": "active", "used_today_sec": used, "remaining_sec": remaining,
        "day": (dt.datetime.now(dt.UTC) + dt.timedelta(hours=7)).date().isoformat()})
    assert r.status_code == 200, r.text
    return r.json()


# ---------- máy con ----------
def test_bonus_gives_full_minutes_even_when_already_over_quota(paired):
    """Bố mẹ hạ hạn mức xuống dưới số đã dùng rồi cho thêm 15 phút: con phải có đủ 15 phút, không phải máy vẫn khóa."""
    _parent, _cid, agent = paired
    quota = agent.policy.quota_minutes(agent.local_now())  # ngày thường và cuối tuần có hạn mức khác nhau
    agent.timekeeper.used_sec = quota * 60 + 40 * 60  # đã dùng quá hạn mức 40 phút
    agent.handle_command({"id": 9001, "type": "add_time", "payload": {"minutes": 15}})
    assert agent.timekeeper.remaining_sec(quota) == pytest.approx(15 * 60, abs=2)


def test_saving_minute_is_not_charged_to_the_child(paired):
    """60 giây lưu bài không tính vào giờ dùng: bố mẹ cho 15 phút thì hai bên thấy đúng 15, không phải 16."""
    parent, cid, agent = paired
    cur = parent.get_policy(cid)["settings"]
    parent.put_policy(cid, cur | {"quota": {"weekday_min": 5, "weekend_min": 5}, "schedule": ["1" * 48] * 7})
    agent.fetch_policy()
    clock = {"t": agent.mono()}
    agent.mono = lambda: clock["t"]
    agent.timekeeper.used_sec = 5 * 60
    states = []
    for _ in range(62):
        clock["t"] += 1
        agent.tray |= {"last_beat": clock["t"], "idle_sec": 0, "session_locked": False}
        states.append(agent.tick().state)
    assert states[0] == "grace"
    assert agent.timekeeper.used_sec <= 5 * 60 + 2
    agent.handle_command({"id": 9201, "type": "add_time", "payload": {"minutes": 15}})
    assert agent.timekeeper.bonus_sec == pytest.approx(15 * 60, abs=2)


def test_warning_before_bonus_outside_schedule_ends():
    """Được cho thêm giờ khi đang ngoài khung giờ: vẫn phải nhắc trước khi khóa lại (F1.4)."""
    e, signals = Enforcer(), []
    kw = {"day": "2026-12-23", "remaining_quota": 3600, "schedule_ok": False, "secs_to_schedule_block": 0, "paused": False}
    e.on_bonus(0, 15)
    for t in range(0, 15 * 60 + 2):
        d = e.step(now=t, **kw)
        signals += [(s, t) for k, s in d.signals if k == "quota_warning"]
    assert d.state == "locked"
    assert [s for s, _ in signals] == ["10", "5", "1"]


def test_app_open_for_days_does_not_block_event_queue(paired):
    """Ứng dụng mở nhiều ngày (máy ngủ đông) từng sinh sự kiện dài hơn 24 giờ → server từ chối cả lô, mãi mãi."""
    parent, cid, agent = paired
    agent.recorder.record("app_stop", "msedge.exe", 3 * 86400)
    agent.recorder.record("app_stop", "scratch.exe", 600)
    assert agent.sync.sync_once()
    assert agent.store.queue_size() == 0
    apps = [a["subject"] for a in parent.c.get(f"/children/{cid}/report").json()["top_apps"]]
    assert "scratch.exe" in apps


def test_one_bad_event_does_not_block_the_rest(paired):
    """Một sự kiện hỏng trong hàng đợi (ví dụ bản cũ để lại) không được chặn các sự kiện sau nó."""
    parent, cid, agent = paired
    agent.store.enqueue_event({"idem_key": "hong-0001", "ts": 1.0, "type": "app_stop", "subject": "x.exe",
                               "duration_sec": 999999, "policy_id": None}, 1.0)
    for i in range(3):
        agent.recorder.record("app_stop", f"tot{i}.exe", 60)
    agent.sync.sync_once()
    assert agent.store.queue_size() == 0
    assert len(parent.c.get(f"/children/{cid}/report").json()["top_apps"]) == 3


def test_app_time_counts_only_while_child_is_using_the_pc(tmp_path):
    """Edge mở suốt đêm lúc máy ngủ: báo cáo chỉ tính lúc con thật sự dùng, không phải 10 tiếng."""
    from ogk_agent.apps.app_controller import AppController, AppRules
    exe = tmp_path / "msedge.exe"
    exe.write_bytes(b"edge")
    events, running = [], {"on": True}

    class Rec:
        def record(self, etype, subject, duration=0):
            events.append((etype, subject, duration))

    ctl = AppController(lambda: AppRules({}), Rec(), lambda a, r: None, lambda g: False, max_gap=10,
                        process_lister=lambda: [{"pid": 1, "name": "msedge.exe", "exe": str(exe)}] if running["on"] else [],
                        killer=lambda pid: None)
    for t in range(0, 61, 2):
        ctl.scan_once(t)                       # dùng thật 60 giây
    for t in range(62, 600, 2):
        ctl.scan_once(t, active=False)         # không ai đụng tới máy
    ctl.scan_once(36000)                       # máy ngủ 10 tiếng rồi thức dậy
    running["on"] = False
    ctl.scan_once(36002)
    assert events[0] == ("app_start", "msedge.exe", 0)
    assert events[-1][:2] == ("app_stop", "msedge.exe")
    assert sum(e[2] for e in events) <= 75


def test_running_app_appears_in_report_before_it_is_closed(tmp_path):
    """Con đang chơi mà chưa tắt ứng dụng: bố mẹ vẫn phải thấy trong báo cáo, không đợi tới lúc tắt."""
    from ogk_agent.apps.app_controller import AppController, AppRules
    exe = tmp_path / "game.exe"
    exe.write_bytes(b"game")
    stops = []

    class Rec:
        def record(self, etype, subject, duration=0):
            if etype == "app_stop":
                stops.append(duration)

    ctl = AppController(lambda: AppRules({}), Rec(), lambda a, r: None, lambda g: False, max_gap=10,
                        process_lister=lambda: [{"pid": 1, "name": "game.exe", "exe": str(exe)}], killer=lambda p: None)
    for t in range(0, 1801, 2):
        ctl.scan_once(t)
    assert stops and sum(stops) >= 1500
    ctl.flush_all(1802)
    assert sum(stops) == pytest.approx(1800, abs=4)  # chốt dần nhưng không đếm trùng


# ---------- máy chủ ----------
def test_wrong_block_of_an_app_unblocks_the_app(device):
    """Con báo chặn nhầm một ỨNG DỤNG: bố mẹ đồng ý thì ứng dụng phải mở được, không phải thêm "game.exe" vào danh sách web."""
    client, cid, h = device
    s = client.get(f"/api/v1/children/{cid}/policy").json()["settings"]
    s["apps"]["block"] = [{"name": "notepad.exe", "sha256": "a" * 64, "group": None, "reason": ""}]
    assert client.put(f"/api/v1/children/{cid}/policy", json=s).status_code == 200
    rid = client.post("/api/v1/device/requests", headers=h,
                      json={"kind": "wrong_block", "subject": "notepad.exe", "reason": "Em cần làm bài"}).json()["id"]
    assert client.post(f"/api/v1/requests/{rid}/decision", json={"approve": True, "message": "Ừ con"}).status_code == 200
    s = client.get(f"/api/v1/children/{cid}/policy").json()["settings"]
    assert s["apps"]["block"] == []
    assert s["web"]["allow"] == []
    assert client.put(f"/api/v1/children/{cid}/policy", json=s).status_code == 200


def test_overview_does_not_show_yesterdays_minutes_as_today(device):
    """Sáng hôm sau, máy con chưa bật: "Hôm nay đã dùng" phải là 0, không phải số của hôm qua."""
    client, cid, h = device
    _beat(client, h, used=5400, remaining=0)
    from server.app.db import new_session
    from server.app.models import DailyUsage, Device
    with new_session() as db:
        dev = db.scalar(select(Device))
        dev.last_seen -= dt.timedelta(days=1)
        row = db.scalar(select(DailyUsage))
        row.day = (dt.date.fromisoformat(row.day) - dt.timedelta(days=1)).isoformat()
        db.commit()
    child = client.get(f"/api/v1/children/{cid}").json()
    assert child["used_today_min"] == 0
    assert child["devices"][0]["used_today_sec"] == 0


def test_extra_time_raises_todays_limit_only(device):
    """Cho thêm giờ thì hạn mức HÔM NAY tăng theo (trước đây hiện "đã dùng 76 trên 45 phút"), luật các ngày giữ nguyên."""
    from server.app.db import new_session
    from server.app.models import Device
    client, cid, h = device
    def view():
        c = client.get(f"/api/v1/children/{cid}").json()
        return c["quota_today_min"], c["bonus_today_min"], c["used_today_min"]
    base = view()[0]
    ver = client.get(f"/api/v1/children/{cid}").json()["policy_version"]
    _beat(client, h, used=1200, remaining=(base - 20) * 60, version=ver)
    assert view() == (base, 0, 20)
    _beat(client, h, used=1200, remaining=(base - 20 + 15) * 60, version=ver)
    assert view() == (base + 15, 15, 20)
    # Số lẻ giây: dashboard và "Màn hình của em" cùng làm tròn xuống, không lệch nhau 1 phút
    _beat(client, h, used=1259, remaining=(base + 15) * 60 + 50 - 1259, version=ver)
    assert view() == (base + 15, 15, 20)
    assert client.get(f"/api/v1/children/{cid}/report").json()["daily"][-1]["minutes"] == 20
    # Đổi luật khác (web) khi máy chưa kịp cập nhật: phần cho thêm vẫn còn, số không nhảy về hạn mức gốc
    def save(**change):
        cur = client.get(f"/api/v1/children/{cid}/policy").json()["settings"]
        r = client.put(f"/api/v1/children/{cid}/policy", json=cur | change)
        assert r.status_code == 200, r.text
    cur_web = client.get(f"/api/v1/children/{cid}/policy").json()["settings"]["web"]
    save(web=cur_web | {"block": ["example.com"]})
    assert view() == (base + 15, 15, 20)
    # Đổi hạn mức: hôm nay tính đúng theo số mới, trước và sau khi máy con cập nhật
    save(quota={"weekday_min": 75, "weekend_min": 75})
    assert view() == (75, 0, 20)
    _beat(client, h, used=1200, remaining=55 * 60, version=ver + 2)
    assert view() == (75, 0, 20)
    with new_session() as db:
        db.scalar(select(Device)).last_seen -= dt.timedelta(days=1)
        db.commit()
    assert view() == (75, 0, 0)                 # sang ngày mới thì hết hiệu lực


def test_new_limit_for_today_replaces_extra_time(paired):
    """Đã cho thêm 30 phút rồi đặt lại hạn mức 75 phút: máy con còn đúng 75 trừ số đã dùng; đổi luật web thì giữ nguyên."""
    parent, cid, agent = paired
    agent.timekeeper.used_sec = 60 * 60
    agent.timekeeper.add_bonus(30 * 60)
    cur = parent.get_policy(cid)["settings"]
    parent.put_policy(cid, cur | {"web": cur["web"] | {"block": ["example.com"]}})
    agent.fetch_policy()
    assert agent.timekeeper.bonus_sec == 30 * 60
    parent.put_policy(cid, cur | {"quota": {"weekday_min": 75, "weekend_min": 75}})
    agent.fetch_policy()
    assert agent.timekeeper.bonus_sec == 0
    assert agent.status_dict()["remaining_sec"] == pytest.approx(15 * 60, abs=2)


def test_parent_chooses_how_to_unlock(device):
    """Hộp Mở khóa trên Tổng quan: giữ giới hạn hay mở đến hết hôm nay; con đọc nhật ký cũng phân biệt được."""
    from server.app.db import new_session
    from server.app.models import AuditLog
    from server.app.services.audit import friendly_text
    client, cid, h = device
    url = f"/api/v1/children/{cid}/commands"
    for body in ({"scope": "keep"}, {"scope": "day"}, {}):
        assert client.post(url, json={"type": "unlock"} | body).status_code == 200
    assert [c["payload"]["scope"] for c in _beat(client, h)["commands"]] == ["keep", "day", "day"]
    assert client.post(url, json={"type": "unlock", "scope": "mai"}).status_code == 422
    with new_session() as db:
        rows = db.scalars(select(AuditLog).where(AuditLog.action == "command.unlock").order_by(AuditLog.id)).all()
        texts = [friendly_text(r, "Mẹ") for r in rows]
    assert "giới hạn thời gian vẫn như thường" in texts[0] and "đến hết hôm nay" in texts[1]


def test_parent_gives_60_seconds_before_locking(paired):
    """Nút Khóa máy → "Khóa sau 60 giây": máy con đếm ngược, bố mẹ thấy ngay; khởi động lại không thoát được."""
    from server.app.db import new_session
    from server.app.models import AuditLog
    from server.app.services.audit import friendly_text
    parent, cid, agent = paired
    url = f"/children/{cid}/commands"
    cur = parent.get_policy(cid)["settings"]
    parent.put_policy(cid, cur | {"schedule": ["1" * 48] * 7})
    agent.fetch_policy()
    assert parent.c.post(url, json={"type": "lock", "delay_sec": 5}).status_code == 422
    assert parent.c.post(url, json={"type": "lock", "delay_sec": 60}).status_code == 200
    agent.sync.sync_once()
    agent.tick()
    assert agent.status.state == "grace"
    st = agent.status_dict()
    assert st["reason"] == "parent" and 50 < st["grace_left"] <= 60 and "sắp khóa" in st["state_text"]
    assert any(n["kind"] == "grace" and "khóa máy sau 60 giây" in n["message"] for n in st["notifications"])
    assert agent.store.get("enforcer")["lock_at"] is not None
    with new_session() as db:
        row = db.scalars(select(AuditLog).where(AuditLog.action == "command.lock")).one()
        assert "60 giây cho em lưu bài" in friendly_text(row, "Mẹ")
    agent.enforcer.lock_at = 0                  # hết 60 giây
    agent.tick()
    assert (agent.status.state, agent.status.reason) == ("locked", "parent")


def test_agent_applies_both_kinds_of_unlock(paired):
    _parent, _cid, agent = paired
    agent.timekeeper.used_sec = 24 * 3600       # chắc chắn đã hết giờ hôm nay
    reports = []
    agent.sync.kick = lambda: reports.append(agent.status.state)
    agent.handle_command({"id": 9101, "type": "lock", "payload": {}})
    agent.tick()
    assert reports == ["locked"]                # báo trạng thái mới cho dashboard ngay, không đợi heartbeat 60 giây
    agent.handle_command({"id": 9102, "type": "unlock", "payload": {"scope": "keep"}})
    agent.tick()
    assert agent.status.state == "locked" and agent.status.reason in ("quota", "schedule")
    agent.handle_command({"id": 9103, "type": "unlock", "payload": {"scope": "day"}})
    agent.tick()
    assert (agent.status.state, agent.status_dict()["reason"]) == ("active", "override")
    reports.clear()
    agent.enforcer.override_until = 0           # tự hết giờ, không do lệnh nào của bố mẹ
    agent.tick()
    agent.tick()
    assert len(reports) == 1 and reports[0] != "active"   # vẫn báo ngay, và chỉ báo một lần


def test_unlock_from_yesterday_is_not_applied_today(device):
    """"Mở khóa đến hết hôm nay" bấm lúc máy con đang tắt: hôm sau mới bật máy thì không được mở cả ngày hôm sau."""
    client, cid, h = device
    for t in ("unlock", "add_time", "lock"):
        assert client.post(f"/api/v1/children/{cid}/commands", json={"type": t, "minutes": 15}).status_code == 200
    from server.app.db import new_session
    from server.app.models import Command
    with new_session() as db:
        for c in db.scalars(select(Command)):
            c.created_at -= dt.timedelta(days=1)
        db.commit()
    assert [c["type"] for c in _beat(client, h)["commands"]] == ["lock"]  # khóa vẫn giữ: an toàn hơn cho con


@pytest.mark.parametrize("ts", [1e18, -1e18])
def test_absurd_timestamp_is_rejected_not_500(device, ts):
    client, _cid, h = device
    r = client.post("/api/v1/device/events", headers=h, json={"events": [
        {"idem_key": "ts-la-0001", "ts": ts, "type": "app_stop", "subject": "a.exe", "duration_sec": 1}]})
    assert r.status_code == 422


def test_blank_names_and_messages_are_rejected(device):
    client, cid, h = device
    assert client.post("/api/v1/children", json={"display_name": "   "}).status_code == 422
    assert client.post(f"/api/v1/children/{cid}/tasks", json={"title": "  "}).status_code == 422
    rid = client.post("/api/v1/device/requests", headers=h, json={"kind": "more_time", "minutes": 15}).json()["id"]
    r = client.post(f"/api/v1/requests/{rid}/decision", json={"approve": False, "message": "   "})
    assert r.status_code == 422  # NT3: lời nhắn cho con là bắt buộc


def test_changing_password_signs_out_other_browsers(client):
    from fastapi.testclient import TestClient
    register(client, "doi-mk@example.com")
    with TestClient(client.app, base_url="https://testserver") as other:
        assert other.post("/api/v1/auth/login", json={"email": "doi-mk@example.com", "password": PARENT_PW}).status_code == 200
        r = client.post("/api/v1/auth/change-password", json={"old_password": PARENT_PW, "new_password": "MatKhauMoi@2027"})
        assert r.status_code == 200
        assert other.get("/api/v1/auth/me").json()["authenticated"] is False
        assert client.get("/api/v1/auth/me").json()["authenticated"] is True


def test_report_wrong_block_keeps_app_name(paired):
    parent, cid, agent = paired
    assert agent.report_wrong_block("game.exe", "Em cần")["ok"]
    assert parent.c.get("/requests").json()["items"][0]["subject"] == "game.exe"


def test_id_beyond_64_bits_is_a_client_error(device):
    client, _cid, _h = device
    assert client.get(f"/api/v1/children/{2**63}").status_code == 422
    assert client.get("/api/v1/audit", params={"child_id": 10**20}).status_code == 422


def test_policy_changed_while_disconnected_arrives_on_reconnect(paired):
    """Luật đổi lúc máy con mất kết nối: nối lại là nhận ngay, không đợi heartbeat 60 giây."""
    parent, cid, agent = paired
    s = parent.get_policy(cid)["settings"]
    s["quota"]["weekday_min"] = 33
    version = parent.put_policy(cid, s)["version"]
    assert agent.policy.version < version
    agent.ws.start()  # chỉ mở WebSocket, không chạy heartbeat
    wait_until(lambda: agent.policy.version == version, 10)


def _child_page(client, h):
    """Trình duyệt mở trang của trẻ bằng mã do máy con xin."""
    code = client.post("/api/v1/device/child-login-code", headers=h).json()["code"]
    return client.post("/api/v1/child/login", json={"code": code})


def test_child_page_works_next_to_signed_in_parent(device):
    """Demo một máy: phụ huynh đang đăng nhập, con mở trang của mình trong CÙNG trình duyệt rồi tải lại trang."""
    client, cid, h = device
    parent_csrf = client.headers["X-CSRF-Token"]
    tid = client.post(f"/api/v1/children/{cid}/tasks", json={"title": "Dọn bàn học"}).json()["id"]
    assert _child_page(client, h).status_code == 200
    s = client.get("/api/v1/child/session")  # tải lại trang: /auth/me sẽ trả phiên phụ huynh, nên phải hỏi ở đây
    assert s.status_code == 200 and s.json()["child_id"] == cid and s.json()["csrf_token"] != parent_csrf
    kid = {"X-CSRF-Token": s.json()["csrf_token"]}
    assert client.post(f"/api/v1/child/tasks/{tid}/report", headers=kid).status_code == 200
    assert client.get("/api/v1/auth/me").json()["role"] == "parent"  # bố mẹ không bị đăng xuất


def test_child_session_needs_a_child(client):
    register(client, "khong-phai-tre@example.com")
    assert client.get("/api/v1/child/session").status_code == 403


def test_rejected_task_can_be_reported_again(device):
    client, cid, h = device
    tid = client.post(f"/api/v1/children/{cid}/tasks", json={"title": "Dọn bàn học"}).json()["id"]
    kid = {"X-CSRF-Token": _child_page(client, h).json()["csrf_token"]}
    assert client.post(f"/api/v1/child/tasks/{tid}/report", headers=kid).status_code == 200
    assert client.post(f"/api/v1/child/tasks/{tid}/report", headers=kid).status_code == 409
    assert client.post(f"/api/v1/tasks/{tid}/decision", json={"approve": False}).status_code == 200
    assert client.post(f"/api/v1/child/tasks/{tid}/report", headers=kid).status_code == 200


def test_exports_survive_odd_names(client):
    register(client, "ten-la@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "=1+1 <b>Na"}).json()["id"]
    pdf = client.get(f"/api/v1/children/{cid}/report.pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    first = client.get(f"/api/v1/children/{cid}/report.csv").content.decode("utf-8-sig").splitlines()[0]
    assert ",'=1+1 <b>Na," in first  # Excel hiện thành chữ, không tính như công thức


def test_open_count_is_not_inflated_by_checkpoints(device):
    client, cid, h = device
    now = dt.datetime.now(dt.UTC).timestamp()
    ev = [{"idem_key": "mo-app-0001", "ts": now, "type": "app_start", "subject": "scratch.exe"}]
    ev += [{"idem_key": f"chot-app-{i:04d}", "ts": now, "type": "app_stop", "subject": "scratch.exe",
            "duration_sec": 600} for i in range(3)]
    assert client.post("/api/v1/device/events", headers=h, json={"events": ev}).status_code == 200
    top = client.get(f"/api/v1/children/{cid}/report").json()["top_apps"][0]
    assert (top["minutes"], top["count"]) == (30, 1)


def test_setup_on_child_pc_keeps_the_server_pin(tmp_path):
    """Chép pin và CA của máy chủ sang rồi mới chạy setup.bat: không được sinh bộ chứng chỉ mới đè lên."""
    from gen_certs import generate
    server, child = tmp_path / "server", tmp_path / "child"
    pin = generate(server)
    child.mkdir()
    for name in ("server_pin.txt", "ca.crt"):
        (child / name).write_bytes((server / name).read_bytes())
    assert generate(child) == pin
    assert (child / "server_pin.txt").read_text() == pin and not (child / "ca.key").exists()


def test_tray_sees_notifications_after_agent_restart(monkeypatch):
    """Agent khởi động lại đánh số thông báo từ 1: Tray đang giữ mốc 50 vẫn phải hiện thông báo mới."""
    from ogk_agent.tray.tray_app import TrayApp
    app = TrayApp.__new__(TrayApp)
    app.last_note, app.home_auto_opened = 50, True
    app.lock_overlay = app.lock_dismissed = app.grace_window = None
    seen = []
    monkeypatch.setattr(TrayApp, "_handle_note", lambda self, n: seen.append(n["id"]))
    base = {"mode": "service", "paired": True, "state": "active"}
    app._apply_status(base | {"last_notification_id": 2, "notifications": []})
    assert app.last_note == 0
    app._apply_status(base | {"last_notification_id": 2, "notifications": [{"id": 1}, {"id": 2}]})
    assert seen == [1, 2] and app.last_note == 2


def test_idle_time_survives_tick_counter_wraparound(monkeypatch):
    """Máy bật liên tục hơn 25 ngày: không được coi là "vừa mới thao tác" mãi mãi."""
    from ogk_agent.tray import tray_app

    class User32:
        @staticmethod
        def GetLastInputInfo(ref):  # noqa: N802
            ref._obj.dwTime = 0x80000000 + 1000
            return 1

    class Kernel32:
        @staticmethod
        def GetTickCount():  # noqa: N802
            return -(2 ** 31) + 601_000  # ctypes đọc số 32 bit không dấu thành số âm

    class Dll:
        user32, kernel32 = User32, Kernel32

    monkeypatch.setattr(tray_app.ctypes, "windll", Dll)
    assert tray_app.idle_seconds() == 600.0
