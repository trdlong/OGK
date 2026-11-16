"""Kênh WebSocket nhận lệnh khẩn (P3: khóa ngay, mở khóa, cộng giờ — dưới 5 giây).

- Kết nối TLS và KIỂM PIN trước (open_pinned_socket), rồi mới chạy bắt tay WebSocket trên socket đó.
  Vì socket đã là TLS nên dùng URI "ws://" để thư viện không bọc TLS lần nữa.
- Token gửi trong thông điệp đầu tiên (không gửi trong header) — chỉ sau khi đã chắc là đúng server.
- Mất kết nối → tự nối lại với backoff lũy thừa 1, 2, 4 … 30 giây. Trong lúc mất WebSocket, lệnh
  vẫn đến qua heartbeat (đường dự phòng).
"""
from __future__ import annotations

import json
import logging
import random
import threading

from websockets.sync.client import connect

from .api_client import ApiClient
from .pinning import open_pinned_socket

log = logging.getLogger("ogk.ws")


class WsClient(threading.Thread):
    def __init__(self, api: ApiClient, handler, max_backoff: float = 30.0):
        super().__init__(name="ogk-ws", daemon=True)
        self.api = api
        self.handler = handler
        self.max_backoff = max_backoff
        self._stop = threading.Event()
        self._conn = None
        self.connected = False

    def stop(self) -> None:
        self._stop.set()
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass

    def _session(self) -> None:
        sock = open_pinned_socket(self.api.host, self.api.port, self.api.pin, self.api.ctx, timeout=10)
        uri = f"ws://{self.api.host}:{self.api.port}/api/v1/device/ws"
        with connect(uri, sock=sock, proxy=None, open_timeout=10, ping_interval=20, ping_timeout=20,
                     user_agent_header="OGK-Agent") as ws:
            self._conn = ws
            ws.send(json.dumps({"type": "auth", "token": self.api.access_token()}))
            self.connected = True
            log.info("WebSocket đã kết nối")
            for raw in ws:
                if self._stop.is_set():
                    break
                msg = json.loads(raw)
                mtype = msg.get("type")
                if mtype == "command":
                    cmd = msg["command"]
                    if self.handler.handle_command(cmd):
                        ws.send(json.dumps({"type": "ack", "ids": [cmd["id"]]}))
                elif mtype == "policy_update":
                    self.handler.on_policy_update(int(msg.get("version", 0)))
                elif mtype == "hello":
                    self.handler.on_server_hello(float(msg.get("server_time", 0)))

    def run(self) -> None:
        backoff = 1.0
        while not self._stop.is_set():
            try:
                self._session()
                backoff = 1.0
            except Exception as exc:
                log.info("WebSocket ngắt (%s), nối lại sau %.0f giây", exc, backoff)
                # 4401 = token hết hạn → nhờ heartbeat/refresh làm mới token trước lần nối sau
                if "4401" in str(exc):
                    try:
                        self.api.refresh()
                    except Exception:
                        pass
            finally:
                self.connected = False
                self._conn = None
            if self._stop.wait(backoff + random.uniform(0, 0.5)):
                break
            backoff = min(backoff * 2, self.max_backoff)
