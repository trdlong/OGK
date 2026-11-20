"""Vòng heartbeat 60 giây (P2) — đường đồng bộ chính và dự phòng cho WebSocket.

Mỗi nhịp:
1. Gửi hàng đợi sự kiện (P4).
2. POST /device/heartbeat với trạng thái, quota đã dùng, policy_version đang có.
3. Server trả policy_version mới nhất, giờ máy chủ (đối chiếu đồng hồ — M6), lệnh đang chờ.
4. Lệch phiên bản → gọi GET /policy.
Mất mạng → thử lại sau 15 giây (để có mạng là đồng bộ sớm), vẫn tiếp tục áp chính sách trong cache.
"""
from __future__ import annotations

import logging
import threading
import time

from .api_client import ApiClient, ApiError, DeviceRevoked, OfflineError
from .offline_queue import flush_queue
from .pinning import PinMismatch

log = logging.getLogger("ogk.heartbeat")


class SyncLoop(threading.Thread):
    def __init__(self, api: ApiClient, store, handler, interval: float = 60.0, offline_retry: float = 15.0):
        super().__init__(name="ogk-heartbeat", daemon=True)
        self.api = api
        self.store = store
        self.handler = handler
        self.interval = interval
        self.offline_retry = offline_retry
        self._stop = threading.Event()
        self._kick = threading.Event()
        self.online = False
        self.last_success: float | None = None

    def kick(self) -> None:
        """Yêu cầu chạy một nhịp ngay (ví dụ khi WebSocket báo có chính sách mới)."""
        self._kick.set()

    def stop(self) -> None:
        self._stop.set()
        self._kick.set()

    def sync_once(self) -> bool:
        """Một nhịp đồng bộ. Trả True nếu thành công."""
        try:
            flush_queue(self.store, self.api)
            if not self.api.paired:  # WebSocket vừa phát hiện thiết bị bị gỡ trong lúc gửi hàng đợi
                return False
            t0 = time.monotonic()
            res = self.api.heartbeat(self.handler.heartbeat_payload())
            rtt = time.monotonic() - t0
            self.handler.on_heartbeat(res, rtt)
            flush_queue(self.store, self.api)
            self.online = True
            self.last_success = time.time()
            return True
        except PinMismatch as exc:
            log.error("TỪ CHỐI KẾT NỐI: %s", exc)
            self.handler.on_sync_error("pin_mismatch", str(exc))
        except DeviceRevoked as exc:
            log.warning("Thiết bị đã bị gỡ khỏi OGK: %s", exc.detail)
            self.handler.on_revoked(exc.detail)
        except ApiError as exc:
            log.warning("Server từ chối heartbeat: %s", exc)
            self.handler.on_sync_error("api", str(exc))
        except OfflineError as exc:
            log.info("Ngoại tuyến: %s", exc)
            self.handler.on_sync_error("offline", str(exc))
        except Exception:  # không để luồng đồng bộ chết
            log.exception("Lỗi không mong đợi khi đồng bộ")
        self.online = False
        return False

    def run(self) -> None:
        while not self._stop.is_set():
            if not self.api.paired:  # chưa ghép đôi: không gọi server, chờ được kích
                self._kick.wait(5)
                self._kick.clear()
                continue
            ok = self.sync_once()
            self._kick.wait(self.interval if ok else self.offline_retry)
            self._kick.clear()
