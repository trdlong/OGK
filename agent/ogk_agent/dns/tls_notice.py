"""Nhận biết em mở trang bị chặn bằng https:// để báo lý do mỗi lần (NT4).

Trình duyệt hiện nay luôn thử https:// trước, và sau lần đầu thì tự nhớ địa chỉ nên không hỏi DNS nữa. Nếu chỉ dựa
vào DNS và trang giải thích http:// thì từ lần mở thứ hai OGK không biết để báo.

Miền bị chặn trỏ về 127.0.0.1, nên kết nối https cũng tới máy này. Ở đây OGK chỉ đọc TÊN TRANG trong lời chào
ClientHello (trường SNI, gửi dạng rõ), rồi từ chối kết nối. KHÔNG giải mã, KHÔNG giả chứng chỉ, KHÔNG biết em xem
trang con nào: thông tin có được đúng bằng một truy vấn DNS (C1, NT1).
"""
from __future__ import annotations

import logging
import socketserver
import struct
import threading
from collections.abc import Callable

log = logging.getLogger("ogk.dns")

MAX_HELLO = 16384
# Bản tin TLS "alert, fatal, access_denied": nói thẳng là bị từ chối thay vì im lặng ngắt kết nối.
ACCESS_DENIED = b"\x15\x03\x03\x00\x02\x02\x31"


def parse_sni(hello: bytes) -> str | None:
    """Tên máy chủ trong ClientHello (phần thân handshake, đã bỏ đầu bản ghi TLS); None nếu không có/không hợp lệ."""
    try:
        if hello[0] != 1:
            return None
        i = 4 + 2 + 32                                   # đầu handshake + phiên bản + số ngẫu nhiên
        i += 1 + hello[i]                                # mã phiên
        i += 2 + struct.unpack_from("!H", hello, i)[0]   # các bộ mã
        i += 1 + hello[i]                                # cách nén
        end = i + 2 + struct.unpack_from("!H", hello, i)[0]
        i += 2
        while i + 4 <= min(end, len(hello)):
            kind, size = struct.unpack_from("!HH", hello, i)
            i += 4
            if kind == 0:
                name_type, name_len = struct.unpack_from("!BH", hello, i + 2)
                name = hello[i + 5:i + 5 + name_len]
                if name_type != 0 or len(name) != name_len or not 0 < name_len <= 253:
                    return None
                return name.decode("ascii").lower()
            i += size
    except (IndexError, struct.error, UnicodeDecodeError):
        pass
    return None


def read_client_hello(rfile) -> bytes:
    """Ghép các bản ghi TLS cho tới khi đủ ClientHello; trả b'' nếu không phải TLS."""
    data = b""
    need = None
    while need is None or len(data) < need:
        head = rfile.read(5)
        if len(head) < 5 or head[0] != 22:
            return b""
        size = struct.unpack("!H", head[3:])[0]
        if not size or len(data) + size > MAX_HELLO:
            return b""
        part = rfile.read(size)
        if len(part) < size:
            return b""
        data += part
        if need is None and len(data) >= 4:
            need = 4 + int.from_bytes(data[1:4], "big")
    return data


class TlsNoticeServer:
    def __init__(self, port: int, on_visit: Callable[[str], None], host: str = "127.0.0.1"):
        self.port = port
        self.host = host
        self.on_visit = on_visit
        self._srv: socketserver.ThreadingTCPServer | None = None

    def start(self) -> None:
        on_visit = self.on_visit

        class Handler(socketserver.StreamRequestHandler):
            timeout = 3

            def handle(self):
                try:
                    name = parse_sni(read_client_hello(self.rfile))
                    self.wfile.write(ACCESS_DENIED)
                except OSError:
                    return
                if name:
                    on_visit(name)

        class Server(socketserver.ThreadingTCPServer):
            daemon_threads = True

            def handle_error(self, request, client_address):  # không để lỗi của một kết nối làm bẩn nhật ký
                log.debug("Lỗi khi đọc lời chào TLS", exc_info=True)

        self._srv = Server((self.host, self.port), Handler)
        threading.Thread(target=self._srv.serve_forever, name="ogk-tls-notice", daemon=True).start()

    def stop(self) -> None:
        if self._srv:
            self._srv.shutdown()
            self._srv.server_close()
