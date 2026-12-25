"""Unit test F1: hạn mức, lịch 7×48, đếm giờ, cảnh báo + ân hạn, chống chỉnh đồng hồ.

Mọi test dùng đồng hồ GIẢ (FakeClock) để chạy tức thì và chính xác.
"""
from __future__ import annotations

import datetime as dt

import pytest

from ogk_agent.core.clock_guard import ClockGuard
from ogk_agent.core.enforcer import Enforcer
from ogk_agent.core.policy import Policy
from ogk_agent.core.timekeeper import Timekeeper
from ogk_agent.storage.local_db import LocalStore


class FakeClock:
    def __init__(self, wall: float, mono: float = 1000.0):
        self.w, self.m = wall, mono

    def wall(self):
        return self.w

    def mono(self):
        return self.m

    def advance(self, sec: float):
        self.w += sec
        self.m += sec


@pytest.fixture
def store(tmp_path):
    return LocalStore(tmp_path / "a.db")


def _policy(**kw) -> Policy:
    body = {"version": 1, "quota": {"weekday_min": 60, "weekend_min": 120}, "schedule": ["1" * 48] * 7,
            "timezone_offset_min": 420, "app_groups": {"games": {"budget_min": 45}}}
    body.update(kw)
    return Policy(body)


# ---------------- F1.1 hạn mức ----------------
def test_quota_weekday_vs_weekend():
    p = _policy()
    assert p.quota_minutes(dt.datetime(2026, 11, 16, 10)) == 60   # Thứ Hai
    assert p.quota_minutes(dt.datetime(2026, 11, 20, 10)) == 60   # Thứ Sáu
    assert p.quota_minutes(dt.datetime(2026, 11, 21, 10)) == 120  # Thứ Bảy
    assert p.quota_minutes(dt.datetime(2026, 11, 22, 23, 59)) == 120  # Chủ Nhật


def test_local_time_uses_vietnam_offset():
    p = _policy()
    utc_midnight = dt.datetime(2026, 11, 16, 17, 0, tzinfo=dt.timezone.utc).timestamp()  # 00:00 ngày 17 giờ VN
    assert p.local_time(utc_midnight) == dt.datetime(2026, 11, 17, 0, 0)


# ---------------- F1.2 lịch 7×48 ----------------
def test_schedule_half_hour_boundaries():
    # Thứ Hai: chỉ cho phép ô 16:00–16:30 (ô số 32)
    monday = "".join("1" if i == 32 else "0" for i in range(48))
    p = _policy(schedule=[monday] + ["1" * 48] * 6)
    assert not p.schedule_allowed(dt.datetime(2026, 11, 16, 15, 59, 59))
    assert p.schedule_allowed(dt.datetime(2026, 11, 16, 16, 0, 0))
    assert p.schedule_allowed(dt.datetime(2026, 11, 16, 16, 29, 59))
    assert not p.schedule_allowed(dt.datetime(2026, 11, 16, 16, 30, 0))
    assert p.seconds_until_schedule_block(dt.datetime(2026, 11, 16, 16, 20, 0)) == 600


def test_schedule_across_midnight():
    # Chủ Nhật cho phép đến 23:59, Thứ Hai bị khóa ô 00:00–00:30
    sunday = "1" * 48
    monday = "0" + "1" * 47
    p = _policy(schedule=[monday, "1" * 48, "1" * 48, "1" * 48, "1" * 48, "1" * 48, sunday])
    sun_late = dt.datetime(2026, 11, 22, 23, 50)
    assert p.schedule_allowed(sun_late)
    assert p.seconds_until_schedule_block(sun_late) == 600  # 10 phút nữa sang Thứ Hai bị khóa
    assert not p.schedule_allowed(dt.datetime(2026, 11, 23, 0, 0))
    assert p.schedule_allowed(dt.datetime(2026, 11, 23, 0, 30))


def test_next_schedule_open_for_lock_screen():
    # Ngày thường mở 6:00–21:00; Thứ Bảy, Chủ Nhật mở 8:00–21:00 (màn hình khóa nói "mở lại lúc mấy giờ")
    from ogk_agent.runtime import when_text
    wd = "0" * 12 + "1" * 30 + "0" * 6
    we = "0" * 16 + "1" * 26 + "0" * 6
    p = _policy(schedule=[wd] * 5 + [we] * 2)
    fri_night = dt.datetime(2026, 11, 20, 22, 10)  # Thứ Sáu
    at = p.next_schedule_open(fri_night)
    assert at == dt.datetime(2026, 11, 21, 8, 0)
    assert when_text(at, fri_night) == "8:00 ngày mai"
    mon_early = dt.datetime(2026, 11, 16, 5, 40)
    assert when_text(p.next_schedule_open(mon_early), mon_early) == "6:00"
    assert p.next_schedule_open(dt.datetime(2026, 11, 16, 9, 0)) == dt.datetime(2026, 11, 16, 9, 0)
    sat_night = dt.datetime(2026, 11, 21, 21, 30)
    assert when_text(dt.datetime(2026, 11, 23, 6, 0), sat_night) == "6:00 thứ Hai"
    assert _policy(schedule=["0" * 48] * 7).next_schedule_open(mon_early) is None


