"""Local SQLite WAL state/event queue & Windows DPAPI-protected secret store."""
from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes
import json
import os
import sqlite3
import sys
import threading
from pathlib import Path

MAX_QUEUED_EVENTS = 15_000


class LocalVault:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False, isolation_level=None)
        self._conn.execute("PRAGMA busy_timeout=5000")
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, val TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS daily_meter (
                day TEXT PRIMARY KEY,
                used_sec REAL NOT NULL,
                groups_json TEXT NOT NULL,
                bonus_sec REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS event_outbox (
                idem_key TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                created REAL NOT NULL
            );
            """
        )

    def get(self, key: str, default=None):
        with self._lock:
            row = self._conn.execute("SELECT val FROM kv WHERE key=?", (key,)).fetchone()
            return json.loads(row[0]) if row else default

    def put(self, key: str, value) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO kv(key, val) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET val=excluded.val",
                (key, json.dumps(value, ensure_ascii=False)),
            )

    def remove(self, key: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM kv WHERE key=?", (key,))

    def load_meter(self, day: str) -> dict:
        with self._lock:
            row = self._conn.execute("SELECT used_sec, groups_json, bonus_sec FROM daily_meter WHERE day=?", (day,)).fetchone()
        if not row:
            return {"used_sec": 0.0, "groups": {}, "bonus_sec": 0.0}
        return {"used_sec": float(row[0]), "groups": json.loads(row[1]), "bonus_sec": float(row[2])}

    def save_meter(self, day: str, used_sec: float, groups: dict[str, float], bonus_sec: float) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO daily_meter(day, used_sec, groups_json, bonus_sec) VALUES(?, ?, ?, ?) "
                "ON CONFLICT(day) DO UPDATE SET used_sec=excluded.used_sec, groups_json=excluded.groups_json, bonus_sec=excluded.bonus_sec",
                (day, used_sec, json.dumps(groups), bonus_sec),
            )

    def push_event(self, ev: dict, created: float) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR IGNORE INTO event_outbox(idem_key, payload, created) VALUES(?, ?, ?)",
                (ev["idem_key"], json.dumps(ev, ensure_ascii=False), created),
            )
            cnt = self._conn.execute("SELECT COUNT(*) FROM event_outbox").fetchone()[0]
            if cnt > MAX_QUEUED_EVENTS:
                self._conn.execute(
                    "DELETE FROM event_outbox WHERE idem_key IN (SELECT idem_key FROM event_outbox ORDER BY created ASC LIMIT ?)",
                    (cnt - MAX_QUEUED_EVENTS,),
                )

    def peek_events(self, limit: int = 200) -> list[dict]:
        with self._lock:
            rows = self._conn.execute("SELECT payload FROM event_outbox ORDER BY created ASC LIMIT ?", (limit,)).fetchall()
        return [json.loads(r[0]) for r in rows]

    def drop_events(self, keys: list[str]) -> None:
        if not keys:
            return
        with self._lock:
            self._conn.executemany("DELETE FROM event_outbox WHERE idem_key=?", [(k,) for k in keys])

    def wipe_usage_and_events(self) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM event_outbox")
            self._conn.execute("DELETE FROM daily_meter")
            self._conn.execute("VACUUM")

    def close(self) -> None:
        with self._lock:
            self._conn.close()


# ---------- Windows DPAPI Secret Storage ----------
class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi_protect(raw: bytes) -> bytes:
    if sys.platform != "win32":
        return base64.b64encode(raw)
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(raw, len(raw))
    in_b = _DATA_BLOB(len(raw), buf)
    out_b = _DATA_BLOB()
    # CRYPTPROTECT_LOCAL_MACHINE (0x4) | CRYPTPROTECT_UI_FORBIDDEN (0x1)
    if not crypt32.CryptProtectData(ctypes.byref(in_b), None, None, None, None, 0x05, ctypes.byref(out_b)):
        raise OSError("CryptProtectData failed")
    try:
        return ctypes.string_at(out_b.pbData, out_b.cbData)
    finally:
        kernel32.LocalFree(out_b.pbData)


def _dpapi_unprotect(blob: bytes) -> bytes:
    if sys.platform != "win32":
        return base64.b64decode(blob)
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(blob, len(blob))
    in_b = _DATA_BLOB(len(blob), buf)
    out_b = _DATA_BLOB()
    if not crypt32.CryptUnprotectData(ctypes.byref(in_b), None, None, None, None, 0x01, ctypes.byref(out_b)):
        raise OSError("CryptUnprotectData failed")
    try:
        return ctypes.string_at(out_b.pbData, out_b.cbData)
    finally:
        kernel32.LocalFree(out_b.pbData)


class SecretVault:
    """Thread-safe DPAPI-encrypted JSON credentials store with PID-unique atomic temp files."""

    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def write(self, name: str, data: dict) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        enc = _dpapi_protect(raw)
        with self._lock:
            tmp = self.root / f".{name}.{os.getpid()}.{threading.get_ident()}.tmp"
            tmp.write_bytes(enc)
            tmp.replace(self.root / f"{name}.bin")

    def read(self, name: str) -> dict | None:
        path = self.root / f"{name}.bin"
        with self._lock:
            if not path.exists():
                return None
            try:
                dec = _dpapi_unprotect(path.read_bytes())
                return json.loads(dec.decode("utf-8"))
            except Exception:
                return None

    def erase(self, name: str) -> None:
        with self._lock:
            (self.root / f"{name}.bin").unlink(missing_ok=True)
