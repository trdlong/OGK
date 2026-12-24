"""DNS proxy cục bộ có lọc (F2.3) — nghe UDP + TCP trên 127.0.0.1:53 (service) hoặc :5353 (dev).

Luồng một truy vấn (xem sơ đồ M1 trong báo cáo):
    trình duyệt → stub resolver Windows → proxy này → DomainMatcher.decide()
        ├─ chặn       → trả A 127.0.0.1 (trang giải thích cục bộ) / AAAA rỗng + báo Tray (NT4)
        ├─ NXDOMAIN   → điểm cuối DoH, canary
        ├─ SafeSearch → phân giải tên máy an toàn ở thượng nguồn, trả A dưới tên gốc
        └─ cho phép   → chuyển tiếp lên DNS thượng nguồn (có timeout, cache theo TTL)

Không làm MITM, không đọc nội dung trang, chỉ thấy TÊN MIỀN.
"""
from __future__ import annotations

import logging
import select
import socket
import socketserver
import struct
import threading
import time
from collections.abc import Callable

from dnslib import AAAA, QTYPE, RCODE, RR, A, DNSRecord

from .categories import registrable_domain
from .matcher import Decision, DomainMatcher

log = logging.getLogger("ogk.dns")
BLOCK_TTL = 30
# Địa chỉ thật chỉ cho máy nhớ tối đa 1 phút: trình duyệt giữ bộ nhớ riêng mà OGK không xóa được, nên nếu để
# nguyên TTL gốc (có trang gần 1 giờ) thì bố mẹ chặn rồi con vẫn vào được rất lâu. OGK vẫn tự nhớ theo TTL gốc.
CLIENT_TTL_MAX = 60
# Thượng nguồn im lặng thì hỏi thêm máy kế tiếp sau UDP_STAGGER, và chuyển sang TCP sau UDP_PHASE. Hai mốc này giữ cho
# câu trả lời về trước 2 giây, là lúc nslookup và Windows coi như hết giờ.
UDP_STAGGER = 0.4
UDP_PHASE = 1.2


class DnsCache:
    """Cache phản hồi thượng nguồn theo TTL nhỏ nhất trong phản hồi (tối đa 1 giờ)."""

    def __init__(self, max_items: int = 5000):
        self._data: dict[tuple[str, int], tuple[float, bytes]] = {}
        self._lock = threading.Lock()
        self.max_items = max_items

    def get(self, key):
        with self._lock:
            item = self._data.get(key)
            if not item:
                return None
            exp, raw = item
            if exp < time.monotonic():
                self._data.pop(key, None)
                return None
            return raw

    def put(self, key, raw: bytes, ttl: int) -> None:
        if ttl <= 0:
            return
        with self._lock:
            if len(self._data) >= self.max_items:
                self._data.clear()
            self._data[key] = (time.monotonic() + min(ttl, 3600), raw)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()


