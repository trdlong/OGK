"""Ghim chứng chỉ máy chủ (certificate pinning) — F5.3.

Agent chỉ nói chuyện với server có khóa công khai đúng như đã ghim (SHA-256 của SPKI). Kể cả khi
kẻ tấn công cài được một CA giả vào máy (ví dụ để chặn bắt HTTPS), chứng chỉ giả có khóa khác →
agent từ chối kết nối TRƯỚC KHI gửi token hay dữ liệu.

Cách làm: kết nối TLS xong (bắt tay hoàn tất) thì lấy chứng chỉ máy chủ, tính SHA-256 của khóa
công khai, so với pin. Không khớp → đóng socket, ném PinMismatch. Chưa gửi byte HTTP nào.
"""
from __future__ import annotations

import hashlib
import http.client
import socket
import ssl

from cryptography import x509
from cryptography.hazmat.primitives import serialization


class PinMismatch(ssl.SSLError):
    """Khóa công khai của máy chủ không khớp với pin đã ghim."""


def spki_sha256_from_der(cert_der: bytes) -> str:
    cert = x509.load_der_x509_certificate(cert_der)
    spki = cert.public_key().public_bytes(serialization.Encoding.DER,
                                          serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(spki).hexdigest()


def make_ssl_context(ca_file: str | None = None) -> ssl.SSLContext:
    """TLS 1.2 trở lên. Nếu có CA phòng lab thì kiểm chuỗi + tên máy; luôn kiểm pin sau đó."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    if ca_file:
        ctx.load_verify_locations(ca_file)
        ctx.check_hostname = True
        ctx.verify_mode = ssl.CERT_REQUIRED
    else:
        # Không có CA: chỉ dựa vào pin (an toàn tương đương vì pin cố định khóa công khai).
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx


def check_pin(sock: ssl.SSLSocket, expected_pin: str) -> None:
    der = sock.getpeercert(binary_form=True)
    if not der or not expected_pin:
        raise PinMismatch("Không có chứng chỉ máy chủ hoặc chưa cấu hình pin")
    actual = spki_sha256_from_der(der)
    if actual.lower() != expected_pin.lower():
        raise PinMismatch(f"Pin không khớp: máy chủ có {actual[:16]}…, agent ghim {expected_pin[:16]}…")


def connect_tcp(host: str, port: int, timeout: float) -> socket.socket:
    """Kết nối TCP, thử IPv4 trước. Trên Windows, 'localhost' thường phân giải ra ::1 trước; nếu server
    chỉ nghe IPv4 thì mỗi lần thử ::1 mất ~2 giây chờ — thử IPv4 trước để lệnh khẩn đến dưới 5 giây."""
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    infos.sort(key=lambda i: 0 if i[0] == socket.AF_INET else 1)
    last: OSError | None = None
    for family, stype, proto, _canon, addr in infos:
        s = socket.socket(family, stype, proto)
        s.settimeout(timeout)
        try:
            s.connect(addr)
            return s
        except OSError as exc:
            s.close()
            last = exc
    raise last or OSError(f"Không phân giải được {host}")


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPSConnection kiểm pin ngay sau bắt tay TLS, trước khi gửi request."""

    def __init__(self, host: str, port: int, pin: str, context: ssl.SSLContext, timeout: float = 10):
        super().__init__(host, port, timeout=timeout, context=context)
        self._pin = pin

    def connect(self) -> None:
        self.sock = open_pinned_socket(self.host, self.port, self._pin, self._context, self.timeout)


def open_pinned_socket(host: str, port: int, pin: str, context: ssl.SSLContext,
                       timeout: float = 10) -> ssl.SSLSocket:
    """Mở socket TLS đã kiểm pin (dùng cho cả HTTP và WebSocket)."""
    raw = connect_tcp(host, port, timeout)
    tls = context.wrap_socket(raw, server_hostname=host)
    try:
        check_pin(tls, pin)
    except PinMismatch:
        tls.close()
        raise
    return tls
