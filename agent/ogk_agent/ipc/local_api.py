"""API cục bộ giữa agent (service) và Tray UI (quyền người dùng) — mục 3, F5.9.

An toàn:
- CHỈ nghe trên 127.0.0.1 (máy khác trong mạng không gọi được).
- Mỗi lần agent khởi động sinh token ngẫu nhiên mới, ghi vào `<thư mục dữ liệu>/ipc/tray_token`. Ở chế độ
  service CHỈ thư mục con `ipc` cho Users đọc; phần còn lại (token thiết bị, CSDL) chỉ SYSTEM/Admin đọc được;
  mọi request phải có header X-OGK-Token đúng.
- Chỉ mở các thao tác ở MỨC QUYỀN CỦA TRẺ: xem trạng thái/thời gian còn lại, gửi yêu cầu, báo trạng
  thái biểu tượng, mở trang web của trẻ, ghép đôi lần đầu (khi chưa ghép). KHÔNG có thao tác nào nới
  lỏng chính sách (cộng giờ, mở khóa, tắt lọc chỉ đến từ phụ huynh qua server, có chữ ký/xác thực).
- Giới hạn tần suất (sliding window) cho các endpoint gửi yêu cầu và ghép đôi (`/requests/*`, `/pair`)
  nhằm tránh tiến trình dưới tài khoản trẻ gửi yêu cầu hàng loạt; không giới hạn `/status` và `/tray/beat`.
"""
from __future__ import annotations

import hmac
import json
import logging
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

log = logging.getLogger("ogk.localapi")
MAX_BODY = 16 * 1024
RATE_LIMITED_PATHS = {"/requests/more-time", "/requests/wrong-block", "/pair"}


class LocalApiServer:
    def __init__(self, runtime, port: int, data_dir: Path, rate_limit: int = 10, rate_window: float = 60.0):
        self.runtime = runtime
        self.port = port
        self.token = secrets.token_urlsafe(32)
        self.token_path = Path(data_dir) / "ipc" / "tray_token"
        self.rate_limit = rate_limit
        self.rate_window = rate_window
        self._hits: dict[str, list[float]] = {}
        self._hits_lock = threading.Lock()
        self._srv: ThreadingHTTPServer | None = None

    def _allow(self, path: str) -> bool:
        """Giới hạn tần suất theo đường dẫn cho thao tác ghi của trẻ (mặc định 10 lần / 60 giây)."""
        if path not in RATE_LIMITED_PATHS or self.rate_limit <= 0:
            return True
        now = time.monotonic()
        cutoff = now - self.rate_window
        with self._hits_lock:
            recent = [t for t in self._hits.get(path, []) if t > cutoff]
            if len(recent) >= self.rate_limit:
                self._hits[path] = recent
                return False
            recent.append(now)
            self._hits[path] = recent
            return True

    def start(self) -> None:
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        self.token_path.write_text(json.dumps({"port": self.port, "token": self.token}), encoding="utf-8")
        rt, token, allow = self.runtime, self.token, self._allow

        class Handler(BaseHTTPRequestHandler):
            def _send(self, code: int, obj) -> None:
                body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _auth(self) -> bool:
                got = self.headers.get("X-OGK-Token", "")
                if not hmac.compare_digest(got.encode(), token.encode()):
                    self._send(401, {"detail": "Sai token cục bộ"})
                    return False
                return True

            def _json(self) -> dict:
                n = int(self.headers.get("Content-Length") or 0)
                if n > MAX_BODY:
                    raise ValueError("Dữ liệu quá lớn")
                return json.loads(self.rfile.read(n) or b"{}")

            def do_GET(self):  # noqa: N802
                if not self._auth():
                    return
                u = urlparse(self.path)
                if u.path == "/status":
                    after = int(parse_qs(u.query).get("after", ["0"])[0] or 0)
                    self._send(200, rt.status_dict(after))
                elif u.path == "/requests":
                    self._send(200, {"items": rt.list_requests()})
                else:
                    self._send(404, {"detail": "Không có"})

            def do_POST(self):  # noqa: N802
                if not self._auth():
                    return
                try:
                    data = self._json()
                except (ValueError, json.JSONDecodeError):
                    self._send(400, {"detail": "Dữ liệu không hợp lệ"})
                    return
                path = urlparse(self.path).path
                if not allow(path):
                    self._send(429, {"detail": "Em gửi hơi nhanh, đợi một lát rồi thử lại nhé."})
                    return
                try:
                    if path == "/tray/beat":
                        rt.tray_beat(data)
                        self._send(200, {"ok": True})
                    elif path == "/requests/more-time":
                        minutes = int(data.get("minutes", 15))
                        if minutes not in (15, 30):
                            raise ValueError("Chỉ xin 15 hoặc 30 phút")
                        self._send(200, rt.request_more_time(minutes, str(data.get("reason", ""))))
                    elif path == "/requests/wrong-block":
                        self._send(200, rt.report_wrong_block(str(data.get("domain", "")), str(data.get("reason", ""))))
                    elif path == "/child-web":
                        url = rt.child_web_url()
                        self._send(200 if url else 503, {"url": url} if url else
                                   {"detail": "Chưa kết nối được máy chủ, em thử lại sau nhé."})
                    elif path == "/pair":
                        if rt.paired:
                            self._send(409, {"detail": "Máy đã được ghép đôi."})
                        else:
                            rt.pair(str(data.get("code", "")))
                            self._send(200, {"ok": True})
                    else:
                        self._send(404, {"detail": "Không có"})
                except ValueError as exc:
                    self._send(400, {"detail": str(exc)})
                except Exception as exc:  # lỗi mạng/server khi ghép đôi…
                    self._send(502, {"detail": str(getattr(exc, "detail", exc))})

            def log_message(self, *args):
                pass

        self._srv = ThreadingHTTPServer(("127.0.0.1", self.port), Handler)
        self._srv.daemon_threads = True
        threading.Thread(target=self._srv.serve_forever, name="ogk-localapi", daemon=True).start()
        log.info("API cục bộ cho Tray tại 127.0.0.1:%s", self.port)

    def stop(self) -> None:
        if self._srv:
            self._srv.shutdown()
            self._srv.server_close()
