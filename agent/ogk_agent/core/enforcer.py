"""Máy trạng thái cưỡng chế thời gian: cảnh báo 10/5/1 phút → ân hạn 60 giây → khóa (F1.1, F1.2, F1.4).

Trạng thái:
    active  — được dùng máy
    grace   — hết quota, đang đếm ngược 60 giây "Em lưu bài lại nhé"
    locked  — khóa máy (lý do: quota | schedule | parent | expired)
    paused  — phụ huynh tạm tắt kiểm soát (F4.6)

Thứ tự ưu tiên khi quyết định (cao → thấp):
    tạm nghỉ của phụ huynh > khóa thủ công của phụ huynh > mở khóa đến hết ngày
    > ngoài khung giờ (lịch 7×48) > hết quota (qua ân hạn)

Lớp này KHÔNG gọi hệ điều hành; chỉ tính trạng thái và phát "tín hiệu" (warning, locked…) để
runtime ghi sự kiện và Tray UI hiển thị. Nhờ vậy test được hoàn toàn bằng giờ giả lập.
"""
from __future__ import annotations

from dataclasses import dataclass, field

WARN_THRESHOLDS = (600, 300, 60)  # 10, 5, 1 phút (F1.4)
GRACE_SECONDS = 60


@dataclass
class Decision:
    state: str
    reason: str = ""
    remaining_sec: float = 0.0
    grace_left: float = 0.0
    signals: list[tuple[str, str]] = field(default_factory=list)  # (loại, chủ đề) — ví dụ ("quota_warning","5")


class Enforcer:
    def __init__(self):
        self.manual_lock = False
        self.lock_at: float | None = None              # bố mẹ chọn "Khóa sau 60 giây": thời điểm sẽ khóa
        self.override_until: float | None = None       # mở khóa đến hết ngày (ts tin cậy)
        self.schedule_override_until: float | None = None  # cộng giờ khi đang ngoài khung giờ
        self.grace_end: float | None = None
        self._fired: set[int] = set()
        self._last_state = "active"
        self._last_reason = ""
        self._day = ""

    # ---------- lệnh từ phụ huynh ----------
    def lock_now(self) -> None:
        self.manual_lock = True
        self.lock_at = None
        self.override_until = None

    def lock_soon(self, now: float) -> None:
        """Khóa sau 60 giây để con kịp lưu bài. Máy đang khóa sẵn thì khóa luôn, không mở ra thêm 60 giây.

        Giữ nguyên "mở đến hết hôm nay" cho tới lúc khóa; bỏ ngay thì ngoài khung giờ máy sẽ khóa liền.
        """
        if self.manual_lock or self._last_state == "locked":
            self.lock_now()
        elif self.lock_at is None:  # bấm lần nữa không được kéo dài thêm
            self.lock_at = now + GRACE_SECONDS

    def unlock_until(self, ts: float) -> None:
        self.manual_lock = False
        self.lock_at = None
        self.override_until = ts
        self.grace_end = None

    def unlock_keep_limits(self, now: float, out_of_time: bool) -> None:
        """Chỉ gỡ khóa (và gỡ "mở đến hết ngày"): hạn mức, lịch áp dụng lại như thường.

        Đang khóa sẵn mà hôm nay đã hết giờ thì sang thẳng màn hình hết giờ, không phát thêm 60 giây ân hạn.
        """
        was_locked = self.manual_lock or self._last_state == "locked"
        self.manual_lock = False
        self.lock_at = None
        self.override_until = None
        self.grace_end = now if was_locked and out_of_time else None

    def on_bonus(self, now: float, minutes: int) -> None:
        """Được cộng giờ: hủy ân hạn đang chạy, và cho phép dùng thêm cả khi đang ngoài khung giờ."""
        self.grace_end = None
        self.manual_lock = False
        self.lock_at = None
        base = max(now, self.schedule_override_until or 0)
        self.schedule_override_until = base + minutes * 60

    # ---------- quyết định mỗi nhịp ----------
    def step(self, *, now: float, day: str, remaining_quota: float, schedule_ok: bool,
             secs_to_schedule_block: int | None, paused: bool, expired_fail_open: bool = False) -> Decision:
        if day != self._day:  # ngày mới: bật lại mọi mốc cảnh báo, bỏ mở khóa của hôm trước
            self._day = day
            self._fired.clear()
            self.override_until = None if (self.override_until or 0) < now else self.override_until
            self.grace_end = None
        if self.lock_at is not None and now >= self.lock_at:
            self.lock_now()
        sched_override = self.schedule_override_until is not None and self.schedule_override_until > now
        d = self._decide(now, remaining_quota, schedule_ok or sched_override, secs_to_schedule_block,
                         paused, expired_fail_open, self.schedule_override_until - now if sched_override else 0)
        # Phát tín hiệu "locked" khi vừa chuyển sang khóa (hoặc đổi lý do khóa)
        if d.state == "locked" and (self._last_state != "locked" or self._last_reason != d.reason):
            d.signals.append(("locked", d.reason))
        if d.state == "grace" and self._last_state != "grace":
            d.signals.append(("grace", str(GRACE_SECONDS)))
        self._last_state, self._last_reason = d.state, d.reason
        return d

    def _decide(self, now, remaining_quota, schedule_ok, secs_to_block, paused, fail_open, override_left) -> Decision:
        if paused or fail_open:
            return Decision("paused", "pause" if paused else "expired_open", remaining_quota)
        if self.manual_lock:
            return Decision("locked", "parent", remaining_quota)
        opened = bool(self.override_until and self.override_until > now)
        if self.lock_at is not None and (opened or schedule_ok):
            left = self.lock_at - now
            if not opened and remaining_quota <= 0 and self.grace_end is not None:
                left = min(left, self.grace_end - now)  # đang đếm ngược hết giờ sẵn: mốc nào tới trước thì khóa
            if left > 0:
                return Decision("grace", "parent", remaining_quota, left)
        if opened:
            return Decision("active", "override", remaining_quota)
        if not schedule_ok:
            self.grace_end = None
            return Decision("locked", "schedule", 0)

        # Thời gian còn lại hiệu dụng = min(quota, tới lúc hết khung giờ)
        effective = remaining_quota
        # (giờ bố mẹ cho thêm có thể kéo dài quá khung giờ → mốc khóa là mốc đến SAU, vẫn phải nhắc trước mốc đó)
        if secs_to_block is not None:
            effective = min(effective, max(secs_to_block, override_left))
        d = Decision("active", "", effective)
        self._warnings(effective, d)

        if remaining_quota <= 0:
            if self.grace_end is None:
                self.grace_end = now + GRACE_SECONDS
            left = self.grace_end - now
            if left > 0:
                return Decision("grace", "quota", remaining_quota, left, d.signals)
            return Decision("locked", "quota", remaining_quota, 0, d.signals)
        self.grace_end = None
        return d

    def _warnings(self, effective: float, d: Decision) -> None:
        """Mỗi mốc 10/5/1 phút phát đúng một lần; được cộng giờ thì các mốc phía trên được bật lại."""
        for t in WARN_THRESHOLDS:
            if effective > t:
                self._fired.discard(t)
        for t in sorted(WARN_THRESHOLDS):
            if 0 < effective <= t and t not in self._fired:
                # chỉ phát mốc NHỎ NHẤT vừa vượt qua (tránh 3 cảnh báo dồn một lúc)
                for bigger in WARN_THRESHOLDS:
                    if bigger >= t:
                        self._fired.add(bigger)
                d.signals.append(("quota_warning", str(t // 60)))
                break
