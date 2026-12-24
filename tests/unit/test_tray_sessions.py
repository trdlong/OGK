"""Biểu tượng OGK theo đúng người đang ngồi trước máy khi chuyển tài khoản (F5.9, NT1).

Lỗi thật gặp trên máy ảo 24/12/2026: chuyển từ tài khoản bố mẹ sang tài khoản con thì khay của con không có OGK. Hai
nguyên nhân: agent chưa ghép đôi không canh biểu tượng, và nhịp tim từ Tray ở tài khoản nền được tính là "đang hiện".
"""
import pytest

from ogk_agent.config import AgentConfig
from ogk_agent.runtime import AgentRuntime

PARENT, CHILD = 1, 2


class _Secrets:
    def __init__(self):
        self.d = {}

    def load(self):
        return dict(self.d)

    def save(self, s):
        self.d = dict(s)

    def clear(self):
        self.d = {}


class SessionPlatform:
    """Nền tảng giả có nhiều phiên Windows."""
    name = "service"
    machine_secret_scope = False

    def __init__(self):
        self.session, self.signed_in = PARENT, True
        self.launched_in, self.disconnects = [], 0

    def active_session_id(self):
        return self.session

    def user_signed_in(self):
        return self.signed_in

    def launch_tray(self):
        self.launched_in.append(self.session)
        return True

    def session_locked(self):
        return False

    def disconnect_session(self):
        self.disconnects += 1

    def fingerprint(self):
        return "fp"


@pytest.fixture
def box(tmp_path):
    clock = {"t": 1000.0}
    plat = SessionPlatform()
    cfg = AgentConfig(data_dir=str(tmp_path), pin_sha256="00" * 32, enable_dns=False, enable_apps=False)
    rt = AgentRuntime(cfg, plat, mono=lambda: clock["t"], secrets=_Secrets(), tray_required=True)

    def run(seconds, beat_from=()):
        for _ in range(seconds):
            clock["t"] += 1
            for s in beat_from:
                rt.tray_beat({"icon_visible": True, "idle_sec": 0, "session_id": s})
            rt.tick()
    run(1, [PARENT])
    return rt, plat, run


def test_switching_user_opens_icon_for_the_child_at_once(box):
    rt, plat, run = box
    assert rt.collecting() and plat.launched_in == []
    plat.session = CHILD
    assert not rt.collecting()              # biểu tượng bên tài khoản bố mẹ không tính cho con
    run(1, [PARENT])                        # Tray của bố mẹ vẫn chạy nền và vẫn gửi nhịp tim
    assert plat.launched_in == [CHILD]
    run(1, [PARENT, CHILD])
    assert rt.collecting()


def test_unpaired_agent_reopens_lost_icon_but_never_stops(box):
    rt, plat, run = box
    assert not rt.paired
    run(120)
    assert len(plat.launched_in) >= 4 and not rt.self_stop


def test_background_tray_does_not_hide_a_missing_icon(box):
    rt, plat, run = box
    plat.session = CHILD
    run(1, [PARENT])
    for _ in range(70):
        run(1, [PARENT])
    assert len(plat.launched_in) >= 4       # vẫn thử mở lại cho con dù Tray của bố mẹ báo đều


def test_sign_in_screen_does_not_stop_the_agent(box):
    rt, plat, run = box
    plat.signed_in = False
    run(300)
    rt._watch_tray(rt.mono())               # nhánh đã ghép đôi (được phép tự dừng)
    assert not rt.self_stop and not rt.collecting()
    before = len(plat.launched_in)
    plat.signed_in = True
    run(1)
    assert len(plat.launched_in) == before + 1  # đăng nhập xong mở ngay


def test_time_is_not_counted_at_the_sign_in_screen(box, monkeypatch):
    """F1.3: bật máy mà chưa đăng nhập thì không trừ giờ; đăng nhập xong đếm tiếp từ số đã dùng."""
    rt, plat, run = box
    monkeypatch.setattr(AgentRuntime, "paired", property(lambda self: True))
    rt.tray["last_beat"] = None             # agent vừa khởi động cùng máy, chưa có Tray nào
    plat.signed_in = False
    rt.timekeeper.used_sec = 600.0
    run(120)
    assert rt.timekeeper.used_sec == 600.0
    plat.signed_in = True
    run(30, [PARENT])
    assert 625 <= rt.timekeeper.used_sec <= 631


def test_paired_agent_still_stops_when_the_child_has_no_icon(box):
    """F5.9 vẫn giữ: có người dùng mà 60 giây không hiện được biểu tượng thì tự dừng."""
    rt, plat, run = box
    plat.session = CHILD
    run(1, [PARENT])
    start = rt.mono()
    rt._watch_tray(start + 59)
    assert not rt.self_stop
    rt._watch_tray(start + 61)
    assert rt.self_stop


def test_locking_does_not_sign_the_child_out(box, monkeypatch):
    """Lỗi 24/12/2026: bố mẹ bấm Khóa ngay thì dịch vụ ngắt phiên Windows liền, dù lớp phủ khóa vẫn mở được."""
    rt, plat, run = box
    monkeypatch.setattr(AgentRuntime, "paired", property(lambda self: True))
    beat = lambda overlay: rt.tray_beat({"icon_visible": True, "session_id": PARENT,  # noqa: E731
                                         "overlay_visible": overlay})
    rt.enforcer.lock_now()
    for second in range(40):
        if second % 5 == 0:                 # nhịp đầu gửi trước khi lớp phủ kịp mở
            beat(second > 0)
        run(1)
    assert rt.status.state == "locked" and plat.disconnects == 0
    beat(False)                             # lớp phủ bị đóng khi đang khóa → vẫn có lớp dự phòng như thiết kế
    run(1)
    assert plat.disconnects == 1


def test_lock_fallback_waits_for_the_new_sessions_overlay(box):
    rt, plat, run = box
    plat.session = CHILD
    run(1, [PARENT])
    rt.status.state = "locked"
    rt._lock_fallback(rt.mono())
    assert plat.disconnects == 0            # vừa chuyển người dùng: cho Tray 15 giây mở lớp phủ
    rt._lock_fallback(rt.mono() + 16)
    assert plat.disconnects == 1            # vẫn không có lớp phủ → ngắt phiên như thiết kế
