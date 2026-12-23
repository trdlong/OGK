"""Proxy HTTP/HTTPS cục bộ TÙY CHỌN, MẶC ĐỊNH TẮT (F2.8) — 127.0.0.1:8899.

Chỉ dùng khi phụ huynh muốn chặn theo ĐƯỜNG DẪN cho các trang HTTP thường, và đã cấu hình trình duyệt dùng proxy.

- HTTP thường (`GET http://host/duong-dan`): tra tên máy bằng DomainMatcher như DNS proxy, rồi tra danh sách
  `web.path_block` ("tên-miền/tiền-tố-đường-dẫn"). Bị chặn → trang 403 giải thích; được phép → chuyển tiếp.
- HTTPS (`CONNECT host:443`): CHỈ thấy tên máy trong lệnh CONNECT. Bị chặn → 403; được phép → nối ống hai chiều,
  KHÔNG giải mã TLS (không MITM — giải mã trái NT2 và buộc cài CA giả lên máy trẻ, làm yếu bảo mật).
- Không ghi URL, đường dẫn hay nội dung vào bất cứ đâu (NT2). Khi chặn chỉ báo tên miền cấp hai như DNS proxy.
Giới hạn: ứng dụng/ trình duyệt không dùng proxy thì đi vòng được; lọc theo đường dẫn không áp dụng cho HTTPS.
"""
from __future__ import annotations

import html
import logging
import select
import socket
import socketserver
import threading
from collections.abc import Callable
from urllib.parse import urlsplit

from .categories import registrable_domain
from .matcher import Decision, DomainMatcher, label_suffixes, normalize_name

log = logging.getLogger("ogk.httpproxy")
MAX_HEAD = 64 * 1024
BLOCK_BODY = ("<!doctype html><meta charset='utf-8'><title>Trang này đang tạm nghỉ</title>"
              "<body style='font-family:sans-serif;background:#FBF6EC;padding:32px'>"
              "<h1 style='color:#0F5E63'>Trang này đang tạm nghỉ</h1><p>{reason}</p>"
              "<p>Nếu em nghĩ bị chặn nhầm, hãy bấm biểu tượng OGK và chọn “Em nghĩ trang này bị chặn nhầm”.</p></body>")


def path_blocked(host: str, path: str, rules: list[str]) -> str | None:
    """Trả về luật khớp nếu (tên máy, đường dẫn) nằm trong web.path_block. Luật dạng 'example.com/tro-choi'."""
    host = normalize_name(host)
    suffixes = set(label_suffixes(host))
    for rule in rules:
        domain, _, prefix = rule.partition("/")
        if normalize_name(domain) in suffixes and path.startswith("/" + prefix):
            return rule
    return None


class HttpFilterProxy:
    def __init__(self, matcher: DomainMatcher, path_rules: Callable[[], list[str]], port: int = 8899,
                 on_blocked: Callable[[str, Decision], None] | None = None, host: str = "127.0.0.1",
                 upstream_port_override: int | None = None):
        self.matcher = matcher
        self.path_rules = path_rules
        self.port = port
        self.host = host
        self.on_blocked = on_blocked or (lambda sld, d: None)
        self.upstream_port_override = upstream_port_override  # chỉ dùng trong test
        self._srv: socketserver.ThreadingTCPServer | None = None

    # ---------- xử lý một kết nối ----------
    def _respond_block(self, conn: socket.socket, host: str, reason: str) -> None:
        body = BLOCK_BODY.format(reason=html.escape(reason)).encode("utf-8")
        conn.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Type: text/html; charset=utf-8\r\n"
                     b"Connection: close\r\nContent-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body)
        sld = registrable_domain(normalize_name(host))
        self.on_blocked(sld, Decision("block", "http_proxy", reason))

    def _decide_host(self, host: str) -> Decision:
        d = self.matcher.decide(host)
        return d

    def handle(self, conn: socket.socket) -> None:
        conn.settimeout(15)
        head = b""
        while b"\r\n\r\n" not in head and len(head) < MAX_HEAD:
            chunk = conn.recv(4096)
            if not chunk:
                return
            head += chunk
        line, _, rest = head.partition(b"\r\n")
        try:
            method, target, version = line.decode("latin-1").split(" ", 2)
        except ValueError:
            conn.sendall(b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n")
            return
        if method.upper() == "CONNECT":
            host, _, port = target.rpartition(":")
            d = self._decide_host(host)
            if d.action in ("block", "nxdomain"):
                self._respond_block(conn, host, d.reason or "Trang này đang bị chặn.")
                return
            self._tunnel(conn, host, int(port or 443))
            return
        parts = urlsplit(target)
        if parts.scheme != "http" or not parts.hostname:
            conn.sendall(b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n")
            return
        d = self._decide_host(parts.hostname)
        if d.action in ("block", "nxdomain"):
            self._respond_block(conn, parts.hostname, d.reason or "Trang này đang bị chặn.")
            return
        path = parts.path or "/"
        rule = path_blocked(parts.hostname, path, self.path_rules())
        if rule:
            self._respond_block(conn, parts.hostname, f"{self.matcher.owner} đã chặn mục “{rule}” của trang này.")
            return
        self._forward_http(conn, parts, method, version, rest)

    def _forward_http(self, conn, parts, method: str, version: str, rest: bytes) -> None:
        origin = parts.path or "/"
        if parts.query:
            origin += "?" + parts.query
        port = self.upstream_port_override or parts.port or 80
        with socket.create_connection((parts.hostname, port), timeout=15) as up:
            # Bỏ các header proxy, buộc đóng kết nối sau một phản hồi cho đơn giản
            headers = [h for h in rest.split(b"\r\n") if h and not h.lower().startswith((b"proxy-", b"connection:"))]
            req = f"{method} {origin} {version}\r\n".encode("latin-1") + b"\r\n".join(headers) + b"\r\nConnection: close\r\n\r\n"
            up.sendall(req)
            while True:
                data = up.recv(65536)
                if not data:
                    break
                conn.sendall(data)

    def _tunnel(self, conn: socket.socket, host: str, port: int) -> None:
        port = self.upstream_port_override or port
        try:
            up = socket.create_connection((host, port), timeout=15)
        except OSError:
            conn.sendall(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n")
            return
        conn.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        socks = [conn, up]
        try:
            while True:
                readable, _, _ = select.select(socks, [], [], 60)
                if not readable:
                    break
                for s in readable:
                    data = s.recv(65536)
                    if not data:
                        return
                    (up if s is conn else conn).sendall(data)  # chuyển nguyên byte TLS, không giải mã
        finally:
            up.close()

    # ---------- vòng đời ----------
    def start(self) -> None:
        proxy = self

        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                try:
                    proxy.handle(self.request)
                except (OSError, ValueError):  # ValueError: cổng trong yêu cầu CONNECT không phải số
                    pass

        class Server(socketserver.ThreadingTCPServer):
            daemon_threads = True
            allow_reuse_address = False

        self._srv = Server((self.host, self.port), Handler)
        threading.Thread(target=self._srv.serve_forever, name="ogk-httpproxy", daemon=True).start()
        log.info("Proxy HTTP tùy chọn nghe tại %s:%s", self.host, self.port)

    def stop(self) -> None:
        if self._srv:
            self._srv.shutdown()
            self._srv.server_close()
