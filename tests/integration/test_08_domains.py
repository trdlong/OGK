"""Kịch bản tích hợp 8 — bộ 50 tên miền qua DNS proxy THẬT (UDP + TCP), thượng nguồn giả lập.

Chỉ tiêu F2.3: chặn ≥ 95% tập cần chặn và 0 dương tính giả trên 20 miền giáo dục.
Kết quả ghi ra tests/results/domain_filter_results.csv (số liệu thật của lần chạy).
"""
from __future__ import annotations

import csv
import socket
import socketserver
import struct
import threading
from pathlib import Path

import pytest
from dnslib import QTYPE, RCODE, RR, A, DNSRecord

from ogk_agent.core.policy import Policy
from ogk_agent.dns.matcher import DomainMatcher
from ogk_agent.dns.proxy import DnsProxy, DnsResolver
from tests.conftest import free_port

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[2]
UPSTREAM_IP = "203.0.113.10"   # dải TEST-NET-3 (RFC 5737), không phải IP thật
SAFE_IPS = {"forcesafesearch.google.com": "203.0.113.20", "restrict.youtube.com": "203.0.113.21",
            "strict.bing.com": "203.0.113.22", "safe.duckduckgo.com": "203.0.113.23"}


class FakeUpstream(socketserver.ThreadingUDPServer):
    """DNS thượng nguồn giả: trả 203.0.113.x cho mọi tên — không cần Internet."""
    daemon_threads = True

    def __init__(self, port):
        class H(socketserver.BaseRequestHandler):
            def handle(self):
                data, sock = self.request
                req = DNSRecord.parse(data)
                rep = req.reply()
                name = str(req.q.qname).rstrip(".")
                if req.q.qtype == QTYPE.A:
                    rep.add_answer(RR(req.q.qname, QTYPE.A, rdata=A(SAFE_IPS.get(name, UPSTREAM_IP)), ttl=60))
                sock.sendto(rep.pack(), self.client_address)
        super().__init__(("127.0.0.1", port), H)


def _policy_body() -> dict:
    from server.app.services.categories import load_categories
    from server.app.services.policy_service import DEFAULT_SETTINGS
    from server.app.services.safelist import SAFE_DOMAINS
    body = dict(DEFAULT_SETTINGS)
    body.update({"version": 1, "rule_owner": "Mẹ", "safe_domains": list(SAFE_DOMAINS),
                 "domain_categories": load_categories()})
    return body


def _query_udp(port: int, name: str, qtype: str = "A") -> DNSRecord:
    q = DNSRecord.question(name, qtype)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(3)
        s.sendto(q.pack(), ("127.0.0.1", port))
        return DNSRecord.parse(s.recvfrom(4096)[0])


def _query_tcp(port: int, name: str) -> DNSRecord:
    q = DNSRecord.question(name, "A").pack()
    with socket.create_connection(("127.0.0.1", port), timeout=3) as s:
        s.sendall(struct.pack("!H", len(q)) + q)
        n = struct.unpack("!H", s.recv(2))[0]
        return DNSRecord.parse(s.recv(n))


def _is_blocked(reply: DNSRecord) -> bool:
    if reply.header.rcode == RCODE.NXDOMAIN:
        return True
    ips = [str(rr.rdata) for rr in reply.rr if rr.rtype == QTYPE.A]
    return ips == ["127.0.0.1"]


@pytest.fixture
def dns_env():
    up_port = free_port()
    upstream = FakeUpstream(up_port)
    threading.Thread(target=upstream.serve_forever, daemon=True).start()
    state = {"games_exhausted": False}
    blocked_log = []
    matcher = DomainMatcher(Policy(_policy_body()), games_exhausted=lambda: state["games_exhausted"])
    resolver = DnsResolver(matcher, [("127.0.0.1", up_port)], 2.0,
                           on_blocked=lambda sld, d: blocked_log.append((sld, d.reason)))
    port = free_port()
    proxy = DnsProxy(resolver, "127.0.0.1", port)
    proxy.start()
    yield port, state, blocked_log
    proxy.stop()
    upstream.shutdown()
    upstream.server_close()


def test_8_fifty_domains(dns_env):
    port, state, blocked_log = dns_env
    rows = list(csv.DictReader((ROOT / "tests/data/test_domains.csv").open(encoding="utf-8")))
    sim = list(csv.DictReader((ROOT / "tests/data/simulated_blocked_domains.csv").open(encoding="utf-8")))
    results = []
    for scenario in ("default", "games_exhausted"):
        state["games_exhausted"] = scenario == "games_exhausted"
        for r in rows + sim:
            blocked = _is_blocked(_query_udp(port, r["domain"]))
            expected = r.get(f"expected_{scenario}") or r["expected_default"]
            results.append({"scenario": scenario, "domain": r["domain"], "group": r["group"],
                            "expected": expected, "blocked": blocked})

    out = ROOT / "tests/results/domain_filter_results.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["scenario", "domain", "group", "expected", "blocked"])
        w.writeheader()
        w.writerows(results)

    ex = [r for r in results if r["scenario"] == "games_exhausted"]
    must_block = [r for r in ex if r["expected"] == "block"]
    rate = sum(r["blocked"] for r in must_block) / len(must_block)
    edu_fp = [r["domain"] for r in results if r["group"] == "education" and r["blocked"]]
    ent_fp = [r["domain"] for r in results if r["group"] == "entertainment" and r["blocked"]]
    games_default = [r for r in results if r["scenario"] == "default" and r["group"] == "games"]
    print(f"Tỉ lệ chặn tập cần chặn: {rate:.1%} ({sum(r['blocked'] for r in must_block)}/{len(must_block)}); "
          f"dương tính giả giáo dục: {len(edu_fp)}")
    assert rate >= 0.95
    assert edu_fp == []
    assert ent_fp == []
    assert not any(r["blocked"] for r in games_default)  # còn ngân sách → trò chơi được mở
    assert blocked_log and all(reason for _sld, reason in blocked_log)  # luôn có lời giải thích (NT4)


def test_tcp_and_safesearch_and_aaaa(dns_env):
    port, _state, _ = dns_env
    assert _is_blocked(_query_tcp(port, "www.facebook.com"))           # TCP cũng lọc
    assert not _is_blocked(_query_tcp(port, "olm.vn"))
    r = _query_udp(port, "www.google.com")
    assert [str(x.rdata) for x in r.rr] == [SAFE_IPS["forcesafesearch.google.com"]]  # F2.5
    assert str(r.rr[0].rname).rstrip(".") == "www.google.com"
    r = _query_udp(port, "www.youtube.com")
    assert [str(x.rdata) for x in r.rr] == [SAFE_IPS["restrict.youtube.com"]]
    assert _query_udp(port, "use-application-dns.net").header.rcode == RCODE.NXDOMAIN  # F2.6 canary
    aaaa = _query_udp(port, "www.facebook.com", "AAAA")
    assert [str(x.rdata) for x in aaaa.rr] == ["::1"]


def test_port_in_use_gives_vietnamese_error(dns_env):
    port, _s, _b = dns_env
    from ogk_agent.dns.matcher import DomainMatcher as M
    with pytest.raises(RuntimeError) as exc:
        DnsProxy(DnsResolver(M(Policy({"version": 1})), [("127.0.0.1", 9)]), "127.0.0.1", port).start()
    assert "Không mở được cổng DNS" in str(exc.value) and "netstat" in str(exc.value)
