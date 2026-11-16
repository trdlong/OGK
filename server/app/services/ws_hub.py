"""Hub WebSocket: giữ kết nối đang mở của từng thiết bị để đẩy lệnh khẩn (P3, F4.2).

Các router ghi DB chạy đồng bộ trong threadpool của FastAPI, còn WebSocket chạy trong vòng lặp
asyncio. `notify()` dùng `run_coroutine_threadsafe` để gửi từ luồng thường sang vòng lặp mà
không chặn request. Nếu thiết bị không kết nối, lệnh vẫn nằm trong bảng commands và được giao
qua heartbeat (đường dự phòng 60 giây).
"""
from __future__ import annotations

import asyncio
import json
import logging
import threading

log = logging.getLogger("ogk.ws")


class WebSocketHub:
    def __init__(self) -> None:
        self._conns: dict[str, set] = {}
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def register(self, device_id: str, ws) -> None:
        with self._lock:
            self._conns.setdefault(device_id, set()).add(ws)

    def unregister(self, device_id: str, ws) -> None:
        with self._lock:
            conns = self._conns.get(device_id)
            if conns:
                conns.discard(ws)
                if not conns:
                    self._conns.pop(device_id, None)

    def is_online(self, device_id: str) -> bool:
        with self._lock:
            return bool(self._conns.get(device_id))

    async def _send(self, device_id: str, message: dict) -> None:
        with self._lock:
            targets = list(self._conns.get(device_id, ()))
        text = json.dumps(message, ensure_ascii=False)
        for ws in targets:
            try:
                await ws.send_text(text)
            except Exception as exc:  # kết nối hỏng: bỏ, agent sẽ tự nối lại
                log.info("Gửi WS tới %s lỗi: %s", device_id, exc)
                self.unregister(device_id, ws)

    def notify(self, device_id: str, message: dict) -> None:
        """Gửi thông điệp tới thiết bị từ bất kỳ luồng nào (không chờ kết quả)."""
        if self._loop is None or not self.is_online(device_id):
            return
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is self._loop:
            self._loop.create_task(self._send(device_id, message))
        else:
            asyncio.run_coroutine_threadsafe(self._send(device_id, message), self._loop)
