"""Local DNS Shield (UDP + TCP), SafeSearch (incl. QTYPE 64/65), DoH Guard, Dual-Stack Block Page & HTTP Path Filter."""
from __future__ import annotations

import csv
import html
import ipaddress
import logging
import posixpath
import socket
import socketserver
import struct
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

import tldextract
from dnslib import DNSError, QTYPE, RCODE, RR, A, DNSRecord

from .policy_engine import ActivePolicy

log = logging.getLogger("guardagent.dns")
_TLDX = tldextract.TLDExtract(suffix_list_urls=())
CATALOG_PATH = Path(__file__).resolve().parent / "data" / "domain_catalog.csv"

QTYPE_SVCB = 64
QTYPE_HTTPS = 65
DOH_CANARY = "use-application-dns.net"
DOH_HOSTS = frozenset({
    "dns.google", "dns.google.com", "cloudflare-dns.com", "mozilla.cloudflare-dns.com",
    "dns.quad9.net", "doh.opendns.com", "dns.adguard-dns.com", "dns.nextdns.io",
    "doh.cleanbrowsing.org", "dns.alidns.com", "doh.pub",
})
SAFESEARCH_TARGETS = {
    "google.com": "forcesafesearch.google.com",
    "www.google.com": "forcesafesearch.google.com",
    "google.com.vn": "forcesafesearch.google.com",
    "www.google.com.vn": "forcesafesearch.google.com",
    "bing.com": "strict.bing.com",
    "www.bing.com": "strict.bing.com",
    "duckduckgo.com": "safe.duckduckgo.com",
    "www.duckduckgo.com": "safe.duckduckgo.com",
    "youtube.com": "restrictmoderate.youtube.com",
    "www.youtube.com": "restrictmoderate.youtube.com",
    "m.youtube.com": "restrictmoderate.youtube.com",
}
CAT_LABELS = {
    "education": "Học tập & Tra cứu",
    "entertainment": "Giải trí",
    "social": "Mạng xã hội",
    "games": "Trò chơi",
    "inappropriate": "Không phù hợp lứa tuổi",
    "uncategorized": "Chưa phân loại",
}


def norm_host(raw: str) -> str:
    h = (raw or "").strip().rstrip(".").lower()
    if not h:
        return ""
    try:
        return h.encode("idna").decode("ascii")
    except UnicodeError:
        return h


def suffixes_of(host: str) -> list[str]:
    parts = [p for p in host.split(".") if p]
    return [".".join(parts[i:]) for i in range(len(parts))]


def second_level_domain(host: str) -> str:
    ext = _TLDX(host)
    if ext.domain and ext.suffix:
        return f"{ext.domain}.{ext.suffix}".lower()
    return host.lower()


@dataclass
class DnsVerdict:
    action: str  # allow | block | nxdomain | safesearch
    layer: str   # nt6 | server | pause | parent_allow | parent_block | doh | canary | category
    reason: str = ""
    category: str = ""
    target: str = ""

    @property
    def is_blocked(self) -> bool:
        return self.action in ("block", "nxdomain") and self.layer not in ("canary", "doh")