def test_outside_schedule_locks_immediately():
    e = Enforcer()
    d = e.step(now=100.0, day="2026-11-16", remaining_quota=3000, schedule_ok=False, secs_to_schedule_block=0,
               paused=False)
    assert d.state == "locked" and d.reason == "schedule"
    assert ("locked", "schedule") in d.signals


# ---------------- F1.3 đếm giờ ----------------
def test_no_counting_when_idle_or_locked(store):
    tk = Timekeeper(store, "2026-11-16", 0.0)
    assert Timekeeper.is_active(False, 10, 300, False, False)
    assert not Timekeeper.is_active(False, 301, 300, False, False)   # không thao tác > 5 phút
    assert not Timekeeper.is_active(True, 0, 300, False, False)      # phiên Windows bị khóa
    assert not Timekeeper.is_active(False, 0, 300, True, False)      # đang ở màn hình khóa OGK
    t = 0.0
    for _ in range(60):
        t += 1
        tk.tick(t, active=True)
    for _ in range(60):
        t += 1
        tk.tick(t, active=False)
    assert tk.used_sec == pytest.approx(60)


def test_tick_caps_long_gaps(store):
    tk = Timekeeper(store, "2026-11-16", 0.0)
    tk.tick(3600.0, active=True)  # máy ngủ 1 giờ rồi thức dậy
    assert tk.used_sec <= 5


def test_accuracy_one_hour_within_30s(store):
    """Tiêu chí F1.3: sai số ≤ ±30 giây/giờ với nhịp 1 giây có dao động."""
    import random
    rnd = random.Random(1)
    tk = Timekeeper(store, "2026-11-16", 0.0)
    t = 0.0
    while t < 3600:
        t += rnd.uniform(0.9, 1.1)
        tk.tick(min(t, 3600), active=True)
    assert abs(tk.used_sec - 3600) <= 30


def test_persist_every_10s_loses_at_most_10s(store):
    tk = Timekeeper(store, "2026-11-16", 0.0)
    for i in range(1, 26):
        tk.tick(float(i), active=True)
    saved = store.load_usage("2026-11-16")["used_sec"]  # "tắt đột ngột": chỉ còn bản đã ghi
    assert 25 - saved <= 10


def test_group_budget_independent_counters(store):
    """F1.6: hai bộ đếm độc lập (tổng và nhóm trò chơi)."""
    tk = Timekeeper(store, "2026-11-16", 0.0)
    t = 0.0
    for _ in range(100):
        t += 1
        tk.tick(t, True, {"games"})
    for _ in range(50):
        t += 1
        tk.tick(t, True, {"education"})
    assert tk.used_sec == pytest.approx(150)
    assert tk.group_used["games"] == pytest.approx(100)
    assert tk.group_used["education"] == pytest.approx(50)
    assert tk.group_remaining_sec("games", 45 * 60) == pytest.approx(2600)
    assert tk.group_remaining_sec("education", None) is None


# ---------------- F1.4 cảnh báo 10/5/1 + ân hạn ----------------
def test_warnings_then_grace_then_lock():
    e = Enforcer()
    seen = []
    remaining = 11 * 60
    now = 0.0
    state = None
    while now < 13 * 60:
        d = e.step(now=now, day="d", remaining_quota=remaining, schedule_ok=True, secs_to_schedule_block=None,
                   paused=False)
        seen += [s for s in d.signals]
        state = d.state
        if state == "grace":
            assert 0 < d.grace_left <= 60
        now += 1
        remaining -= 1
    warnings = [s for k, s in seen if k == "quota_warning"]
    assert warnings == ["10", "5", "1"]
    assert ("grace", "60") in seen
    assert ("locked", "quota") in seen
    assert state == "locked"


def test_grace_is_60_seconds():
    e = Enforcer()
    d = e.step(now=0, day="d", remaining_quota=0, schedule_ok=True, secs_to_schedule_block=None, paused=False)
    assert d.state == "grace"
    d = e.step(now=59, day="d", remaining_quota=-59, schedule_ok=True, secs_to_schedule_block=None, paused=False)
    assert d.state == "grace"
    d = e.step(now=60, day="d", remaining_quota=-60, schedule_ok=True, secs_to_schedule_block=None, paused=False)
    assert d.state == "locked"