class DnsResolver:
    """Logic xử lý truy vấn, tách khỏi phần mạng để test được bằng thượng nguồn giả lập."""

    def __init__(self, matcher: DomainMatcher, upstreams: list[tuple[str, int]], timeout: float = 2.0,
                 on_blocked: Callable[[str, Decision], None] | None = None,
                 on_allowed: Callable[[str], None] | None = None,
                 filtering_enabled: Callable[[], bool] = lambda: True,
                 on_answer: Callable[[str, list[str]], None] | None = None):
        self.matcher = matcher
        self.upstreams = upstreams
        self.timeout = timeout
        self.cache = DnsCache()
        self.on_blocked = on_blocked or (lambda sld, d: None)
        self.on_allowed = on_allowed or (lambda sld: None)
        self.filtering_enabled = filtering_enabled
        self.on_answer = on_answer or (lambda name, ips: None)  # địa chỉ thật vừa trả cho máy (để ngắt nếu bị chặn sau)

    # ---------- thượng nguồn ----------
    def forward(self, raw: bytes) -> bytes:
        """Hỏi thượng nguồn: UDP trước, không ai trả lời thì TCP. Máy vừa trả lời được hỏi đầu tiên ở lần sau.

        Vì sao cần cả hai: có lúc nhà mạng làm rơi gói UDP cổng 53 (của một tên miền, hoặc của cả một máy chủ DNS).
        Nếu chỉ chờ UDP lần lượt thì trang được phép vẫn chậm vài giây hoặc không mở được, con tưởng là bị chặn.
        """
        order = list(self.upstreams)
        reply = self._ask_udp(raw, order) or self._ask_tcp(raw, order)
        if reply is None:
            raise OSError("Không DNS thượng nguồn nào trả lời (đã thử cả UDP và TCP)")
        data, winner = reply
        if self.upstreams and self.upstreams[0] != winner:
            self.upstreams = [winner] + [u for u in order if u != winner]
        return data

    def _ask_udp(self, raw: bytes, order: list) -> tuple[bytes, tuple] | None:
        waiting: dict[socket.socket, tuple] = {}
        start, todo = time.monotonic(), list(order)
        end = start + min(self.timeout, UDP_PHASE)
        next_send = start
        try:
            while (now := time.monotonic()) < end and (todo or waiting):
                if todo and (now >= next_send or not waiting):
                    up = todo.pop(0)
                    next_send = now + UDP_STAGGER
                    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    waiting[s] = up
                    try:
                        s.connect(up)  # chỉ nhận gói từ đúng máy đã hỏi
                        s.send(raw)
                    except OSError:
                        waiting.pop(s)  # máy này không gửi được, bỏ qua
                        s.close()
                        continue
                until = min(end, next_send) if todo else end
                ready, _, _ = select.select(list(waiting), [], [], max(0.0, until - time.monotonic()))
                for s in ready:
                    try:
                        data = s.recv(4096)
                    except OSError:  # cổng đóng: Windows báo ConnectionReset ngay
                        waiting.pop(s)
                        s.close()
                        continue
                    if data[:2] == raw[:2]:
                        return data, waiting[s]
        finally:
            for s in waiting:
                s.close()
        return None

    def _ask_tcp(self, raw: bytes, order: list) -> tuple[bytes, tuple] | None:
        for up in order:
            try:
                with socket.create_connection(up, self.timeout) as s, s.makefile("rb") as f:
                    s.sendall(struct.pack("!H", len(raw)) + raw)
                    hdr = f.read(2)
                    if len(hdr) < 2:
                        continue
                    (length,) = struct.unpack("!H", hdr)
                    data = f.read(length)
                    if len(data) == length and data[:2] == raw[:2]:
                        return data, up
            except OSError:
                continue
        return None

    def _forward_cached(self, request: DNSRecord) -> DNSRecord:
        q = request.q
        key = (str(q.qname).lower(), q.qtype)
        cached = self.cache.get(key)
        if cached is not None:
            reply = DNSRecord.parse(cached)
            reply.header.id = request.header.id
            return self._cap_ttl(reply)
        raw = self.forward(request.pack())
        reply = DNSRecord.parse(raw)
        ttls = [rr.ttl for rr in reply.rr]
        self.cache.put(key, raw, min(ttls) if ttls else 30)
        return self._cap_ttl(reply)

    @staticmethod
    def _cap_ttl(reply: DNSRecord) -> DNSRecord:
        for rr in reply.rr:
            rr.ttl = min(rr.ttl, CLIENT_TTL_MAX)
        return reply

    def _resolve_a(self, host: str) -> list[str]:
        q = DNSRecord.question(host, "A")
        reply = self._forward_cached(q)
        return [str(rr.rdata) for rr in reply.rr if rr.rtype == QTYPE.A]

    # ---------- xử lý truy vấn ----------
    def handle(self, data: bytes) -> bytes:
        try:
            request = DNSRecord.parse(data)
        except Exception:
            return b""
        qname = str(request.q.qname).rstrip(".")
        qtype = request.q.qtype
        if not self.filtering_enabled():
            return self._safe_forward(request).pack()
        decision = self.matcher.decide(qname)
        sld = registrable_domain(decision_name(qname))
        reply = request.reply()
        if decision.action == "nxdomain":
            reply.header.rcode = RCODE.NXDOMAIN
            return reply.pack()
        if decision.action == "block":
            self.on_blocked(sld, decision)
            if qtype == QTYPE.A:
                reply.add_answer(RR(request.q.qname, QTYPE.A, rdata=A("127.0.0.1"), ttl=BLOCK_TTL))
            elif qtype == QTYPE.AAAA:
                reply.add_answer(RR(request.q.qname, QTYPE.AAAA, rdata=AAAA("::1"), ttl=BLOCK_TTL))
            return reply.pack()
        self.on_allowed(sld)
        if decision.action == "safesearch" and qtype in (QTYPE.A, QTYPE.AAAA):
            if qtype == QTYPE.AAAA:
                return reply.pack()  # chỉ trả IPv4 của máy SafeSearch → buộc đi đường an toàn
            try:
                ips = self._resolve_a(decision.target)
                self.on_answer(decision_name(qname), ips)
                for ip in ips:
                    reply.add_answer(RR(request.q.qname, QTYPE.A, rdata=A(ip), ttl=CLIENT_TTL_MAX))
            except OSError:
                reply.header.rcode = RCODE.SERVFAIL
            return reply.pack()
        answer = self._safe_forward(request)
        if qtype == QTYPE.A:
            self.on_answer(decision_name(qname), [str(rr.rdata) for rr in answer.rr if rr.rtype == QTYPE.A])
        return answer.pack()

    def _safe_forward(self, request: DNSRecord) -> DNSRecord:
        try:
            return self._forward_cached(request)
        except OSError:
            r = request.reply()
            r.header.rcode = RCODE.SERVFAIL
            return r


