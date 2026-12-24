"""Ngắt trang đang mở khi bố mẹ vừa chặn (F2.3, F4.2): chọn đúng kết nối, không làm hỏng trang được phép."""
from __future__ import annotations

import pytest
from dnslib import QTYPE, RR, A, DNSRecord

from ogk_agent.core.policy import Policy
from ogk_agent.dns.connection_guard import FAST_INTERVAL_SEC, RECUT_AFTER_SEC, WATCH_SEC, ConnectionGuard
from ogk_agent.dns.matcher import DomainMatcher
from tests.integration.helpers import make_agent


def _policy(*block: str, allow: tuple[str, ...] = ()) -> Policy:
    return Policy({"version": 1, "rule_owner": "Mẹ", "domain_categories": {},
                   "web": {"categories": {"uncategorized": "allow"}, "allow": list(allow), "block": list(block),
                           "safesearch": True, "school_portals": []}})


@pytest.fixture
def guard():
    g = ConnectionGuard(lambda name: name in g.blocked, lambda ips: g.cuts.append(set(ips)) or len(ips),
                        mono=lambda: g.now)
    g.blocked, g.cuts, g.now = set(), [], 0.0
    return g


def test_nothing_is_cut_while_everything_is_allowed(guard):
    guard.remember("video.test", ["192.0.2.1"])
    assert guard.check() == 0 and guard.cuts == []


def test_open_page_is_cut_as_soon_as_it_is_blocked(guard):
    guard.remember("video.test", ["192.0.2.1"])
    guard.remember("hoc.test", ["192.0.2.9"])
    guard.check()
    guard.blocked.add("video.test")
    guard.check()
    assert guard.cuts == [{"192.0.2.1"}]
    guard.now = 10  # trình duyệt còn nhớ địa chỉ cũ nên nối lại → vẫn bị ngắt
    guard.check()
    assert guard.cuts[-1] == {"192.0.2.1"}


def test_shared_address_is_cut_only_while_browser_remembers_it(guard):
    """Google và YouTube dùng chung một địa chỉ SafeSearch. Trong phút đầu trình duyệt còn nhớ địa chỉ nên phải ngắt đều
    (lỗi 24/12/2026: chặn YouTube rồi mà trang mở sẵn vẫn bấm được); sau đó thôi, để Google chạy bình thường."""
    guard.remember("www.youtube.test", ["192.0.2.5"])
    guard.remember("www.google.test", ["192.0.2.5"])
    guard.blocked.add("www.youtube.test")
    times = []
    for t in range(0, 120):
        guard.now = float(t)
        if guard.check():
            times.append(t)
        assert guard.next_wait() == (FAST_INTERVAL_SEC if t < RECUT_AFTER_SEC else guard.interval)
    assert times == list(range(0, RECUT_AFTER_SEC + 1))
    assert RECUT_AFTER_SEC > 60
    # NT6: trang an toàn dùng chung địa chỉ với trang bị chặn thì không bao giờ bị ngắt
    guard.is_safe = lambda name: name == "tongdai.test"
    guard.remember("tongdai.test", ["192.0.2.7"])
    guard.remember("game.test", ["192.0.2.7", "192.0.2.8"])
    guard.blocked.add("game.test")
    guard.check()
    assert guard.cuts[-1] == {"192.0.2.8"}


def test_unblock_then_block_again_cuts_again_and_watch_ends(guard):
    guard.remember("a.test", ["192.0.2.1"])
    guard.blocked.add("a.test")
    guard.check()
    guard.blocked.clear()
    guard.check()
    guard.blocked.add("a.test")
    guard.check()
    assert len(guard.cuts) == 2
    guard.now = WATCH_SEC + 1.0
    guard.check()
    n = len(guard.cuts)
    guard.check()
    assert len(guard.cuts) == n


