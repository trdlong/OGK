"""Anti-clock-tamper monotonic timekeeper (F1.5, M6): blocks BOTH backward rollback AND offline forward jump."""
from __future__ import annotations

import threading
import time
from collections.abc import Callable


class MonotonicClock:
    def __init__(
        self,
        vault,
        drift_threshold: float = 120.0,
        wall_fn: Callable[[], float] = time.time,
        mono_fn: Callable[[], float] = time.monotonic,
        on_incident: Callable[[dict], None] | None = None,
    ):
        self.vault = vault
        self.drift_threshold = drift_threshold
        self.wall_fn = wall_fn
        self.mono_fn = mono_fn
        self.on_incident = on_incident or (lambda _inc: None)
        self._lock = threading.RLock()
        self.tamper_flagged = False

        now_w = wall_fn()
        saved = vault.get("trusted_clock_ts")
        anchor = now_w
        if saved is not None:
            prev_f = float(saved)
            if now_w < prev_f - drift_threshold:
                anchor = prev_f
                self.tamper_flagged = True
                self.on_incident({"type": "clock_tamper", "kind": "startup_rollback", "drift_sec": round(now_w - prev_f)})
            elif now_w > prev_f + 36 * 3600:
                self.on_incident({"type": "clock_tamper", "kind": "startup_forward_jump", "drift_sec": round(now_w - prev_f)})
        self._anchor_wall = anchor
        self._anchor_mono = mono_fn()

    def now(self) -> float:
        with self._lock:
            return self._anchor_wall + (self.mono_fn() - self._anchor_mono)

    def check_drift(self) -> float:
        drift = self.wall_fn() - self.now()
        if abs(drift) > self.drift_threshold:
            if not self.tamper_flagged:
                self.tamper_flagged = True
                kind = "backward_jump" if drift < 0 else "forward_jump"
                self.on_incident({"type": "clock_tamper", "kind": kind, "drift_sec": round(drift)})
        elif self.tamper_flagged:
            self.tamper_flagged = False
        return drift

    def sync_server_utc(self, server_ts: float, rtt_sec: float = 0.0) -> None:
        est = server_ts + max(0.0, rtt_sec) / 2.0
        with self._lock:
            self._anchor_wall = est
            self._anchor_mono = self.mono_fn()
        drift = self.wall_fn() - est
        if abs(drift) > self.drift_threshold:
            if not self.tamper_flagged:
                self.on_incident({"type": "clock_tamper", "kind": "server_mismatch", "drift_sec": round(drift)})
            self.tamper_flagged = True
        else:
            self.tamper_flagged = False

    def save(self) -> None:
        self.vault.put("trusted_clock_ts", self.now())
