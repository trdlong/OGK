"""F2.3, M5: DNS thượng nguồn chập chờn thì trang được phép vẫn mở được và không phải chờ lâu."""
from __future__ import annotations

import socket
import struct
import threading
import time

import pytest
from dnslib import QTYPE, RR, A, DNSRecord

from ogk_agent.core.policy import Policy
from ogk_agent.dns.matcher import DomainMatcher
from ogk_agent.dns.proxy import DnsResolver

IP = "203.0.113.7"


def _answer(raw: bytes) -> bytes:
    q = DNSRecord.parse(raw)
    r = q.reply()
    r.add_answer(RR(q.q.qname, QTYPE.A, rdata=A(IP), ttl=0))  # ttl 0: không cho OGK dùng bộ nhớ tạm
    return r.pack()


@pytest.fixture
def upstream():
    """Tạo DNS giả ở 127.0.0.1; udp=False thì nhận câu hỏi UDP nhưng im lặng, giống gói bị rơi giữa đường."""
    opened, asked = [], []

    def make(udp: bool, tcp: bool):
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        t = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        for _ in range(20):  # cổng TCP trùng số với cổng UDP có thể đang bận, chọn cổng khác
            u.bind(("127.0.0.1", 0))
            try:
                t.bind(u.getsockname())
                break
            except OSError:
                u.close()
                u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        addr = u.getsockname()
        opened.extend((u, t))

        def run_udp():
            while True:
                try:
                    data, peer = u.recvfrom(4096)
                except OSError:
                    return
                asked.append((addr, "udp"))
                if udp:
                    u.sendto(_answer(data), peer)

        def run_tcp():
            while True:
                try:
                    c, _ = t.accept()
                except OSError:
                    return
                with c:
                    data = c.recv(4096)
                    asked.append((addr, "tcp"))
                    out = _answer(data[2:])
                    c.sendall(struct.pack("!H", len(out)) + out)

        threading.Thread(target=run_udp, daemon=True).start()
        if tcp:
            t.listen()
            threading.Thread(target=run_tcp, daemon=True).start()
        return addr

    make.asked = asked
    yield make
    for s in opened:
        s.close()


def _ask(r: DnsResolver, name: str) -> tuple[list[str], float]:
    t = time.monotonic()
    out = DNSRecord.parse(r.handle(DNSRecord.question(name).pack()))
    return [str(rr.rdata) for rr in out.rr], time.monotonic() - t


def test_silent_upstream_is_skipped_and_remembered(upstream):
    dead, good = upstream(udp=False, tcp=False), upstream(udp=True, tcp=False)
    r = DnsResolver(DomainMatcher(Policy({"version": 1})), [dead, good])
    ips, first = _ask(r, "olm.vn")
    assert ips == [IP] and first < 1.0  # trước đây phải chờ đủ 2 giây
    upstream.asked.clear()
    ips, second = _ask(r, "vnexpress.net")
    assert ips == [IP] and second < 0.3
    assert upstream.asked == [(good, "udp")]  # hỏi thẳng máy còn sống, không đợi máy hỏng


def test_falls_back_to_tcp_when_udp_is_dropped(upstream):
    ups = [upstream(udp=False, tcp=True), upstream(udp=False, tcp=True)]
    r = DnsResolver(DomainMatcher(Policy({"version": 1})), ups)
    ips, took = _ask(r, "example.com")
    assert ips == [IP]  # trước đây là SERVFAIL: trang được phép mà không mở được
    assert took < 2.0  # nslookup bỏ cuộc sau 2 giây
