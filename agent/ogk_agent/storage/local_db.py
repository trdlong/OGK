"""Kho cục bộ SQLite của agent: chính sách gần nhất, hàng đợi sự kiện, bộ đếm thời gian (P4).

Ở chế độ service, tệp nằm trong C:\\ProgramData\\OGK với ACL chỉ SYSTEM/Administrators ghi (F5.7),
nên tài khoản trẻ (không phải Admin) không sửa được bộ đếm hay chính sách.
Thread-safe: mọi thao tác đi qua một khóa vì nhiều luồng (đếm giờ, DNS, đồng bộ) cùng ghi.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS event_queue (
    idem_key TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS usage (
    day TEXT PRIMARY KEY,
    used_sec REAL NOT NULL DEFAULT 0,
    groups TEXT NOT NULL DEFAULT '{}',
    bonus_sec REAL NOT NULL DEFAULT 0
);
"""


class LocalStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(SCHEMA)

    # ---------- khóa-giá trị ----------
    def get(self, key: str, default=None):
        with self._lock:
            row = self._conn.execute("SELECT value FROM kv WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key: str, value) -> None:
        with self._lock:
            self._conn.execute("INSERT INTO kv(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                               (key, json.dumps(value, ensure_ascii=False)))

    def delete(self, key: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM kv WHERE key=?", (key,))

    # ---------- hàng đợi sự kiện ----------
    def enqueue_event(self, event: dict, created: float) -> None:
        with self._lock:
            self._conn.execute("INSERT OR IGNORE INTO event_queue(idem_key, payload, created) VALUES(?,?,?)",
                               (event["idem_key"], json.dumps(event, ensure_ascii=False), created))

    def peek_events(self, limit: int = 200) -> list[dict]:
        with self._lock:
            rows = self._conn.execute("SELECT payload FROM event_queue ORDER BY created LIMIT ?", (limit,)).fetchall()
        return [json.loads(r[0]) for r in rows]

    def remove_events(self, keys: list[str]) -> None:
        if not keys:
            return
        with self._lock:
            self._conn.executemany("DELETE FROM event_queue WHERE idem_key=?", [(k,) for k in keys])

    def queue_size(self) -> int:
        with self._lock:
            return self._conn.execute("SELECT COUNT(*) FROM event_queue").fetchone()[0]

    # ---------- bộ đếm thời gian ----------
    def load_usage(self, day: str) -> dict:
        with self._lock:
            row = self._conn.execute("SELECT used_sec, groups, bonus_sec FROM usage WHERE day=?", (day,)).fetchone()
        if not row:
            return {"used_sec": 0.0, "groups": {}, "bonus_sec": 0.0}
        return {"used_sec": row[0], "groups": json.loads(row[1]), "bonus_sec": row[2]}

    def save_usage(self, day: str, used_sec: float, groups: dict, bonus_sec: float) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO usage(day, used_sec, groups, bonus_sec) VALUES(?,?,?,?) "
                "ON CONFLICT(day) DO UPDATE SET used_sec=excluded.used_sec, groups=excluded.groups, "
                "bonus_sec=excluded.bonus_sec", (day, used_sec, json.dumps(groups), bonus_sec))
            # giữ tối đa 14 ngày bộ đếm cục bộ
            self._conn.execute("DELETE FROM usage WHERE day < date(?, '-14 days')", (day,))

    # ---------- xóa toàn bộ (F3.4) ----------
    def wipe_child_data(self) -> None:
        """Xóa hàng đợi sự kiện và lịch sử bộ đếm (giữ chính sách và token để máy vẫn được bảo vệ)."""
        with self._lock:
            self._conn.execute("DELETE FROM event_queue")
            self._conn.execute("DELETE FROM usage")
            # requests_cache: yêu cầu đã gửi; pending_requests: lý do trẻ viết nhưng chưa gửi được (ngoại tuyến)
            for key in ("requests_cache", "pending_requests"):
                self._conn.execute("DELETE FROM kv WHERE key=?", (key,))

    def forget_pairing_data(self) -> None:
        """Thiết bị bị gỡ (F5.4): bỏ sự kiện chưa gửi và bộ nhớ yêu cầu — không còn server nào nhận chúng.

        Xóa cả bộ đếm giờ: số phút đó thuộc hồ sơ vừa gỡ, ghép với hồ sơ khác mà giữ lại thì con mới bị tính oan
        (25/12/2026). Trẻ không lợi dụng được vì chỉ bố mẹ mới gỡ máy và tạo được mã ghép đôi.
        """
        with self._lock:
            self._conn.execute("DELETE FROM event_queue")
            self._conn.execute("DELETE FROM usage")
            for key in ("requests_cache", "pending_requests"):
                self._conn.execute("DELETE FROM kv WHERE key=?", (key,))

    def close(self) -> None:
        with self._lock:
            self._conn.close()
