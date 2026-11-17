"""F2.8 — proxy HTTP/HTTPS cục bộ tùy chọn (mặc định tắt): lọc theo đường dẫn chỉ với HTTP thường; HTTPS chỉ lọc
theo tên máy trong CONNECT và chuyển nguyên byte (không giải mã); không ghi URL."""
from __future__ import annotations

import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from ogk_agent.config import AgentConfig
from ogk_agent.core.policy import Policy
from ogk_agent.dns.http_proxy import HttpFilterProxy, path_blocked
from ogk_agent.dns.matcher import DomainMatcher
from tests.conftest import free_port

pytestmark = pytest.mark.integration


class Origin(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        body = f"OK {self.path}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def env():
    origin_port = free_port()
    origin = ThreadingHTTPServer(("127.0.0.1", origin_port), Origin)
    threading.Thread(target=origin.serve_forever, daemon=True).start()
    echo_port = free_port()
    echo = socket.socket()
    echo.bind(("127.0.0.1", echo_port))
    echo.listen()

    def echo_loop():
        while True:
            try:
                c, _ = echo.accept()
            except OSError:
                return
            data = c.recv(1024)
            c.sendall(data[::-1])  # "máy chủ TLS" giả: chỉ đảo byte để chứng minh proxy chuyển nguyên vẹn
            c.close()
    threading.Thread(target=echo_loop, daemon=True).start()
    policy = Policy({"version": 1, "rule_owner": "Mẹ", "web": {"categories": {"social": "block"}, "safesearch": False},
                     "domain_categories": {"facebook.com": "social"}})
    blocked = []
    rules = ["localtest.me/tro-choi"]
    proxy_port = free_port()

    def make(upstream_port):
        p = HttpFilterProxy(DomainMatcher(policy), lambda: rules, proxy_port,
                            on_blocked=lambda sld, d: blocked.append((sld, d.reason)), upstream_port_override=upstream_port)
        p.start()
        return p
    yield make, origin_port, echo_port, proxy_port, blocked
    origin.shutdown()
    echo.close()


def _raw(port: int, data: bytes) -> bytes:
    with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
        s.sendall(data)
        out = b""
        while True:
            try:
                chunk = s.recv(65536)
            except socket.timeout:
                break
            if not chunk:
                break
            out += chunk
        return out


def test_default_off():
    assert AgentConfig().enable_http_proxy is False


def test_path_rule_matching():
    assert path_blocked("www.localtest.me", "/tro-choi/abc", ["localtest.me/tro-choi"]) == "localtest.me/tro-choi"
    assert path_blocked("localtest.me", "/bai-hoc", ["localtest.me/tro-choi"]) is None
    assert path_blocked("notlocaltest.me", "/tro-choi", ["localtest.me/tro-choi"]) is None


def test_http_path_filter_and_forward(env):
    make, origin_port, _echo, proxy_port, blocked = env
    proxy = make(origin_port)
    try:
        # localtest.me phân giải về 127.0.0.1 trên Internet công cộng; test dùng upstream_port_override và tên máy
        # 127.0.0.1 để không cần mạng
        ok = _raw(proxy_port, b"GET http://127.0.0.1/bai-hoc?x=1 HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        assert b"200" in ok.split(b"\r\n")[0] and b"OK /bai-hoc?x=1" in ok
        r = _raw(proxy_port, b"GET http://www.localtest.me/tro-choi/abc HTTP/1.1\r\nHost: www.localtest.me\r\n\r\n")
        assert r.startswith(b"HTTP/1.1 403") and "Mẹ đã chặn mục".encode() in r
        r = _raw(proxy_port, b"GET http://www.facebook.com/ HTTP/1.1\r\nHost: www.facebook.com\r\n\r\n")
        assert r.startswith(b"HTTP/1.1 403")
        # Chỉ báo tên miền cấp hai — không có đường dẫn/URL trong dữ liệu ghi nhận
        assert [b[0] for b in blocked] == ["localtest.me", "facebook.com"]
        assert all("/" not in sld for sld, _ in blocked)
    finally:
        proxy.stop()


def test_connect_blocks_by_host_and_tunnels_without_decrypting(env):
    make, _origin, echo_port, proxy_port, blocked = env
    proxy = make(echo_port)
    try:
        r = _raw(proxy_port, b"CONNECT www.facebook.com:443 HTTP/1.1\r\nHost: www.facebook.com:443\r\n\r\n")
        assert r.startswith(b"HTTP/1.1 403")
        with socket.create_connection(("127.0.0.1", proxy_port), timeout=10) as s:
            s.sendall(b"CONNECT 127.0.0.1:443 HTTP/1.1\r\nHost: 127.0.0.1:443\r\n\r\n")
            assert s.recv(1024).startswith(b"HTTP/1.1 200")
            fake_tls = b"\x16\x03\x01ClientHello-bytes"
            s.sendall(fake_tls)
            assert s.recv(1024) == fake_tls[::-1]   # byte đi nguyên vẹn qua đường ống
    finally:
        proxy.stop()


def test_policy_schema_validates_path_rules(client):
    from tests.conftest import register
    register(client, "path@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
    s = client.get(f"/api/v1/children/{cid}/policy").json()["settings"]
    s["web"]["path_block"] = ["https://Vidu.test/Tro-Choi?x=1", "vidu.test/tro-choi"]
    assert client.put(f"/api/v1/children/{cid}/policy", json=s).status_code == 200
    assert client.get(f"/api/v1/children/{cid}/policy").json()["settings"]["web"]["path_block"] == ["vidu.test/tro-choi"]
    s["web"]["path_block"] = ["khong-co-duong-dan.test"]
    assert client.put(f"/api/v1/children/{cid}/policy", json=s).status_code == 422
