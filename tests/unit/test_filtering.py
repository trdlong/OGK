"""Unit test F2: khớp tên miền, NT6, SafeSearch, DoH canary, tên miền cấp hai, nhận diện ứng dụng đổi tên."""
from __future__ import annotations

import csv
import hashlib
import shutil
from pathlib import Path

import pytest

from ogk_agent.apps.app_controller import AppController, AppRules
from ogk_agent.core.events import EventRecorder
from ogk_agent.core.policy import SAFE_DOMAINS, Policy
from ogk_agent.dns.categories import registrable_domain
from ogk_agent.dns.matcher import DomainMatcher, matches_any, normalize_name
from ogk_agent.dns.safesearch import safesearch_target
from ogk_agent.storage.local_db import LocalStore

ROOT = Path(__file__).resolve().parents[2]


def _policy(**web) -> Policy:
    w = {"categories": {"education": "allow", "entertainment": "allow", "social": "block", "games": "budget",
                        "inappropriate": "block", "uncategorized": "allow"},
         "allow": [], "block": [], "safesearch": True, "school_portals": []}
    w.update(web)
    return Policy({"version": 1, "web": w, "rule_owner": "Mẹ",
                   "domain_categories": {"facebook.com": "social", "olm.vn": "education", "roblox.com": "games",
                                         "edu.vn": "education", "blocked-sample-01.example": "inappropriate"}})


def test_label_suffix_matching():
    rules = {"example.com"}
    assert matches_any("example.com", rules)
    assert matches_any("a.b.example.com", rules)
    assert not matches_any("notexample.com", rules)
    assert not matches_any("example.com.evil.net", rules)


def test_normalize_case_trailing_dot_and_idn():
    assert normalize_name("WWW.Example.COM.") == "www.example.com"
    assert normalize_name("bücher.example") == "xn--bcher-kva.example"
    assert normalize_name("tiếngviệt.vn").startswith("xn--")


def test_parent_block_includes_subdomains_with_reason():
    m = DomainMatcher(_policy(block=["blocked-by-parent.test"]))
    d = m.decide("cdn.Blocked-By-Parent.test.")
    assert d.action == "block" and d.source == "parent_block"
    assert "Mẹ" in d.reason  # NT4: nói rõ ai đặt luật
    assert m.decide("notblocked-by-parent.test").action == "allow"


def test_nt6_always_wins_over_block_rules():
    # Phụ huynh cố chặn tongdai111.vn và chặn cả nhóm chưa phân loại → NT6 vẫn thắng
    m = DomainMatcher(_policy(block=["tongdai111.vn", "chinhphu.vn"],
                              categories={"uncategorized": "block", "inappropriate": "block"}))
    for d in SAFE_DOMAINS:
        assert m.decide(d).action == "allow"
        assert m.decide("www." + d).source == "nt6"


def test_school_portal_added_by_parent_is_safe():
    m = DomainMatcher(_policy(school_portals=["truongcuacon.test"], block=["truongcuacon.test"]))
    assert m.decide("lms.truongcuacon.test").source == "nt6"


def test_category_rules_and_games_budget():
    exhausted = {"v": False}
    m = DomainMatcher(_policy(), games_exhausted=lambda: exhausted["v"])
    assert m.decide("m.facebook.com").action == "block"
    assert m.decide("olm.vn").action == "allow"
    assert m.decide("hcmus.edu.vn").category == "education"
    assert m.decide("www.roblox.com").action == "allow"
    exhausted["v"] = True
    assert m.decide("www.roblox.com").action == "block"
    assert m.decide("blocked-sample-01.example").action == "block"
    assert m.decide("unknown-site.test").action == "allow"  # chưa phân loại: mặc định cho phép


