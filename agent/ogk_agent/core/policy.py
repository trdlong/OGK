"""Chính sách phía agent: kiểm chữ ký Ed25519, chống phát lại, truy vấn hạn mức/lịch (F4.3, F1.1, F1.2, NT6).

Kiểm tra khi nhận chính sách mới (`verify_envelope`):
1. Chữ ký Ed25519 trên JSON chuẩn hóa phải đúng với khóa công khai nhận lúc ghép đôi.
2. `child_id` phải đúng trẻ của máy này.
3. `version` phải LỚN HƠN HOẶC BẰNG phiên bản đang dùng (bằng = nhận lại chính nó). Nhỏ hơn
   = có thể là tấn công phát lại chính sách cũ (lỏng hơn) → từ chối.
Sai bất kỳ điều nào: giữ chính sách cũ và ghi sự cố `policy_rejected`.
"""
from __future__ import annotations

import base64
import datetime as dt
import json
from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

# NT6 — bản sao y hệt server/app/services/safelist.py (test kiểm tra hai bản khớp nhau).
# Luôn được hợp nhất với danh sách trong chính sách: chính sách thiếu mục này vẫn không chặn.
SAFE_DOMAINS: tuple[str, ...] = (
    "tongdai111.vn",
    "moet.gov.vn",
    "chinhphu.vn",
)
EMERGENCY_NUMBERS: tuple[tuple[str, str], ...] = (
    ("111", "Tổng đài bảo vệ trẻ em"),
    ("112", "Cứu nạn, cứu hộ"),
    ("113", "Công an"),
    ("114", "Cứu hỏa"),
    ("115", "Cấp cứu"),
)


def canonical_json(obj) -> bytes:
    """Phải trùng khớp tuyệt đối với server/app/security/signing.py::canonical_json."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class PolicyRejected(Exception):
    """Chính sách bị từ chối; thuộc tính reason giải thích lý do."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def verify_envelope(envelope: dict, public_key_b64: str, child_id: int, current_version: int) -> dict:
    """Trả về body nếu hợp lệ; ném PolicyRejected nếu không."""
    try:
        body = envelope["body"]
        sig = base64.b64decode(envelope["signature"])
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_b64))
        pub.verify(sig, canonical_json(body))
    except (KeyError, ValueError, TypeError, InvalidSignature):
        raise PolicyRejected("bad_signature")
    if body.get("child_id") != child_id:
        raise PolicyRejected("wrong_child")
    if int(body.get("version", 0)) < current_version:
        raise PolicyRejected("old_version")
    return body


