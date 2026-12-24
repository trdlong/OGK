"""Một trang gắn kèm nhiều trang bị chặn thì em chỉ thấy một cửa sổ (NT4)."""
from ogk_agent.tray.windows.block import TOGETHER_SEC, merge_site, site_texts

SOCIAL = "Trang thuộc nhóm “Mạng xã hội”. Mẹ đã đặt luật chặn nhóm này."


def test_sites_blocked_together_are_listed_in_one_window():
    """Lỗi 24/12/2026: mở trang đặt vé thì hiện sáu cửa sổ (tiktok, kakao, line, reddit, pinterest, facebook)."""
    names = ["tiktok.com", "kakao.com", "line.me", "reddit.com", "pinterest.com", "facebook.com"]
    sites, last = {}, 100.0
    for i, name in enumerate(names):
        ts = 100.0 + i * 0.25
        sites, last = merge_site(sites, last, name, SOCIAL, ts), ts
    title, what, reason, hint = site_texts(sites)
    assert list(sites) == names and all(n in what for n in names)
    assert reason == SOCIAL                     # cùng lý do thì chỉ ghi một lần
    assert "Mấy trang" in title and "vẫn dùng được" in hint


def test_opening_another_site_later_replaces_the_old_one():
    sites = merge_site({"facebook.com": SOCIAL}, 100.0, "tiktok.com", SOCIAL, 100.0 + TOGETHER_SEC + 1)
    title, what, _, hint = site_texts(sites)
    assert list(sites) == ["tiktok.com"] and title == "Trang này đang tạm nghỉ."
    assert what == "Trang: tiktok.com" and "chặn nhầm" in hint