def test_bonus_cancels_grace_and_rearms_warnings():
    e = Enforcer()
    e.step(now=0, day="d", remaining_quota=0, schedule_ok=True, secs_to_schedule_block=None, paused=False)
    e.on_bonus(10, 15)
    d = e.step(now=10, day="d", remaining_quota=900, schedule_ok=True, secs_to_schedule_block=None, paused=False)
    assert d.state == "active"
    d = e.step(now=11, day="d", remaining_quota=599, schedule_ok=True, secs_to_schedule_block=None, paused=False)
    assert ("quota_warning", "10") in d.signals


def test_manual_lock_and_pause_priority():
    e = Enforcer()
    e.lock_now()
    d = e.step(now=0, day="d", remaining_quota=999, schedule_ok=True, secs_to_schedule_block=None, paused=False)
    assert d.state == "locked" and d.reason == "parent"
    d = e.step(now=1, day="d", remaining_quota=999, schedule_ok=True, secs_to_schedule_block=None, paused=True)
    assert d.state == "paused"
    e.unlock_until(1000)
    d = e.step(now=2, day="d", remaining_quota=-5, schedule_ok=False, secs_to_schedule_block=0, paused=False)
    assert d.state == "active" and d.reason == "override"


def test_lock_after_60_seconds():
    """Bố mẹ chọn "Khóa sau 60 giây": đếm ngược rồi mới khóa, và không dùng nó để lách luật khác được."""
    kw = {"day": "d", "secs_to_schedule_block": None, "paused": False}
    e = Enforcer()
    e.step(now=0, remaining_quota=600, schedule_ok=True, **kw)
    e.lock_soon(1)
    d = e.step(now=1, remaining_quota=600, schedule_ok=True, **kw)
    assert (d.state, d.reason, d.grace_left) == ("grace", "parent", 60) and ("grace", "60") in d.signals
    e.lock_soon(30)                                                             # bấm lần nữa không kéo dài thêm
    assert e.step(now=60, remaining_quota=600, schedule_ok=True, **kw).grace_left == 1
    d = e.step(now=61, remaining_quota=600, schedule_ok=True, **kw)
    assert (d.state, d.reason) == ("locked", "parent")
    e.lock_soon(62)                                                             # đang khóa thì không mở ra 60 giây
    assert e.step(now=62, remaining_quota=600, schedule_ok=True, **kw).state == "locked"
    e.on_bonus(63, 15)
    e.lock_soon(64)
    e.on_bonus(70, 15)                                                          # cho thêm giờ thì hủy hẹn khóa
    assert e.step(now=200, remaining_quota=600, schedule_ok=True, **kw).state == "active"
    e.unlock_until(10_000)
    e.lock_soon(5000)                                                           # đang "mở đến hết hôm nay", ngoài lịch
    assert e.step(now=5000, remaining_quota=0, schedule_ok=False, **kw).state == "grace"
    assert e.step(now=5060, remaining_quota=0, schedule_ok=False, **kw).reason == "parent"
    e = Enforcer()
    e.step(now=0, remaining_quota=0, schedule_ok=True, **kw)                    # đã đếm ngược hết giờ từ giây 0
    e.lock_soon(50)
    assert e.step(now=50, remaining_quota=0, schedule_ok=True, **kw).grace_left == 10
    assert e.step(now=60, remaining_quota=0, schedule_ok=True, **kw).state == "locked"
    e = Enforcer()
    e.step(now=0, remaining_quota=600, schedule_ok=True, **kw)
    e.lock_soon(1)
    assert e.step(now=2, remaining_quota=600, schedule_ok=False, **kw).reason == "schedule"  # hết khung giờ: khóa liền


def test_unlock_that_keeps_limits():
    """Bố mẹ chọn "Chỉ mở khóa, giữ giới hạn" (24/12/2026: trước đây Mở khóa luôn bỏ giới hạn cả ngày)."""
    kw = {"day": "d", "schedule_ok": True, "secs_to_schedule_block": None, "paused": False}
    e = Enforcer()
    e.lock_now()
    assert e.step(now=0, remaining_quota=600, **kw).state == "locked"
    e.unlock_keep_limits(1, out_of_time=False)
    assert e.step(now=1, remaining_quota=600, **kw).state == "active"           # còn giờ → dùng tiếp
    e.lock_now()
    e.step(now=2, remaining_quota=0, **kw)
    e.unlock_keep_limits(3, out_of_time=True)
    d = e.step(now=3, remaining_quota=0, **kw)
    assert (d.state, d.reason) == ("locked", "quota")                           # hết giờ → màn hình hết giờ ngay
    e.unlock_until(1000)
    assert e.step(now=4, remaining_quota=0, **kw).reason == "override"
    e.unlock_keep_limits(5, out_of_time=True)                                   # đổi ý, bỏ "mở đến hết ngày"
    assert e.step(now=5, remaining_quota=0, **kw).state == "grace"              # đang dùng thì vẫn có 60 giây lưu bài


