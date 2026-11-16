"""Chống chỉnh đồng hồ hệ thống (F1.5, M6).

Ý tưởng: không tin đồng hồ tường (giờ Windows — trẻ đổi được). Dùng "giờ tin cậy":

    giờ_tin_cậy = mốc_giờ + (đồng_hồ_đơn_điệu_hiện_tại − đồng_hồ_đơn_điệu_lúc_đặt_mốc)

- Đồng hồ đơn điệu (`time.monotonic()`) chỉ tăng, không bị ảnh hưởng khi đổi giờ Windows.
- Mốc giờ được đặt: (a) lúc khởi động = giờ tường, NHƯNG không nhỏ hơn "mốc tin cậy cuối" đã lưu;
  (b) mỗi heartbeat = giờ máy chủ (+ nửa thời gian khứ hồi) — nguồn có thẩm quyền.
- Mỗi nhịp so giờ tường với giờ tin cậy: chênh > ngưỡng (mặc định 120 giây) → ghi sự cố
  `clock_tamper` một lần, tiếp tục dùng giờ tin cậy để xét ngày và lịch → lùi đồng hồ không làm
  đặt lại quota.
- Ngoại lệ có chủ đích: khi NGOẠI TUYẾN, giờ tường nhảy TỚI (ví dụ máy vừa ngủ dậy, đồng hồ đơn
  điệu có thể không đếm lúc ngủ) thì chấp nhận để không khóa nhầm qua đêm; vẫn ghi sự cố. Nhảy LÙI
  không bao giờ được chấp nhận. Khi có mạng, mọi sai lệch đều được giờ máy chủ sửa.

Vì sao ngưỡng 120 giây: lớn hơn nhiều so với sai lệch bình thường của đồng hồ PC (vài giây/ngày, đồng
bộ NTP), độ trễ mạng, và nhịp heartbeat 60 giây; nhỏ hơn nhiều so với lợi ích khi gian lận (≥ vài phút).
"""
from __future__ import annotations

import time
from collections.abc import Callable


class ClockGuard:
    def __init__(self, store, threshold: float = 120.0, wall: Callable[[], float] = time.time,
                 mono: Callable[[], float] = time.monotonic, on_incident: Callable[[dict], None] | None = None,
                 is_online: Callable[[], bool] = lambda: False):
        self.store = store
        self.threshold = threshold
        self.wall = wall
        self.mono = mono
        self.on_incident = on_incident or (lambda inc: None)
        self.is_online = is_online
        self.tamper_active = False
        self.server_synced = False
        w = wall()
        last = store.get("last_trusted_ts")
        anchor = w
        if last is not None and w < float(last) - threshold:
            # Giờ hệ thống lùi về trước mốc tin cậy cuối (kể cả qua khởi động lại) → không tin.
            anchor = float(last)
            self._incident("wall_before_last_trusted", w - float(last))
            self.tamper_active = True
        self._anchor_wall = anchor
        self._anchor_mono = mono()

    def _incident(self, kind: str, drift: float) -> None:
        self.on_incident({"type": "clock_tamper", "kind": kind, "drift_sec": round(drift)})

    def trusted_now(self) -> float:
        """Giờ tin cậy (epoch giây, UTC)."""
        return self._anchor_wall + (self.mono() - self._anchor_mono)

    def check(self) -> float:
        """Gọi mỗi nhịp 1 giây. Trả về độ lệch (giờ tường − giờ tin cậy)."""
        drift = self.wall() - self.trusted_now()
        if abs(drift) > self.threshold:
            if drift > 0 and not self.is_online() and not self.server_synced:
                # Ngoại tuyến + nhảy tới: chấp nhận (xem docstring), vẫn ghi lại.
                self._incident("forward_jump_offline_accepted", drift)
                self._reanchor(self.wall())
                return drift
            if not self.tamper_active:
                self.tamper_active = True
                self._incident("drift", drift)
        elif self.tamper_active:
            self.tamper_active = False  # đồng hồ đã được chỉnh lại đúng
        return drift

    def _reanchor(self, wall_value: float) -> None:
        self._anchor_wall = wall_value
        self._anchor_mono = self.mono()

    def on_server_time(self, server_ts: float, rtt: float = 0.0) -> None:
        """Đặt lại mốc theo giờ máy chủ (P2/M6). Báo sự cố nếu giờ máy lệch máy chủ quá ngưỡng."""
        estimated = server_ts + rtt / 2
        drift = self.wall() - estimated
        self._reanchor(estimated)
        self.server_synced = True
        if abs(drift) > self.threshold:
            if not self.tamper_active:
                self._incident("wall_vs_server", drift)
            self.tamper_active = True
        else:
            self.tamper_active = False

    def persist(self) -> None:
        """Lưu mốc tin cậy cuối (gọi mỗi 10 giây cùng bộ đếm)."""
        self.store.set("last_trusted_ts", self.trusted_now())
