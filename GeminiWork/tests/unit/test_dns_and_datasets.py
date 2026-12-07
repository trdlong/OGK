"""Unit tests for Appendix p.12 safe datasets, DNS Shield (UDP+TCP, SafeSearch, DoH, NT6), BlockPage & Path Filter."""
from __future__ import annotations

import csv
import socket
import struct
import urllib.request
from collections import Counter
from pathlib import Path

from dnslib import QTYPE, RCODE, DNSQuestion, DNSRecord

from guardagent.dns_shield import (
    QTYPE_HTTPS,
    QTYPE_SVCB,
    BlockPageServer,
    DnsPacketEngine,
    DnsShieldServer,
    DomainFilter,
    is_private_or_loopback,
    match_path_block,
    normalize_http_path,
)
from guardagent.policy_engine import ActivePolicy
from guardcore.policy_store import DEFAULT_POLICY_CONFIG

ROOT = Path(__file__).resolve().parents[2]


def _make_policy(extra_web: dict | None = None) -> ActivePolicy:
    body = {
        "version": 1,
        "child_id": 1,
        "rule_owner": "Mẹ Thảo",
        "safe_domains": ["tongdai111.vn", "moet.gov.vn", "chinhphu.vn"],
        **DEFAULT_POLICY_CONFIG,
    }
    if extra_web:
        body["web"] = {**body["web"], **extra_web}
    return ActivePolicy(body)


def test_appendix_p12_safe_datasets_exact_counts():
    safe50 = list(csv.DictReader((ROOT / "tests" / "datasets" / "safe_50_domains.csv").open(encoding="utf-8")))
    assert len(safe50) == 50
    counts = Counter(r["group"].strip().lower() for r in safe50)
    assert counts["education"] == 20
    assert counts["entertainment"] == 10
    assert counts["social"] == 8
    assert counts["games"] == 7
    assert counts["doh"] == 5

    sim10 = list(csv.DictReader((ROOT / "tests" / "datasets" / "simulated_10_blocked.csv").open(encoding="utf-8")))
    assert len(sim10) == 10
    assert all(r["domain"].endswith(".example") for r in sim10)

    cat = list(csv.DictReader((ROOT / "server" / "guardcore" / "data" / "domain_catalog.csv").open(encoding="utf-8")))
    assert len(cat) >= 200


def test_dns_filter_nt6_safesearch_doh_and_qtype_64_65():
    pol = _make_policy({"block": ["tongdai111.vn", "blocked-sim-01.example"]})
    flt = DomainFilter(pol)

    # NT6 overrides even an explicit parent block!
    assert flt.decide("tongdai111.vn").action == "allow"
    assert flt.decide("sub.moet.gov.vn").layer == "nt6"
    assert flt.decide("chinhphu.vn").layer == "nt6"

    # DoH canary & endpoints -> NXDOMAIN
    assert flt.decide("use-application-dns.net").action == "nxdomain"
    assert flt.decide("dns.google").action == "nxdomain"
    assert flt.decide("cloudflare-dns.com").action == "nxdomain"

    # Blocked domain -> A=127.0.0.1, AAAA=empty NOERROR (no IPv6 leak!)
    eng = DnsPacketEngine(flt, upstreams=[("127.0.0.1", 1)], timeout=0.2)
    ans_a = DNSRecord.parse(eng.process_query(DNSRecord.question("blocked-sim-01.example", "A").pack()))
    assert ans_a.header.rcode == RCODE.NOERROR
    assert str(ans_a.rr[0].rdata) == "127.0.0.1"

    ans_aaaa = DNSRecord.parse(eng.process_query(DNSRecord.question("blocked-sim-01.example", "AAAA").pack()))
    assert ans_aaaa.header.rcode == RCODE.NOERROR
    assert len(ans_aaaa.rr) == 0

    # SafeSearch: AAAA, SVCB(64), HTTPS(65) must return empty NOERROR so IPv6/HTTP3 cannot bypass SafeSearch
    for qt in (QTYPE.AAAA, QTYPE_SVCB, QTYPE_HTTPS):
        q = DNSRecord(q=DNSQuestion("www.google.com", qt))
        rep = DNSRecord.parse(eng.process_query(q.pack()))
        assert rep.header.rcode == RCODE.NOERROR
        assert len(rep.rr) == 0


def test_dns_shield_live_udp_and_tcp_and_blockpage():
    pol = _make_policy({"block": ["blocked-sim-01.example"]})
    flt = DomainFilter(pol)
    eng = DnsPacketEngine(flt, upstreams=[("127.0.0.1", 1)], timeout=0.2)

    # Find free port
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        dns_port = s.getsockname()[1]

    srv = DnsShieldServer(eng, host="127.0.0.1", port=dns_port)
    srv.start()
    try:
        wire = DNSRecord.question("blocked-sim-01.example", "A").pack()
        # UDP test
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as u:
            u.settimeout(2.0)
            u.sendto(wire, ("127.0.0.1", dns_port))
            data, _ = u.recvfrom(4096)
        assert str(DNSRecord.parse(data).rr[0].rdata) == "127.0.0.1"

        # TCP test
        with socket.create_connection(("127.0.0.1", dns_port), timeout=2.0) as t:
            t.sendall(struct.pack("!H", len(wire)) + wire)
            n = struct.unpack("!H", t.recv(2))[0]
            data_t = t.recv(n)
        assert str(DNSRecord.parse(data_t).rr[0].rdata) == "127.0.0.1"
    finally:
        srv.stop()

    # BlockPageServer NT4 HTML + XSS escape check
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        bp_port = s.getsockname()[1]

    bp = BlockPageServer(lambda _h: "Lý do <script>alert(1)</script> từ phụ huynh", port=bp_port)
    bp.start()
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{bp_port}/", headers={"Host": "blocked-sim-01.example"})
        try:
            urllib.request.urlopen(req, timeout=2.0)
            assert False, "Expected HTTP 403 block page"
        except urllib.error.HTTPError as err:
            assert err.code == 403
            body = err.read().decode("utf-8")
            assert "tongdai111.vn" in body
            assert "<script>" not in body
            assert "&lt;script&gt;" in body
    finally:
        bp.stop()


def test_http_path_normalization_and_anti_ssrf():
    assert normalize_http_path("/shorts/../Shorts/%76id") == "/shorts/vid"
    assert match_path_block("www.youtube.com", "/shorts/abc", ["youtube.com/shorts"]) == "youtube.com/shorts"
    assert match_path_block("www.youtube.com", "/watch?v=123", ["youtube.com/shorts"]) is None
    assert is_private_or_loopback("127.0.0.1") is True
    assert is_private_or_loopback("192.168.1.5") is True
    assert is_private_or_loopback("169.254.169.254") is True
    assert is_private_or_loopback("olm.vn") is False