# ---------------- F1.5 chống chỉnh đồng hồ ----------------
def test_clock_rollback_3h_does_not_increase_quota(store):
    """Lùi đồng hồ 3 giờ: quota không tăng, sự cố clock_tamper được ghi."""
    p = _policy()
    # 23:30 giờ VN ngày 16/11 — đã dùng 50 phút
    clk = FakeClock(dt.datetime(2026, 11, 16, 16, 30, tzinfo=dt.timezone.utc).timestamp())
    incidents = []
    guard = ClockGuard(store, 120, clk.wall, clk.mono, on_incident=incidents.append, is_online=lambda: True)
    guard.on_server_time(clk.wall())
    tk = Timekeeper(store, p.local_time(guard.trusted_now()).date().isoformat(), clk.mono())
    tk.used_sec = 50 * 60
    remaining_before = tk.remaining_sec(p.quota_minutes(p.local_time(guard.trusted_now())))
    # Đi qua nửa đêm 40 phút, rồi trẻ lùi đồng hồ 3 giờ
    clk.advance(40 * 60)
    clk.w -= 3 * 3600
    guard.check()
    trusted_local = p.local_time(guard.trusted_now())
    assert trusted_local.date().isoformat() == "2026-11-17"  # giờ tin cậy vẫn đúng
    tk.roll_day(trusted_local.date().isoformat())
    assert any(i["type"] == "clock_tamper" for i in incidents)
    # Lùi 3 giờ không đưa ngày về 16 → không có "ngày mới giả" và bộ đếm 16/11 không bị đặt lại
    tk2 = Timekeeper(store, "2026-11-17", clk.mono())
    assert not tk2.roll_day("2026-11-16")
    assert store.load_usage("2026-11-16")["used_sec"] == pytest.approx(50 * 60)
    assert remaining_before == pytest.approx(10 * 60)


def test_clock_rollback_same_day_quota_unchanged(store):
    p = _policy()
    clk = FakeClock(dt.datetime(2026, 11, 16, 8, 0, tzinfo=dt.timezone.utc).timestamp())  # 15:00 VN
    incidents = []
    guard = ClockGuard(store, 120, clk.wall, clk.mono, on_incident=incidents.append, is_online=lambda: True)
    tk = Timekeeper(store, "2026-11-16", clk.mono())
    for _ in range(30):
        clk.advance(1)
        tk.tick(clk.mono(), True)
    rem1 = tk.remaining_sec(p.quota_minutes(p.local_time(guard.trusted_now())))
    clk.w -= 3 * 3600  # lùi 3 giờ
    guard.check()
    assert tk.roll_day(p.local_time(guard.trusted_now()).date().isoformat()) is False
    rem2 = tk.remaining_sec(p.quota_minutes(p.local_time(guard.trusted_now())))
    assert rem2 <= rem1
    assert incidents and incidents[0]["type"] == "clock_tamper"


def test_clock_rollback_across_restart_detected(store):
    clk = FakeClock(2_000_000_000.0)
    g = ClockGuard(store, 120, clk.wall, clk.mono)
    g.persist()
    clk.w -= 3 * 3600  # tắt agent, lùi đồng hồ, bật lại
    incidents = []
    g2 = ClockGuard(store, 120, clk.wall, clk.mono, on_incident=incidents.append)
    assert g2.trusted_now() >= 2_000_000_000.0 - 1
    assert incidents and incidents[0]["kind"] == "wall_before_last_trusted"


def test_server_time_corrects_wall_drift(store):
    clk = FakeClock(2_000_000_000.0)
    incidents = []
    g = ClockGuard(store, 120, clk.wall, clk.mono, on_incident=incidents.append, is_online=lambda: True)
    clk.w += 600  # đồng hồ máy chạy nhanh 10 phút so với máy chủ
    g.on_server_time(2_000_000_000.0)
    assert abs(g.trusted_now() - 2_000_000_000.0) < 1
    assert incidents and incidents[0]["kind"] == "wall_vs_server"