class DomainFilter:
    def __init__(
        self,
        policy: ActivePolicy,
        *,
        server_hosts: set[str] | None = None,
        paused_fn: Callable[[], bool] = lambda: False,
        group_exhausted_fn: Callable[[str], bool] = lambda _g: False,
    ):
        self.server_hosts = {norm_host(h) for h in (server_hosts or set()) if h}
        self.paused_fn = paused_fn
        self.group_exhausted_fn = group_exhausted_fn
        self._catalog: dict[str, str] = {}
        self._load_bundled_catalog()
        self.apply_policy(policy)

    def _load_bundled_catalog(self) -> None:
        if CATALOG_PATH.exists():
            with CATALOG_PATH.open("r", encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    d = norm_host(row.get("domain", ""))
                    c = (row.get("category") or "").strip().lower()
                    if d and c:
                        self._catalog[d] = c

    def apply_policy(self, policy: ActivePolicy) -> None:
        web = policy.body.get("web", {})
        self.owner = policy.guardian_name
        self.safe = {norm_host(d) for d in policy.safe_domains()}
        self.allow = {norm_host(d) for d in web.get("allow", []) if d}
        self.block = {norm_host(d) for d in web.get("block", []) if d}
        self.cat_rules = dict(web.get("categories", {}))
        self.cat_rules["inappropriate"] = "block"
        self.safesearch = bool(web.get("safesearch", True))
        merged = dict(self._catalog)
        for d, c in (policy.body.get("domain_categories") or {}).items():
            merged[norm_host(d)] = c
        self._index = merged

    def category_of(self, host: str) -> str:
        for suf in suffixes_of(host):
            if suf in self._index:
                return self._index[suf]
        return "uncategorized"

    def decide(self, raw: str) -> DnsVerdict:
        host = norm_host(raw)
        if not host:
            return DnsVerdict("allow", "empty")
        if host == DOH_CANARY or host.endswith("." + DOH_CANARY):
            return DnsVerdict("nxdomain", "canary", "Chuyển trình duyệt sang DNS cục bộ")
        if host in self.server_hosts:
            return DnsVerdict("allow", "server")
        if any(s in self.safe for s in suffixes_of(host)):
            return self._wrap_safesearch(host, DnsVerdict("allow", "nt6", "Trang an toàn vĩnh viễn NT6"))
        if self.paused_fn():
            return DnsVerdict("allow", "pause")
        if any(s in self.allow for s in suffixes_of(host)):
            return self._wrap_safesearch(host, DnsVerdict("allow", "parent_allow"))
        for s in suffixes_of(host):
            if s in self.block:
                return DnsVerdict("block", "parent_block", f"{self.owner} đã đặt quy tắc tạm khóa {s}.", self.category_of(host))
        if any(s in DOH_HOSTS for s in suffixes_of(host)):
            return DnsVerdict("nxdomain", "doh", "Chặn điểm cuối DoH để bộ lọc DNS hoạt động nhất quán")

        cat = self.category_of(host)
        act = self.cat_rules.get(cat, "allow")
        lbl = CAT_LABELS.get(cat, cat)
        if act == "block":
            return DnsVerdict("block", "category", f"Trang thuộc nhóm “{lbl}”. {self.owner} đang tạm khóa nhóm này.", cat)
        if act == "budget" and self.group_exhausted_fn(cat):
            return DnsVerdict("block", "category", f"Hôm nay em đã dùng hết ngân sách cho nhóm “{lbl}”.", cat)
        return self._wrap_safesearch(host, DnsVerdict("allow", "category", "", cat))

    def _wrap_safesearch(self, host: str, verdict: DnsVerdict) -> DnsVerdict:
        if verdict.action == "allow" and self.safesearch and host in SAFESEARCH_TARGETS:
            return DnsVerdict("safesearch", verdict.layer, "Cưỡng chế SafeSearch", verdict.category, SAFESEARCH_TARGETS[host])
        return verdict


class DnsPacketEngine:
    def __init__(
        self,
        flt: DomainFilter,
        upstreams: list[tuple[str, int]],
        *,
        timeout: float = 2.0,
        on_block: Callable[[str, DnsVerdict], None] | None = None,
        on_allow: Callable[[str], None] | None = None,
        enabled_fn: Callable[[], bool] = lambda: True,
    ):
        self.flt = flt
        self.upstreams = upstreams
        self.timeout = timeout
        self.on_block = on_block or (lambda _sld, _v: None)
        self.on_allow = on_allow or (lambda _sld: None)
        self.enabled_fn = enabled_fn
        self._cache: dict[tuple[str, int, int], tuple[float, float, bytes]] = {}
        self._lock = threading.Lock()

    def clear_cache(self) -> None:
        with self._lock:
            self._cache.clear()

    def _forward(self, raw: bytes, txid: int) -> bytes:
        last_err: Exception | None = None
        for host, port in self.upstreams:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                    s.sendto(raw, (host, port))
                    deadline = time.monotonic() + self.timeout
                    while True:
                        rem = deadline - time.monotonic()
                        if rem <= 0:
                            raise TimeoutError("DNS upstream timeout")
                        s.settimeout(rem)
                        data, sender = s.recvfrom(4096)
                        if sender[0] != host or sender[1] != port or len(data) < 2:
                            continue
                        if struct.unpack("!H", data[:2])[0] != txid:
                            continue
                        return data
            except OSError as exc:
                last_err = exc
        raise OSError(f"No DNS upstream responded: {last_err}")

    def _cached_forward(self, req: DNSRecord) -> DNSRecord:
        key = (str(req.q.qname).lower(), int(req.q.qtype), int(req.q.qclass))
        now = time.monotonic()
        with self._lock:
            hit = self._cache.get(key)
            if hit and hit[1] > now:
                rep = DNSRecord.parse(hit[2])
                rep.header.id = req.header.id
                elapsed = max(0, int(now - hit[0]))
                for rr in rep.rr:
                    rr.ttl = max(1, rr.ttl - elapsed)
                return rep
        raw = self._forward(req.pack(), req.header.id)
        rep = DNSRecord.parse(raw)
        if rep.header.rcode in (RCODE.NOERROR, RCODE.NXDOMAIN):
            ttls = [rr.ttl for rr in rep.rr]
            ttl = min(ttls) if ttls else 30
            with self._lock:
                if len(self._cache) >= 4096:
                    self._cache.clear()
                self._cache[key] = (now, now + min(ttl, 1800), raw)
        return rep

    def process_query(self, raw: bytes) -> bytes:
        try:
            req = DNSRecord.parse(raw)
        except Exception:
            return b""
        if not req.questions:
            return b""
        qname = str(req.q.qname).rstrip(".")
        qtype = int(req.q.qtype)
        reply = req.reply()

        if not self.enabled_fn():
            try:
                return self._cached_forward(req).pack()
            except (OSError, DNSError):
                reply.header.rcode = RCODE.SERVFAIL
                return reply.pack()

        verdict = self.flt.decide(qname)
        sld = second_level_domain(norm_host(qname))

        if verdict.action == "nxdomain":
            reply.header.rcode = RCODE.NXDOMAIN
            return reply.pack()

        if verdict.action == "block":
            self.on_block(sld, verdict)
            if qtype == QTYPE.A:
                reply.add_answer(RR(req.q.qname, QTYPE.A, rdata=A("127.0.0.1"), ttl=30))
            # Empty NOERROR for AAAA/HTTPS/SVCB ensures browser connects to IPv4 BlockPageServer!
            return reply.pack()

        if verdict.layer not in ("pause", "server", "empty"):
            self.on_allow(sld)

        if verdict.action == "safesearch":
            # Block IPv6 & HTTP/3 QUIC HTTPS/SVCB bypass so SafeSearch A record is strictly honored!
            if qtype in (QTYPE.AAAA, QTYPE_HTTPS, QTYPE_SVCB):
                return reply.pack()
            if qtype == QTYPE.A:
                try:
                    sub = self._cached_forward(DNSRecord.question(verdict.target, "A"))
                    for rr in sub.rr:
                        if rr.rtype == QTYPE.A:
                            reply.add_answer(RR(req.q.qname, QTYPE.A, rdata=A(str(rr.rdata)), ttl=300))
                except (OSError, DNSError):
                    reply.header.rcode = RCODE.SERVFAIL
                return reply.pack()

        try:
            return self._cached_forward(req).pack()
        except (OSError, DNSError):
            reply.header.rcode = RCODE.SERVFAIL
            return reply.pack()


class DnsShieldServer:
    def __init__(self, engine: DnsPacketEngine, host: str = "127.0.0.1", port: int = 15353):
        self.engine = engine
        self.host = host
        self.port = port
        self._udp: socketserver.ThreadingUDPServer | None = None
        self._tcp: socketserver.ThreadingTCPServer | None = None

    def start(self) -> None:
        eng = self.engine

        class _UDP(socketserver.BaseRequestHandler):
            def handle(self):
                data, sock = self.request
                ans = eng.process_query(data)
                if ans:
                    sock.sendto(ans, self.client_address)

        class _TCP(socketserver.BaseRequestHandler):
            def handle(self):
                self.request.settimeout(5.0)
                while True:
                    hdr = self._read_exact(2)
                    if not hdr:
                        return
                    (length,) = struct.unpack("!H", hdr)
                    if length <= 0 or length > 65535:
                        return
                    payload = self._read_exact(length)
                    if not payload:
                        return
                    ans = eng.process_query(payload)
                    if ans:
                        self.request.sendall(struct.pack("!H", len(ans)) + ans)

            def _read_exact(self, n: int) -> bytes:
                buf = b""
                while len(buf) < n:
                    chunk = self.request.recv(n - len(buf))
                    if not chunk:
                        return b""
                    buf += chunk
                return buf

        socketserver.ThreadingUDPServer.allow_reuse_address = True
        socketserver.ThreadingTCPServer.allow_reuse_address = True
        self._udp = socketserver.ThreadingUDPServer((self.host, self.port), _UDP)
        try:
            self._tcp = socketserver.ThreadingTCPServer((self.host, self.port), _TCP)
        except OSError:
            self._udp.server_close()
            self._udp = None
            raise
        threading.Thread(target=self._udp.serve_forever, daemon=True, name="dns-udp").start()
        threading.Thread(target=self._tcp.serve_forever, daemon=True, name="dns-tcp").start()

    def stop(self) -> None:
        for srv in (self._udp, self._tcp):
            if srv:
                srv.shutdown()
                srv.server_close()


# ---------- Friendly Dual-Stack NT4 Block Page (Warm Ivory & Indigo) ----------
BLOCK_HTML = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OpenGuard Kids — Trang này đang tạm nghỉ</title>
<style>
  body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#FAF7F2;color:#181C2E;
       font-family:'Segoe UI',system-ui,sans-serif;padding:24px}}
  .card{{max-width:540px;background:#FFF;border:1px solid #E5DFD5;border-radius:20px;padding:28px 30px;
         box-shadow:0 16px 40px rgba(39,52,105,.09)}}
  .pill{{display:inline-block;background:#EEF1FA;color:#273469;font-weight:700;font-size:13px;
         padding:5px 12px;border-radius:999px;margin-bottom:10px}}
  h1{{margin:0 0 8px;font-size:24px;color:#273469}}
  p{{line-height:1.6;color:#474E68}}
  .box{{background:#FAF7F2;border-left:4px solid #E05A47;padding:12px 16px;border-radius:10px;margin:16px 0}}
  .em{{margin-top:18px;padding-top:14px;border-top:1px solid #EAE4DB;font-size:13px;color:#2E7D5B;font-weight:600}}
</style></head>
<body><div class="card">
  <span class="pill">🛡️ OpenGuard Kids — Minh bạch NT4</span>
  <h1>Trang {domain} đang tạm nghỉ</h1>
  <div class="box"><strong>Lý do:</strong> {reason}</div>
  <p>Nếu em cần trang này để học tập hoặc nghĩ trang bị chặn nhầm, hãy nhấp vào biểu tượng
     <strong>OpenGuard Kids</strong> ở góc phải thanh tác vụ và chọn <em>“Em nghĩ trang này bị chặn nhầm”</em> để nhắn bố mẹ nhé!</p>
  <div class="em">☎ Kênh hỗ trợ khẩn cấp NT6 luôn mở: 111 (Bảo vệ Trẻ em) · 113 · 114 · 115 · tongdai111.vn</div>
</div></body></html>"""


class BlockPageServer:
    def __init__(self, reason_lookup: Callable[[str], str], port: int = 18080):
        self.reason_lookup = reason_lookup
        self.port = port
        self._servers: list[ThreadingHTTPServer] = []

    def start(self) -> None:
        lookup = self.reason_lookup

        class _Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                host = norm_host((self.headers.get("Host") or "").split(":")[0]) or "trang-web"
                reason = lookup(host) or "Trang này đang nằm trong danh sách tạm khóa theo quy tắc gia đình."
                body = BLOCK_HTML.format(domain=html.escape(host), reason=html.escape(reason)).encode("utf-8")
                self.send_response(403)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                return

        ThreadingHTTPServer.allow_reuse_address = True
        srv4 = ThreadingHTTPServer(("127.0.0.1", self.port), _Handler)
        self._servers.append(srv4)
        threading.Thread(target=srv4.serve_forever, daemon=True, name="blockpage-v4").start()
        try:
            class _V6(ThreadingHTTPServer):
                address_family = socket.AF_INET6

            srv6 = _V6(("::1", self.port), _Handler)
            self._servers.append(srv6)
            threading.Thread(target=srv6.serve_forever, daemon=True, name="blockpage-v6").start()
        except OSError:
            pass

    def stop(self) -> None:
        for s in self._servers:
            s.shutdown()
            s.server_close()
        self._servers.clear()


# ---------- Path Normalization & Anti-SSRF Helpers for Optional HTTP Proxy (F2.8) ----------
def normalize_http_path(path: str) -> str:
    dec = unquote(path or "/").lower()
    norm = posixpath.normpath(dec)
    return norm if norm.startswith("/") else "/" + norm


def match_path_block(host: str, path: str, rules: list[str]) -> str | None:
    nh = norm_host(host)
    np = normalize_http_path(path)
    sufs = set(suffixes_of(nh))
    for rule in rules:
        dom, sep, pref = rule.partition("/")
        cp = pref.strip("/").lower()
        if sep and cp and norm_host(dom) in sufs:
            target = "/" + cp
            if np == target or np.startswith(target + "/") or np.startswith(target):
                return rule
    return None


def is_private_or_loopback(host: str) -> bool:
    h = norm_host(host)
    if h in ("localhost", "127.0.0.1", "::1"):
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_loopback or ip.is_private or ip.is_link_local
    except ValueError:
        return False
