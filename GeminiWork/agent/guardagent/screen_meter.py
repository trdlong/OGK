"""High-accuracy active screen-time meter (F1.1, F1.3, F1.6): retroactively trims 5-min idle tail."""
from __future__ import annotations

MAX_STEP_SEC = 5.0
FLUSH_INTERVAL = 10.0


class ScreenMeter:
    def __init__(self, vault, day: str, mono_start: float):
        self.vault = vault
        self.day = day
        m = vault.load_meter(day)
        self.used_sec: float = float(m["used_sec"])
        self.group_sec: dict[str, float] = {k: float(v) for k, v in m["groups"].items()}
        self.bonus_sec: float = float(m["bonus_sec"])
        self._last_mono = mono_start
        self._last_flush = mono_start
        self.continuous_sec = 0.0
        self._idle_active = False
        self._tail_sec = 0.0
        self._tail_groups: dict[str, float] = {}

    def advance_day(self, new_day: str) -> bool:
        """Accept ONLY strictly forward day rollover (prevents quota reset via clock rollback)."""
        if new_day <= self.day:
            return False
        self.flush()
        self.day = new_day
        m = self.vault.load_meter(new_day)
        self.used_sec = float(m["used_sec"])
        self.group_sec = {k: float(v) for k, v in m["groups"].items()}
        self.bonus_sec = float(m["bonus_sec"])
        self._idle_active = False
        self._tail_sec = 0.0
        self._tail_groups.clear()
        return True

    def reset_memory(self) -> None:
        self.used_sec = 0.0
        self.group_sec.clear()
        self.bonus_sec = 0.0
        self.continuous_sec = 0.0
        self._idle_active = False
        self._tail_sec = 0.0
        self._tail_groups.clear()

    @staticmethod
    def should_count(
        *,
        session_locked: bool,
        idle_sec: float,
        idle_limit: float,
        ogk_locked: bool,
        paused: bool,
        in_grace: bool = False,
    ) -> bool:
        return (not session_locked) and (idle_sec < idle_limit) and (not ogk_locked) and (not paused) and (not in_grace)

    def step(
        self,
        mono_now: float,
        counting: bool,
        active_groups: set[str] | None = None,
        *,
        idle_sec: float = 0.0,
        idle_limit: float = 300.0,
    ) -> float:
        dt_sec = mono_now - self._last_mono
        self._last_mono = mono_now
        if dt_sec <= 0:
            return 0.0
        dt_sec = min(dt_sec, MAX_STEP_SEC)

        if idle_sec >= idle_limit:
            if not self._idle_active and self._tail_sec > 0:
                self.used_sec = max(0.0, self.used_sec - self._tail_sec)
                for g, gt in self._tail_groups.items():
                    if g in self.group_sec:
                        self.group_sec[g] = max(0.0, self.group_sec[g] - gt)
                self._tail_sec = 0.0
                self._tail_groups.clear()
            self._idle_active = True
        else:
            self._idle_active = False
            if idle_sec < 2.0:
                self._tail_sec = 0.0
                self._tail_groups.clear()

        if not counting:
            self.continuous_sec = 0.0
            self._maybe_flush(mono_now)
            return 0.0

        self.used_sec += dt_sec
        self.continuous_sec += dt_sec
        if idle_sec >= 2.0:
            self._tail_sec = min(idle_limit, self._tail_sec + dt_sec)
        for g in active_groups or ():
            self.group_sec[g] = self.group_sec.get(g, 0.0) + dt_sec
            if idle_sec >= 2.0:
                self._tail_groups[g] = min(idle_limit, self._tail_groups.get(g, 0.0) + dt_sec)

        self._maybe_flush(mono_now)
        return dt_sec

    def _maybe_flush(self, mono_now: float) -> None:
        if mono_now - self._last_flush >= FLUSH_INTERVAL:
            self.flush()
            self._last_flush = mono_now

    def flush(self) -> None:
        self.vault.save_meter(self.day, self.used_sec, self.group_sec, self.bonus_sec)

    def grant_bonus(self, seconds: float) -> None:
        self.bonus_sec += seconds
        self.flush()

    def remaining_sec(self, daily_quota_min: int) -> float:
        return daily_quota_min * 60.0 + self.bonus_sec - self.used_sec

    def group_exhausted(self, group: str, budget_min: int | None) -> bool:
        if budget_min is None:
            return False
        return self.group_sec.get(group, 0.0) >= budget_min * 60.0
