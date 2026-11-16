"""Giới hạn tần suất request theo IP (F5.1) bằng cửa sổ trượt trong bộ nhớ.

Đủ cho một máy chủ phòng lab chạy một tiến trình. Nếu chạy nhiều tiến trình thì cần kho chung
(ví dụ Redis) — ghi trong phần hạn chế của báo cáo.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class SlidingWindowLimiter:
    """Cho phép tối đa `limit` request trong `window` giây cho mỗi khóa (thường là IP)."""

    def __init__(self, limit: int, window: float = 60.0):
        self.limit = limit
        self.window = window
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        """Ghi nhận một lượt và trả True nếu còn trong hạn mức."""
        t = time.monotonic() if now is None else now
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= t - self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(t)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