@dataclass
class Policy:
    """Lớp bọc body chính sách đã được kiểm chữ ký, cung cấp các truy vấn tiện dụng."""

    body: dict

    @property
    def version(self) -> int:
        return int(self.body.get("version", 0))

    @property
    def policy_id(self) -> int | None:
        return self.body.get("policy_id")

    @property
    def rule_owner(self) -> str:
        return self.body.get("rule_owner") or "Bố mẹ"

    @property
    def tz_offset(self) -> dt.timedelta:
        return dt.timedelta(minutes=int(self.body.get("timezone_offset_min", 420)))

    def local_time(self, trusted_ts: float) -> dt.datetime:
        """Giờ địa phương (naive) tính từ giờ tin cậy UTC."""
        return dt.datetime.fromtimestamp(trusted_ts, dt.timezone.utc).replace(tzinfo=None) + self.tz_offset

    # ---------- F1.1: hạn mức ngày thường / cuối tuần ----------
    def quota_minutes(self, local: dt.datetime) -> int:
        q = self.body.get("quota", {})
        return int(q.get("weekend_min" if local.weekday() >= 5 else "weekday_min", 0))

    # ---------- F1.2: lịch 7×48 ----------
    def schedule_allowed(self, local: dt.datetime) -> bool:
        """Ô 30 phút hiện tại có được phép không. Hàng 0 = Thứ Hai … hàng 6 = Chủ Nhật."""
        sched = self.body.get("schedule") or ["1" * 48] * 7
        slot = local.hour * 2 + (1 if local.minute >= 30 else 0)
        return sched[local.weekday()][slot] == "1"

    def seconds_until_schedule_block(self, local: dt.datetime, horizon_sec: int = 3600) -> int | None:
        """Số giây tới lúc bước vào ô bị khóa (trong tầm horizon); None nếu không có trong tầm."""
        if not self.schedule_allowed(local):
            return 0
        # đầu ô 30 phút kế tiếp
        nxt = local.replace(second=0, microsecond=0)
        nxt = nxt.replace(minute=30) if local.minute < 30 else (nxt.replace(minute=0) + dt.timedelta(hours=1))
        while (nxt - local).total_seconds() <= horizon_sec:
            if not self.schedule_allowed(nxt):
                return int((nxt - local).total_seconds())
            nxt += dt.timedelta(minutes=30)
        return None

    def next_schedule_open(self, local: dt.datetime, horizon_days: int = 7) -> dt.datetime | None:
        """Thời điểm sớm nhất (từ `local`) được dùng máy theo lịch — để màn hình khóa nói "mở lại lúc mấy giờ".

        Đang trong ô được phép → trả lại chính `local`. Không có ô nào trong `horizon_days` ngày → None.
        """
        if self.schedule_allowed(local):
            return local
        nxt = local.replace(second=0, microsecond=0)
        nxt = nxt.replace(minute=30) if local.minute < 30 else (nxt.replace(minute=0) + dt.timedelta(hours=1))
        end = local + dt.timedelta(days=horizon_days)
        while nxt <= end:
            if self.schedule_allowed(nxt):
                return nxt
            nxt += dt.timedelta(minutes=30)
        return None

    # ---------- F1.6: ngân sách nhóm ----------
    def group_budget_sec(self, group: str) -> int | None:
        g = self.body.get("app_groups", {}).get(group)
        if not g or g.get("budget_min") is None:
            return None
        return int(g["budget_min"]) * 60

    # ---------- NT6 ----------
    def safe_domains(self) -> set[str]:
        domains = set(SAFE_DOMAINS)
        domains.update(self.body.get("safe_domains", []))
        domains.update(self.body.get("web", {}).get("school_portals", []))
        return domains

    def pause_until_ts(self) -> float | None:
        """F4.6: thời điểm hết 'tạm nghỉ của phụ huynh' (epoch UTC) hoặc None."""
        raw = self.body.get("pause_until")
        if not raw:
            return None
        return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()

    def offline_expiry_days(self) -> int:
        return int(self.body.get("offline", {}).get("expiry_days", 7))

    def offline_mode(self) -> str:
        return self.body.get("offline", {}).get("mode", "fail_closed_limited")

    def eye_break(self) -> tuple[bool, int]:
        e = self.body.get("eye_break", {})
        return bool(e.get("enabled", True)), int(e.get("interval_min", 20))


def bundled_categories() -> dict[str, str]:
    """Bản sao bảng phân loại đóng gói cùng agent (ogk_agent/data/categories.csv) — chỉ dùng cho chính sách dự phòng.
    Test tests/unit/test_filtering.py kiểm bản sao này giống hệt server/data/categories.csv."""
    import csv
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "data" / "categories.csv"
    out: dict[str, str] = {}
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("domain") and row.get("category"):
                    out[row["domain"].strip().lower()] = row["category"].strip()
    except OSError:
        pass
    return out


def fallback_paired_policy() -> Policy:
    """Dùng khi máy ĐÃ ghép đôi nhưng chính sách cache không qua kiểm chữ ký (bị sửa/hỏng).

    Thận trọng: hạn mức mặc định 90/150 phút, chặn nhóm không phù hợp và mạng xã hội theo mặc định 6–11 tuổi,
    NT6 luôn mở. Agent tải lại chính sách thật ngay khi có mạng.
    """
    return Policy({"version": 0, "rule_owner": "Bố mẹ", "quota": {"weekday_min": 90, "weekend_min": 150},
                   "domain_categories": bundled_categories(),
                   "schedule": ["1" * 48] * 7, "app_groups": {"games": {"budget_min": 45}},
                   "apps": {"block": [], "allow": [], "assign": []},
                   "web": {"categories": {"education": "allow", "entertainment": "allow", "social": "block",
                                          "games": "budget", "inappropriate": "block", "uncategorized": "allow"},
                           "allow": [], "block": [], "safesearch": True, "school_portals": []},
                   "offline": {"expiry_days": 7, "mode": "fail_closed_limited"}, "eye_break": {"enabled": True}})


def default_unpaired_policy() -> Policy:
    """Chính sách rỗng khi chưa ghép đôi: không giới hạn, chỉ dùng để hiển thị."""
    return Policy({"version": 0, "quota": {"weekday_min": 1440, "weekend_min": 1440},
                   "schedule": ["1" * 48] * 7, "web": {"categories": {}}, "app_groups": {}, "apps": {}})