def test_safesearch_mapping():
    assert safesearch_target("www.google.com") == "forcesafesearch.google.com"
    assert safesearch_target("www.google.com.vn") == "forcesafesearch.google.com"
    assert safesearch_target("www.bing.com") == "strict.bing.com"
    assert safesearch_target("www.youtube.com") == "restrict.youtube.com"
    assert safesearch_target("m.youtube.com") == "restrict.youtube.com"
    assert safesearch_target("duckduckgo.com") == "safe.duckduckgo.com"
    assert safesearch_target("maps.google.com") is None
    d = DomainMatcher(_policy()).decide("WWW.GOOGLE.COM.VN")
    assert d.action == "safesearch" and d.target == "forcesafesearch.google.com"
    assert DomainMatcher(_policy(safesearch=False)).decide("www.google.com").action == "allow"


def test_doh_canary_and_endpoints_nxdomain():
    m = DomainMatcher(_policy())
    assert m.decide("use-application-dns.net").action == "nxdomain"
    for ep in ("dns.google", "cloudflare-dns.com", "mozilla.cloudflare-dns.com", "dns.quad9.net", "doh.opendns.com"):
        assert m.decide(ep).action == "nxdomain", ep


def test_registrable_domain_extraction():
    assert registrable_domain("a.b.hcmus.edu.vn") == "hcmus.edu.vn"
    assert registrable_domain("www.vnexpress.net") == "vnexpress.net"
    assert registrable_domain("news.bbc.co.uk") == "bbc.co.uk"
    assert registrable_domain("m.facebook.com") == "facebook.com"


def test_safelist_identical_on_server_and_agent():
    from server.app.services.safelist import EMERGENCY_NUMBERS as S_EM
    from server.app.services.safelist import SAFE_DOMAINS as S_SAFE
    from ogk_agent.core.policy import EMERGENCY_NUMBERS as A_EM
    assert tuple(S_SAFE) == tuple(SAFE_DOMAINS)
    assert tuple(S_EM) == tuple(A_EM)
    assert [n for n, _ in A_EM] == ["111", "112", "113", "114", "115"]


def test_categories_table_at_least_200_and_no_adult_domains():
    rows = list(csv.DictReader((ROOT / "server/data/categories.csv").open(encoding="utf-8")))
    assert len(rows) >= 200
    cats = {r["category"] for r in rows}
    assert cats <= {"education", "entertainment", "social", "games", "inappropriate", "uncategorized"}
    # Nhóm "không phù hợp" CHỈ chứa tên miền mô phỏng trung tính
    for r in rows:
        if r["category"] == "inappropriate":
            assert r["domain"].endswith((".example", ".test", ".invalid")), r["domain"]
    domains = [r["domain"] for r in rows]
    assert len(domains) == len(set(domains)), "trùng tên miền trong bảng phân loại"


def test_test_domain_set_composition():
    rows = list(csv.DictReader((ROOT / "tests/data/test_domains.csv").open(encoding="utf-8")))
    assert len(rows) == 50
    from collections import Counter
    assert Counter(r["group"] for r in rows) == {"education": 20, "entertainment": 10, "social": 8, "games": 7, "doh": 5}
    sim = list(csv.DictReader((ROOT / "tests/data/simulated_blocked_domains.csv").open(encoding="utf-8")))
    assert len(sim) == 10 and all(r["domain"].endswith((".example", ".test", ".invalid")) for r in sim)


# ---------------- F2.1 / F2.2: ứng dụng ----------------
class _Recorder:
    def __init__(self):
        self.events = []

    def record(self, etype, subject, duration=0):
        self.events.append((etype, subject))


