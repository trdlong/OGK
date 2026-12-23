"""Kênh WebSocket nhận lệnh khẩn (P3: khóa ngay, mở khóa, cộng giờ — dưới 5 giây).

- Bắt tay TLS + WebSocket (yêu cầu nâng cấp không chứa bí mật nào), rồi KIỂM PIN chứng chỉ máy chủ.
- Token chỉ được gửi trong thông điệp đầu tiên SAU KHI pin khớp → nói chuyện nhầm server giả cũng
  không lộ token.
- Mất kết nối → tự nối lại với backoff lũy thừa 1, 2, 4 … 30 giây. Trong lúc mất WebSocket, lệnh
  vẫn đến qua heartbeat (đường dự phòng).
"""
from __future__ import annotations

import json
import logging
import random
import threading

from websockets.sync.client import connect

from .api_client import ApiClient, DeviceRevoked
from .pinning import check_pin, connect_tcp

log = logging.getLogger("ogk.ws")


class WsClient(threading.Thread):
    def __init__(self, api: ApiClient, handler, max_backoff: float = 30.0):
        super().__init__(name="ogk-ws", daemon=True)
        self.api = api
        self.handler = handler
        self.max_backoff = max_backoff
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._conn = None
        self.connected = False

    def poke(self) -> None:
        """Nối lại ngay (ví dụ vừa ghép đôi xong) thay vì chờ hết thời gian backoff."""
        self._wake.set()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass

    def _session(self) -> None:
        raw = connect_tcp(self.api.host, self.api.port, timeout=10)  # thử IPv4 trước
        uri = f"wss://{self.api.host}:{self.api.port}/api/v1/device/ws"
        with connect(uri, sock=raw, ssl=self.api.ctx, server_hostname=self.api.host, proxy=None, open_timeout=10,
                     ping_interval=20, ping_timeout=20, user_agent_header="OGK-Agent") as ws:
            self._conn = ws
            check_pin(ws.socket, self.api.pin)  # sai pin → ném PinMismatch, đóng kết nối, chưa gửi token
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
                    self.handler.on_policy_update(int(msg.get("policy_version", 0)))  # luật đổi lúc đang mất kết nối

    def run(self) -> None:
        backoff = 1.0
        while not self._stop.is_set():
            if not self.api.access_token():  # chưa ghép đôi: chờ được đánh thức
                self._wake.wait(5)
                self._wake.clear()
                continue
            refreshed = False
            try:
                self._session()
                backoff = 1.0
            except Exception as exc:
                log.info("WebSocket ngắt (%s), nối lại sau %.0f giây", exc, backoff)
                # 4401 = token hết hạn → làm mới token ngay và nối lại sớm để giữ kênh lệnh khẩn < 5 giây
                if "4401" in str(exc):
                    try:
                        self.api.refresh()
                        refreshed = True
                    except DeviceRevoked as rev:  # thiết bị đã bị gỡ → về "chưa ghép đôi", thôi nối lại
                        self.handler.on_revoked(rev.detail)
                    except Exception:
                        pass
            finally:
                self.connected = False
                self._conn = None
            if refreshed:
                backoff = 1.0
                if self._wake.wait(0.2):
                    self._wake.clear()
                continue
            if self._wake.wait(backoff + random.uniform(0, 0.5)):
                self._wake.clear()
                backoff = 1.0
                continue
            backoff = min(backoff * 2, self.max_backoff)
