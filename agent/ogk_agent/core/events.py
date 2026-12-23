"""Ghi sự kiện theo lược đồ tối thiểu 7 trường (F3.1, NT2).

Mỗi sự kiện CHỈ gồm: ts, device_id, child_id, type, subject, duration_sec, policy_id
(+ idem_key kỹ thuật để chống đếm trùng khi gửi lại). `subject` là tên ứng dụng (ví dụ
"notepad.exe") hoặc tên miền cấp hai ("vnexpress.net") — KHÔNG BAO GIỜ là URL hay tiêu đề cửa sổ.

`domain_query` được GỘP: mỗi tên miền cấp hai chỉ sinh tối đa 1 sự kiện cho mỗi khoảng 5 phút,
thay vì ghi từng truy vấn DNS.
"""
from __future__ import annotations

import threading
import uuid

EVENT_TYPES = frozenset({
    "app_start", "app_stop", "domain_query", "blocked_app", "blocked_domain",
    "quota_warning", "locked", "unlock_request", "override_granted",
})
EVENT_FIELDS = ("ts", "device_id", "child_id", "type", "subject", "duration_sec", "policy_id")
DOMAIN_BUCKET_SEC = 300
MAX_DURATION_SEC = 86400  # máy chủ từ chối sự kiện dài hơn 24 giờ


class EventRecorder:
    def __init__(self, store, ids_getter, policy_id_getter, clock, collecting_getter=lambda: True):
        """ids_getter() → (device_id, child_id); clock() → giờ tin cậy; collecting_getter() → có được thu không (F5.9)."""
        self.store = store
        self.ids_getter = ids_getter
        self.policy_id_getter = policy_id_getter
        self.clock = clock
        self.collecting = collecting_getter
        self._lock = threading.Lock()
        self._domain_buckets: dict[str, int] = {}  # sld → chỉ số khoảng 5 phút đã ghi gần nhất
        self._blocked_recent: dict[str, float] = {}

    def record(self, etype: str, subject: str, duration_sec: int = 0) -> dict | None:
        """Ghi một sự kiện vào hàng đợi cục bộ. Trả về sự kiện, hoặc None nếu không được thu."""
        if etype not in EVENT_TYPES:
            raise ValueError(f"Loại sự kiện không hợp lệ: {etype}")
        if not self.collecting():
            return None  # F5.9: không có biểu tượng khay → không thu gì
        device_id, child_id = self.ids_getter()
        if not device_id:
            return None
        subject = (subject or "").strip().lower()[:120]
        if any(tok in subject for tok in ("/", "?", "://", "\\")):
            raise ValueError("subject không được là URL/đường dẫn (NT2)")
        now = self.clock()
        event = {"idem_key": str(uuid.uuid4()), "ts": round(now, 3), "device_id": device_id,
                 "child_id": child_id, "type": etype, "subject": subject,
                 "duration_sec": int(min(MAX_DURATION_SEC, max(0, duration_sec))), "policy_id": self.policy_id_getter()}
        self.store.enqueue_event(_to_wire(event), now)
        return event

    def domain_seen(self, sld: str) -> None:
        """Gộp truy vấn DNS: tối đa 1 sự kiện domain_query / tên miền cấp hai / 5 phút."""
        bucket = int(self.clock() // DOMAIN_BUCKET_SEC)
        with self._lock:
            if self._domain_buckets.get(sld) == bucket:
                return
            self._domain_buckets[sld] = bucket
            if len(self._domain_buckets) > 5000:
                self._domain_buckets.clear()
        self.record("domain_query", sld, DOMAIN_BUCKET_SEC)

    def blocked_domain(self, sld: str) -> bool:
        """Ghi blocked_domain tối đa 1 lần/phút/miền. Trả True nếu là lần chặn 'mới' (để báo Tray)."""
        now = self.clock()
        with self._lock:
            last = self._blocked_recent.get(sld, 0)
            if now - last < 60:
                return False
            self._blocked_recent[sld] = now
        self.record("blocked_domain", sld)
        return True


def _to_wire(event: dict) -> dict:
    """Định dạng gửi server: bỏ device_id/child_id (server lấy từ token → không giả mạo được)."""
    return {"idem_key": event["idem_key"], "ts": event["ts"], "type": event["type"],
            "subject": event["subject"], "duration_sec": event["duration_sec"], "policy_id": event["policy_id"]}
