"""Một trang gắn kèm nhiều trang bị chặn thì em chỉ thấy một cửa sổ (NT4)."""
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
    title, what, reason, hint = site_texts(b.sites)
    assert (title, what, reason) == ("Trang này đang tạm nghỉ.", "Trang: ve.test", why)
    assert "vẫn dùng được" not in hint
    assert merge_site(b, "facebook.com", SOCIAL, 102.0) == b  # trang gắn kèm không che mất lời báo này