def test_renamed_notepad_detected_by_sha256(tmp_path):
    """Đổi tên notepad.exe thành game.exe vẫn nhận diện đúng nhờ SHA-256."""
    src = Path(r"C:\Windows\System32\notepad.exe")
    if not src.exists():
        src = Path(r"C:\Windows\notepad.exe")
    renamed = tmp_path / "game.exe"
    shutil.copy(src, renamed)
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    rules = AppRules({"rule_owner": "Bố", "apps": {"block": [{"name": "notepad.exe", "sha256": sha,
                                                              "reason": "Đang giờ học"}]}})
    v = rules.classify("game.exe", sha)
    assert v.action == "block" and v.display_name == "notepad.exe" and v.by_hash
    killed, shown = [], []
    rec = _Recorder()
    ctl = AppController(lambda: rules, rec, lambda app, reason: shown.append((app, reason)), lambda g: False,
                        process_lister=lambda: [{"pid": 4242, "name": "game.exe", "exe": str(renamed)}],
                        killer=killed.append)
    ctl.scan_once(0)
    assert killed == [4242]                                   # F2.2: kết thúc tiến trình
    assert shown == [("notepad.exe", "Đang giờ học")]        # F2.2 + NT4: cửa sổ giải thích lý do
    assert rec.events == [("blocked_app", "notepad.exe")]    # sự kiện chỉ có tên ứng dụng


def test_allow_rule_requires_hash_and_protected_processes(tmp_path):
    fake = tmp_path / "notepad.exe"
    fake.write_bytes(b"day-la-game-gia-mao")
    real_sha = "a" * 64
    rules = AppRules({"apps": {"allow": [{"name": "notepad.exe", "sha256": real_sha, "group": "education"}],
                               "assign": [{"name": "notepad.exe", "group": "games"}]},
                      "app_groups": {"games": {"budget_min": 0}}})
    # Game đổi tên thành notepad.exe KHÔNG lọt danh sách cho phép vì mã băm khác
    fake_sha = hashlib.sha256(fake.read_bytes()).hexdigest()
    assert rules.classify("notepad.exe", fake_sha).action != "allow"
    killed = []
    ctl = AppController(lambda: rules, _Recorder(), lambda a, r: None, lambda g: g == "games",
                        process_lister=lambda: [
                            {"pid": 1, "name": "explorer.exe", "exe": r"C:\Windows\explorer.exe"},
                            {"pid": 2, "name": "taskmgr.exe", "exe": r"C:\Windows\System32\Taskmgr.exe"},
                            {"pid": 3, "name": "notepad.exe", "exe": str(fake)}],
                        killer=killed.append)
    ctl.scan_once(0)
    assert killed == [3]  # tiến trình hệ thống và Task Manager không bao giờ bị kết thúc


def test_event_recorder_minimal_schema_and_no_urls(tmp_path):
    store = LocalStore(tmp_path / "e.db")
    rec = EventRecorder(store, lambda: ("dev-1", 7), lambda: 3, lambda: 1_800_000_000.0)
    ev = rec.record("app_stop", "Notepad.EXE", 30)
    assert set(ev) == {"idem_key", "ts", "device_id", "child_id", "type", "subject", "duration_sec", "policy_id"}
    assert ev["subject"] == "notepad.exe"
    with pytest.raises(ValueError):
        rec.record("domain_query", "https://vnexpress.net/bai-viet-123")
    with pytest.raises(ValueError):
        rec.record("window_title", "abc")
    # domain_query được gộp theo khoảng 5 phút
    for _ in range(10):
        rec.domain_seen("vnexpress.net")
    assert sum(1 for e in store.peek_events() if e["type"] == "domain_query") == 1


def test_no_collection_without_tray_icon(tmp_path):
    """F5.9: không có biểu tượng khay → không ghi sự kiện nào."""
    store = LocalStore(tmp_path / "e.db")
    rec = EventRecorder(store, lambda: ("dev-1", 7), lambda: 3, lambda: 0.0, collecting_getter=lambda: False)
    assert rec.record("app_start", "notepad.exe") is None
    assert store.queue_size() == 0


def test_agent_bundled_categories_identical_to_server():
    a = (ROOT / "agent/ogk_agent/data/categories.csv").read_bytes()
    b = (ROOT / "server/data/categories.csv").read_bytes()
    assert a == b, "Chạy lại: copy server/data/categories.csv agent/ogk_agent/data/categories.csv"
