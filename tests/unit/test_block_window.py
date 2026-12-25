"""Một trang gắn kèm nhiều trang bị chặn thì em chỉ thấy một cửa sổ (NT4)."""
from ogk_agent.tray import tray_app
from ogk_agent.tray.windows.block import TOGETHER_SEC, Blocked, merge_site, site_texts

SOCIAL = "Trang thuộc nhóm “Mạng xã hội”. Mẹ đã đặt luật chặn nhóm này."
NAMES = ["tiktok.com", "kakao.com", "line.me", "reddit.com", "pinterest.com", "facebook.com"]


def _embedded() -> Blocked:
    b = Blocked()
    for i, name in enumerate(NAMES):
        b = merge_site(b, name, SOCIAL, 100.0 + i * 0.25)
    return b


def test_sites_blocked_together_are_listed_in_one_window():
    """Lỗi 24/12/2026: mở trang đặt vé thì hiện sáu cửa sổ (tiktok, kakao, line, reddit, pinterest, facebook)."""
    b = _embedded()
    title, what, reason, hint = site_texts(b.sites)
    assert list(b.sites) == NAMES and all(n in what for n in NAMES)
    assert reason == SOCIAL                     # cùng lý do thì chỉ ghi một lần
    assert "Mấy trang" in title and "vẫn dùng được" in hint
    # trình duyệt tự gọi lại các trang đó mãi: cửa sổ giữ nguyên, không kéo dài khoảng gộp
    assert merge_site(b, "line.me", SOCIAL, 130.0) == b
    later = merge_site(b, "zalo.me", SOCIAL, 100.0 + TOGETHER_SEC + 1)
    assert list(later.sites) == ["zalo.me"]


def test_site_chosen_by_parent_is_never_called_embedded():
    """Bố mẹ chặn đúng trang em đang mở: không được ghi "Trang em đang mở vẫn dùng được"."""
    why = "Mẹ đã chặn trang ve.test."
    b = merge_site(_embedded(), "ve.test", why, 101.0, chosen=True)
    title, what, reason, hint = site_texts(b.sites, b.chosen)
    assert (title, what, reason) == ("Trang này đang tạm nghỉ.", "Trang: ve.test", why)
    assert "vẫn dùng được" not in hint and "tải từ trước" in hint
    assert merge_site(b, "facebook.com", SOCIAL, 102.0) == b  # trang gắn kèm không che mất lời báo này


def test_minimized_window_does_not_swallow_the_next_notice(monkeypatch):
    """Lỗi 24/12/2026: em bấm dấu trừ, sau đó bố mẹ chặn trang khác thì lời báo nằm trong cửa sổ đang ẩn."""
    opened = []

    class FakeWindow:
        def __init__(self, _root, _kind, site, *_a):
            self.sites, self.open, self.closed = [site], True, False
            opened.append(self)

        def is_open(self):
            return self.open

        def add_site(self, site, *_a):
            self.sites.append(site)

        def close(self):
            self.closed = True

    monkeypatch.setattr(tray_app, "BlockWindow", FakeWindow)
    app = object.__new__(tray_app.TrayApp)
    app.root, app.site_window, app.lock_overlay = None, None, None
    note = lambda site: app._handle_note({"kind": "blocked_domain", "domain": site, "ts": 1.0})  # noqa: E731
    note("tiktok.com")
    note("line.me")
    assert [w.sites for w in opened] == [["tiktok.com", "line.me"]]
    opened[0].open = False                      # em bấm dấu trừ
    note("ve.test")
    assert opened[0].closed and opened[1].sites == ["ve.test"]


def test_lock_screen_is_not_covered_by_block_notices(monkeypatch):
    """Lỗi 25/12/2026: lời báo chặn trang chưa đóng nằm đè lên màn khóa, che mất các số khẩn cấp (NT6)."""
    closed, opened = [], []

    class FakeWindow:
        def __init__(self, *_a):
            opened.append(self)

        def close(self):
            closed.append(self)

        def visible(self):
            return True

    monkeypatch.setattr(tray_app, "BlockWindow", FakeWindow)
    app = object.__new__(tray_app.TrayApp)
    app.root, app.lock_overlay = None, None
    app.site_window, app.warning_window, app.block_windows = FakeWindow(), FakeWindow(), {"game.exe": FakeWindow()}
    app._clear_notices()
    assert len(closed) == 3 and app.site_window is None and app.block_windows == {}
    app.lock_overlay = FakeWindow()             # máy đang khóa: trang nằm bên dưới tự gọi lại cũng không bật cửa sổ
    before = len(opened)
    app._handle_note({"kind": "blocked_domain", "domain": "tiktok.com", "ts": 1.0})
    assert len(opened) == before and app.site_window is None
