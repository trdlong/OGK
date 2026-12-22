"""Chặn trang đang được máy nhớ địa chỉ và báo lại khi em mở lại trang bị chặn (F2.3, NT4).

Lỗi gặp khi tập demo ngày 22/12/2026: bố mẹ chặn rồi mà con vẫn vào được vì Windows/trình duyệt còn nhớ địa chỉ
thật, và mở lại lần hai, lần ba thì không thấy OGK báo gì.
"""
from __future__ import annotations

import socket
import ssl
import urllib.request

import pytest
from dnslib import QTYPE, RR, A, DNSRecord

from ogk_agent.core.policy import Policy
from ogk_agent.dns.blockpage import BlockPageServer
from ogk_agent.dns.matcher import DomainMatcher
from ogk_agent.dns.proxy import CLIENT_TTL_MAX, DnsResolver
from ogk_agent.dns.tls_notice import TlsNoticeServer, parse_sni
from tests.integration.helpers import free_port, make_agent, wait_until

BLOCKED = "example.com"


def _policy(*block: str) -> Policy:
    return Policy({"version": 1, "rule_owner": "Mẹ", "domain_categories": {},
                   "web": {"categories": {"uncategorized": "allow"}, "allow": [], "block": list(block),
                           "safesearch": True, "school_portals": []}})


def test_allowed_answer_is_remembered_at_most_one_minute():
    r = DnsResolver(DomainMatcher(_policy()), [])
    calls = []

    def upstream(raw: bytes) -> bytes:
        calls.append(1)
        q = DNSRecord.parse(raw)
        reply = q.reply()
        reply.add_answer(RR(q.q.qname, QTYPE.A, rdata=A("192.0.2.10"), ttl=3444))
        return reply.pack()

    r.forward = upstream
    for _ in range(2):  # lần đầu từ thượng nguồn, lần hai từ bộ nhớ của OGK
        reply = DNSRecord.parse(r.handle(DNSRecord.question("allowed.test").pack()))
        assert str(reply.rr[0].rdata) == "192.0.2.10"
        assert reply.rr[0].ttl == CLIENT_TTL_MAX == 60
    assert len(calls) == 1  # OGK vẫn nhớ theo TTL gốc nên không hỏi thượng nguồn nhiều hơn trước


@pytest.fixture()
def agent(tmp_path):
    a = make_agent("https://localhost:1", tmp_path, "0" * 64)
    a.clock_now = 1000.0
    a.mono = lambda: a.clock_now
    a.matcher.update_policy(_policy(BLOCKED))
    yield a
    a.shutdown()


def _notes(agent) -> list[str]:
    return [n["domain"] for n in agent.notifications if n["kind"] == "blocked_domain"]


def test_reopening_blocked_page_notifies_again(agent):
    decision = agent.matcher.decide(BLOCKED)
    agent.on_domain_blocked(BLOCKED, decision)      # truy vấn DNS của lần mở đầu
    agent.on_block_page_visit("www." + BLOCKED)     # yêu cầu HTTP của cùng lần mở đó
    assert _notes(agent) == [BLOCKED]
    for i in (2, 3):                                # mở lại: trình duyệt không hỏi DNS nữa
        agent.clock_now += 10
        agent.on_block_page_visit(BLOCKED)
        assert _notes(agent) == [BLOCKED] * i
    agent.clock_now += 1                            # bấm tải lại liên tiếp → không báo dồn
    agent.on_block_page_visit(BLOCKED)
    assert len(_notes(agent)) == 3


def test_block_page_visit_ignores_domains_not_blocked(agent):
    agent.on_block_page_visit("localhost")
    agent.on_block_page_visit("allowed.test")
    assert _notes(agent) == []


def test_block_page_reports_only_page_opens():
    port, seen = free_port(), []
    srv = BlockPageServer(port, lambda d: "Mẹ đã chặn", on_visit=seen.append)
    srv.start()
    try:
        for path, accept in (("/", "text/html,application/xhtml+xml"), ("/favicon.ico", "image/avif,image/webp,*/*")):
            req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers={"Host": BLOCKED, "Accept": accept})
            with urllib.request.urlopen(req, timeout=5) as res:
                assert "Mẹ đã chặn" in res.read().decode("utf-8")
    finally:
        srv.stop()
    assert seen == [BLOCKED]


def test_new_policy_flushes_windows_dns_cache(agent, monkeypatch):
    from ogk_agent import runtime
    calls = []
    monkeypatch.setattr(agent.platform, "flush_dns_cache", lambda: calls.append(1))
    body = dict(_policy(BLOCKED).body, version=agent.policy.version + 1)
    monkeypatch.setattr(runtime, "verify_envelope", lambda env, *a: env["body"])
    assert agent.apply_envelope({"body": body})
    assert calls == [1]
    assert agent.apply_envelope({"body": body})  # cùng phiên bản → không xóa lại
    assert calls == [1]


def test_https_visit_is_seen_and_refused_without_decrypting():
    """Trình duyệt luôn thử https trước: phải biết em mở trang nào mà không cần chứng chỉ giả (C1)."""
    port, seen = free_port(), []
    srv = TlsNoticeServer(port, seen.append)
    srv.start()
    try:
        for i in (1, 2):  # lần mở thứ hai cũng phải thấy
            with socket.create_connection(("127.0.0.1", port), timeout=5) as raw, pytest.raises(ssl.SSLError):
                ssl.create_default_context().wrap_socket(raw, server_hostname="www." + BLOCKED)
            wait_until(lambda: len(seen) == i, timeout=5)
        with socket.create_connection(("127.0.0.1", port), timeout=5) as raw:  # không phải TLS → bỏ qua, không treo
            raw.sendall(b"GET / HTTP/1.1\r\n\r\n")
            assert raw.recv(64)[:1] == b"\x15"
    finally:
        srv.stop()
    assert seen == ["www." + BLOCKED] * 2


@pytest.mark.parametrize("bad", [b"", b"\x01", b"\x02" + b"\x00" * 60, b"\x01" + b"\xff" * 60])
def test_malformed_client_hello_is_ignored(bad):
    assert parse_sni(bad) is None


def test_https_listener_only_with_standard_ports():
    from ogk_agent.config import AgentConfig
    assert AgentConfig(block_port=80).tls_notice_port == 443
    assert AgentConfig().tls_notice_port == 0  # chế độ dev không chiếm cổng 443 của máy đang phát triển