def test_blocking_main_site_also_blocks_its_video_servers():
    m = DomainMatcher(_policy("youtube.com"))
    d = m.decide("rr3---sn-abc.googlevideo.com")
    assert d.action == "block" and "youtube.com" in d.reason  # nói đúng tên trang bố mẹ đã chặn
    assert m.decide("www.google.com").action != "block"
    assert m.decide("drive.google.com").action == "allow"
    m = DomainMatcher(_policy("youtube.com", allow=("googlevideo.com",)))
    assert m.decide("rr3---sn-abc.googlevideo.com").action == "allow"


def test_runtime_cuts_real_answers_when_policy_changes(tmp_path):
    """Từ câu trả lời DNS thật tới lệnh ngắt: đúng địa chỉ đã đưa cho trình duyệt."""
    agent = make_agent("https://localhost:1", tmp_path, "0" * 64)
    try:
        cuts = []
        agent.guard.cut = lambda ips: cuts.append(set(ips)) or 1
        agent.filtering_on = lambda: True
        agent.guard.is_blocked = agent._must_cut
        agent.resolver.filtering_enabled = lambda: True

        def upstream(raw: bytes) -> bytes:
            q = DNSRecord.parse(raw)
            reply = q.reply()
            reply.add_answer(RR(q.q.qname, QTYPE.A, rdata=A("192.0.2.77"), ttl=300))
            return reply.pack()

        agent.resolver.forward = upstream
        agent.matcher.update_policy(_policy())
        agent.resolver.handle(DNSRecord.question("Video.example").pack())
        agent.guard.check()
        assert cuts == []
        agent.matcher.update_policy(_policy("video.example"))
        agent.guard.check()
        assert cuts == [{"192.0.2.77"}]
    finally:
        agent.shutdown()


def test_one_window_for_all_servers_of_one_site(tmp_path):
    """Chặn YouTube thì em chỉ thấy một cửa sổ "youtube.com", không phải thêm ytimg.com, googlevideo.com."""
    from ogk_agent.dns.categories import registrable_domain
    agent = make_agent("https://localhost:1", tmp_path, "0" * 64)
    try:
        agent.recorder.ids_getter = lambda: ("may-thu", 1)
        agent.matcher.update_policy(_policy("youtube.com"))
        for host in ("i.ytimg.com", "rr3---sn-abc.googlevideo.com", "youtubei.googleapis.com", "www.youtube.com"):
            agent.on_domain_blocked(registrable_domain(host), agent.matcher.decide(host))
        shown = [n["domain"] for n in agent.notifications if n["kind"] == "blocked_domain"]
        assert shown == ["youtube.com"]
        events = [e["subject"] for e in agent.store.peek_events() if e["type"] == "blocked_domain"]
        assert events == ["youtube.com"]         # báo cáo của bố mẹ cũng chỉ ghi tên trang chính
    finally:
        agent.shutdown()


def test_category_block_names_the_main_site_only_if_it_is_blocked_too():
    def matcher(allow):
        return DomainMatcher(Policy({"version": 1, "rule_owner": "Mẹ", "domain_categories": {
            "youtube.com": "entertainment", "ytimg.com": "entertainment"}, "web": {
            "categories": {"entertainment": "block"}, "allow": allow, "block": [], "safesearch": True,
            "school_portals": []}}))
    assert matcher([]).decide("i.ytimg.com").site == "youtube.com"
    assert matcher(["youtube.com"]).decide("i.ytimg.com").site == "ytimg.com"


def test_background_retries_do_not_reopen_the_window(tmp_path):
    """Tab YouTube vừa bị ngắt tự thử lại mỗi 2 giây: chỉ báo một lần. Em tự mở lại sau đó thì báo tiếp."""
    agent = make_agent("https://localhost:1", tmp_path, "0" * 64)
    try:
        t = {"now": 0.0}
        agent.mono = lambda: t["now"]
        agent.matcher.update_policy(_policy("example.com"))
        count = lambda: sum(n["kind"] == "blocked_domain" for n in agent.notifications)  # noqa: E731
        for i in range(30):
            t["now"] = i * 2.0
            agent.on_block_page_visit("www.example.com")
        assert count() == 1
        t["now"] += 5
        agent.on_block_page_visit("example.com")
        assert count() == 2
    finally:
        agent.shutdown()