def decision_name(qname: str) -> str:
    from .matcher import normalize_name
    return normalize_name(qname)


class _UDPHandler(socketserver.BaseRequestHandler):
    def handle(self):
        data, sock = self.request
        resp = self.server.resolver.handle(data)
        if resp:
            sock.sendto(resp, self.client_address)


class _TCPHandler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            hdr = self.rfile.read(2)
            if len(hdr) < 2:
                return
            (length,) = struct.unpack("!H", hdr)
            data = self.rfile.read(length)
            resp = self.server.resolver.handle(data)
            if resp:
                self.wfile.write(struct.pack("!H", len(resp)) + resp)
        except OSError:
            pass


class _ThreadingUDP(socketserver.ThreadingUDPServer):
    daemon_threads = True
    allow_reuse_address = False


class _ThreadingTCP(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = False


class DnsProxy:
    """Chạy hai máy chủ UDP và TCP trong luồng nền."""

    def __init__(self, resolver: DnsResolver, host: str = "127.0.0.1", port: int = 5353):
        self.resolver = resolver
        self.host = host
        self.port = port
        self._servers: list[socketserver.BaseServer] = []

    def start(self) -> None:
        try:
            udp = _ThreadingUDP((self.host, self.port), _UDPHandler)
            tcp = _ThreadingTCP((self.host, self.port), _TCPHandler)
        except OSError as exc:
            raise RuntimeError(
                f"Không mở được cổng DNS {self.host}:{self.port} ({exc}). Có thể cổng đang bị chương trình "
                f"khác chiếm (ví dụ dịch vụ 'Internet Connection Sharing' hoặc một DNS khác). "
                f"Kiểm tra bằng lệnh: netstat -ano | findstr :{self.port} rồi dừng chương trình đó, "
                f"hoặc chạy chế độ dev (cổng 5353)."
            ) from exc
        for srv in (udp, tcp):
            srv.resolver = self.resolver
            threading.Thread(target=srv.serve_forever, name=f"ogk-dns-{type(srv).__name__}", daemon=True).start()
            self._servers.append(srv)
        log.info("DNS proxy nghe tại %s:%s (UDP+TCP)", self.host, self.port)

    def stop(self) -> None:
        for srv in self._servers:
            srv.shutdown()
            srv.server_close()
        self._servers.clear()
