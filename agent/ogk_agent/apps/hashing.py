"""Băm SHA-256 tệp thực thi có cache theo (đường dẫn, kích thước, mtime) — F2.1.

Vì sao băm: trẻ có thể đổi tên `game.exe` thành `notepad.exe` (hoặc ngược lại). Tên đổi được, nội
dung tệp thì không → so mã băm SHA-256 nhận diện đúng ứng dụng.
Cache: băm một tệp vài trăm MB mất thời gian; chỉ băm lại khi kích thước hoặc thời điểm sửa đổi thay đổi.
"""
from __future__ import annotations

import hashlib
import os
import threading

_CHUNK = 1024 * 1024


class HashCache:
    def __init__(self, max_items: int = 2000):
        self._cache: dict[tuple[str, int, int], str] = {}
        self._lock = threading.Lock()
        self.max_items = max_items

    def sha256(self, path: str) -> str | None:
        """SHA-256 hex của tệp, hoặc None nếu không đọc được (ví dụ tiến trình hệ thống)."""
        try:
            st = os.stat(path)
        except OSError:
            return None
        key = (os.path.normcase(path), st.st_size, int(st.st_mtime))
        with self._lock:
            if key in self._cache:
                return self._cache[key]
        h = hashlib.sha256()
        try:
            with open(path, "rb") as f:
                while chunk := f.read(_CHUNK):
                    h.update(chunk)
        except OSError:
            return None
        digest = h.hexdigest()
        with self._lock:
            if len(self._cache) >= self.max_items:
                self._cache.clear()
            self._cache[key] = digest
        return digest
