"""Đếm thời gian dùng máy thực tế (F1.1, F1.3, F1.6).

- Tích lũy theo nhịp ~1 giây bằng đồng hồ đơn điệu; mỗi nhịp cộng tối đa MAX_TICK giây để một
  khoảng ngắt dài (máy ngủ, tiến trình bị treo) không bị tính là thời gian dùng.
- KHÔNG đếm khi: phiên Windows bị khóa, không thao tác quá 5 phút (GetLastInputInfo do Tray báo về —
  chỉ là thời điểm, không đọc phím), đang ở màn hình khóa OGK, đang trong 60 giây lưu bài
  (F1.4), hoặc phụ huynh tạm nghỉ.
- Ghi xuống SQLite mỗi 10 giây và khi dừng → tắt đột ngột mất tối đa 10 giây.
- Ngày được xét theo GIỜ TIN CẬY (clock_guard). Chỉ đặt lại bộ đếm khi ngày tin cậy TIẾN lên.
- Ngân sách nhóm (F1.6): mỗi nhóm có bộ đếm riêng, cộng khi có ứng dụng thuộc nhóm đang chạy.
"""
from __future__ import annotations

MAX_TICK = 5.0
PERSIST_EVERY = 10.0


class Timekeeper:
    def __init__(self, store, day: str, mono_now: float):
        self.store = store
        self.day = day
        u = store.load_usage(day)
        self.used_sec: float = u["used_sec"]
        self.group_used: dict[str, float] = dict(u["groups"])
        self.bonus_sec: float = u["bonus_sec"]
        self._last_mono = mono_now
        self._last_persist = mono_now
        self.continuous_active_sec = 0.0  # cho nhắc nghỉ mắt 20-20-20 (F3.7)

    def roll_day(self, new_day: str) -> bool:
        """Sang ngày mới (theo giờ tin cậy) thì bắt đầu bộ đếm mới. Trả True nếu đã đổi ngày."""
        if new_day <= self.day:
            return False  # ngày lùi (đồng hồ bị chỉnh) → giữ nguyên, không đặt lại quota
        self.persist()
        self.day = new_day
        u = self.store.load_usage(new_day)
        self.used_sec, self.group_used, self.bonus_sec = u["used_sec"], dict(u["groups"]), u["bonus_sec"]
        return True

    @staticmethod
    def is_active(session_locked: bool, idle_sec: float, idle_limit: float, ogk_locked: bool, paused: bool) -> bool:
        """Điều kiện được tính giờ (F1.3)."""
        return not session_locked and idle_sec < idle_limit and not ogk_locked and not paused

    def tick(self, mono_now: float, active: bool, running_groups: set[str] | None = None) -> float:
        """Cộng thời gian kể từ nhịp trước nếu đang hoạt động. Trả về số giây đã cộng."""
        delta = mono_now - self._last_mono
        self._last_mono = mono_now
        if delta <= 0:
            return 0.0
        delta = min(delta, MAX_TICK)
        if not active:
            self.continuous_active_sec = 0.0
            self._maybe_persist(mono_now)
            return 0.0
        self.used_sec += delta
        self.continuous_active_sec += delta
        for g in running_groups or ():
            self.group_used[g] = self.group_used.get(g, 0.0) + delta
        self._maybe_persist(mono_now)
        return delta

    def _maybe_persist(self, mono_now: float) -> None:
        if mono_now - self._last_persist >= PERSIST_EVERY:
            self.persist()
            self._last_persist = mono_now

    def persist(self) -> None:
        self.store.save_usage(self.day, self.used_sec, self.group_used, self.bonus_sec)

    def start_over(self, mono_now: float) -> None:
        """Vừa ghép đôi hoặc vừa bị gỡ: đếm lại từ 0, để hồ sơ mới không nhận số phút của hồ sơ trước."""
        self.used_sec, self.bonus_sec, self.group_used = 0.0, 0.0, {}
        self.continuous_active_sec = 0.0
        self._last_mono = mono_now  # khoảng thời gian trước khi ghép đôi không được tính
        self.persist()

    def add_bonus(self, seconds: float) -> None:
        self.bonus_sec += seconds
        self.persist()

    def clear_bonus(self) -> None:
        self.bonus_sec = 0.0
        self.persist()

    def remaining_sec(self, quota_min: int) -> float:
        """Thời gian còn lại hôm nay = hạn mức + giờ thưởng − đã dùng."""
        return quota_min * 60 + self.bonus_sec - self.used_sec

    def group_remaining_sec(self, group: str, budget_sec: int | None) -> float | None:
        if budget_sec is None:
            return None
        return budget_sec - self.group_used.get(group, 0.0)
