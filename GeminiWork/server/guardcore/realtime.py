"""Unified real-time broker: Device WebSocket connections + Parent SSE event streams."""
from __future__ import annotations

import asyncio
import json
import threading
from dataclasses import dataclass, field

from fastapi import WebSocket


@dataclass
class DeviceSocket:
    ws: WebSocket
    loop: asyncio.AbstractEventLoop
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class RealtimeBroker:
    def __init__(self) -> None:
        self._loop: asyncio.AbstractEventLoop | None = None
        self._lock = threading.Lock()
        self._devices: dict[str, DeviceSocket] = {}
        self._sse_subs: dict[int, set[asyncio.Queue[str]]] = {}

    def attach_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    # ---------- Device WebSocket ----------
    def bind_device(self, device_id: str, ws: WebSocket) -> DeviceSocket:
        loop = asyncio.get_running_loop()
        self._loop = loop
        sock = DeviceSocket(ws=ws, loop=loop)
        with self._lock:
            old = self._devices.get(device_id)
            self._devices[device_id] = sock
        if old is not None and old.loop.is_running():
            asyncio.run_coroutine_threadsafe(self._close_quiet(old, 4000), old.loop)
        return sock

    def unbind_device(self, device_id: str, sock: DeviceSocket) -> None:
        with self._lock:
            if self._devices.get(device_id) is sock:
                self._devices.pop(device_id, None)

    def device_online(self, device_id: str) -> bool:
        with self._lock:
            return device_id in self._devices

    def online_device_ids(self) -> set[str]:
        with self._lock:
            return set(self._devices.keys())

    async def send_socket(self, sock: DeviceSocket, payload: dict) -> bool:
        try:
            async with sock.lock:
                await sock.ws.send_json(payload)
            return True
        except Exception:
            return False

    def push_to_device(self, device_id: str, payload: dict) -> bool:
        with self._lock:
            sock = self._devices.get(device_id)
        if sock is None or not sock.loop.is_running():
            return False
        asyncio.run_coroutine_threadsafe(self.send_socket(sock, payload), sock.loop)
        return True

    def kick_device(self, device_id: str, code: int = 4401) -> None:
        with self._lock:
            sock = self._devices.pop(device_id, None)
        if sock is not None and sock.loop.is_running():
            asyncio.run_coroutine_threadsafe(self._close_quiet(sock, code), sock.loop)

    @staticmethod
    async def _close_quiet(sock: DeviceSocket, code: int) -> None:
        try:
            async with sock.lock:
                await sock.ws.close(code=code)
        except Exception:
            pass

    # ---------- Parent SSE ----------
    def subscribe_parent(self, account_id: int) -> asyncio.Queue[str]:
        q: asyncio.Queue[str] = asyncio.Queue(maxsize=64)
        with self._lock:
            self._sse_subs.setdefault(account_id, set()).add(q)
        return q

    def unsubscribe_parent(self, account_id: int, q: asyncio.Queue[str]) -> None:
        with self._lock:
            subs = self._sse_subs.get(account_id)
            if subs:
                subs.discard(q)
                if not subs:
                    self._sse_subs.pop(account_id, None)

    def notify_parent(self, account_id: int, event_name: str, data: dict | None = None) -> None:
        if self._loop is None or not self._loop.is_running():
            return
        frame = f"event: {event_name}\ndata: {json.dumps(data or {}, ensure_ascii=False)}\n\n"
        with self._lock:
            queues = list(self._sse_subs.get(account_id, ()))
        for q in queues:
            self._loop.call_soon_threadsafe(self._offer_nonblocking, q, frame)

    @staticmethod
    def _offer_nonblocking(q: asyncio.Queue[str], frame: str) -> None:
        try:
            q.put_nowait(frame)
        except asyncio.QueueFull:
            pass
