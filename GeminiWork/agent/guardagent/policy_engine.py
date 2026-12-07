"""Ed25519 signed policy verification, schedule evaluation & time-enforcement state machine."""
from __future__ import annotations

import base64
import datetime as dt
import json
from dataclasses import dataclass, field

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

NT6_SAFE_DOMAINS: tuple[str, ...] = ("tongdai111.vn", "moet.gov.vn", "chinhphu.vn")
WARN_MARKS_SEC = (600, 300, 60)  # 10m, 5m, 1m (F1.4)
GRACE_PERIOD_SEC = 60


class PolicyVerificationError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def canonical_json(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def verify_signed_envelope(envelope: dict, pubkey_b64: str, expected_kid_id: int, min_version: int) -> dict:
    try:
        body = envelope["body"]
        sig = base64.b64decode(envelope["signature"])
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(pubkey_b64))
        pub.verify(sig, canonical_json(body))
        ver = int(body.get("version", 0))
    except (KeyError, TypeError, ValueError, InvalidSignature):
        raise PolicyVerificationError("invalid_signature")
    if body.get("child_id") != expected_kid_id:
        raise PolicyVerificationError("kid_mismatch")
    if ver < min_version:
        raise PolicyVerificationError("version_rollback")
    return body


@dataclass
class ActivePolicy:
    body: dict

    @property
    def version(self) -> int:
        return int(self.body.get("version", 0))

    @property
    def guardian_name(self) -> str:
        return self.body.get("rule_owner") or "Bố mẹ"

    @property
    def tz_delta(self) -> dt.timedelta:
        return dt.timedelta(minutes=int(self.body.get("timezone_offset_min", 420)))

    def local_dt(self, utc_ts: float) -> dt.datetime:
        return dt.datetime.fromtimestamp(utc_ts, dt.timezone.utc).replace(tzinfo=None) + self.tz_delta

    def daily_quota_min(self, local: dt.datetime) -> int:
        q = self.body.get("quota", {})
        return int(q.get("weekend_min" if local.weekday() >= 5 else "weekday_min", 90))

    def schedule_allows(self, local: dt.datetime) -> bool:
        sched = self.body.get("schedule")
        if not isinstance(sched, list) or len(sched) != 7:
            return True
        row = sched[local.weekday()]
        slot = local.hour * 2 + (1 if local.minute >= 30 else 0)
        return len(row) == 48 and row[slot] == "1"

    def is_paused(self, utc_ts: float) -> bool:
        raw = self.body.get("pause_until")
        if not raw:
            return False
        try:
            exp = dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()
            return exp > utc_ts
        except ValueError:
            return False

    def safe_domains(self) -> set[str]:
        extra = self.body.get("safe_domains") or []
        portals = self.body.get("web", {}).get("school_portals") or []
        return {d.strip().lower() for d in (*NT6_SAFE_DOMAINS, *extra, *portals) if d}


@dataclass
class EnforcementOutcome:
    status: str  # active | grace | locked | paused
    reason: str = ""
    remaining_sec: float = 0.0
    grace_left: float = 0.0
    alerts: list[tuple[str, str]] = field(default_factory=list)


class TimeEnforcer:
    def __init__(self) -> None:
        self.manual_lock = False
        self.unlock_override_until: float | None = None
        self.schedule_override_until: float | None = None
        self.grace_deadline: float | None = None
        self._fired_marks: set[int] = set()
        self._day = ""
        self._prev_status = "active"

    def force_lock(self) -> None:
        self.manual_lock = True
        self.unlock_override_until = None
        self.grace_deadline = None

    def force_unlock(self, until_ts: float) -> None:
        self.manual_lock = False
        self.unlock_override_until = until_ts
        self.grace_deadline = None

    def add_bonus_minutes(self, now: float, minutes: int) -> None:
        self.manual_lock = False
        self.grace_deadline = None
        base = max(now, self.schedule_override_until or 0.0)
        self.schedule_override_until = base + minutes * 60.0

    def evaluate(
        self,
        *,
        now: float,
        day: str,
        remaining_sec: float,
        schedule_ok: bool,
        paused: bool,
        fail_open: bool = False,
    ) -> EnforcementOutcome:
        if day != self._day:
            self._day = day
            self._fired_marks.clear()
            self.grace_deadline = None

        if paused or fail_open:
            self.grace_deadline = None
            return self._emit(EnforcementOutcome("paused", "pause" if paused else "offline_open", remaining_sec))
        if self.manual_lock:
            self.grace_deadline = None
            return self._emit(EnforcementOutcome("locked", "parent", remaining_sec))
        if self.unlock_override_until and self.unlock_override_until > now:
            self.grace_deadline = None
            return self._emit(EnforcementOutcome("active", "override", remaining_sec))

        sched_pass = schedule_ok or (self.schedule_override_until is not None and self.schedule_override_until > now)
        if not sched_pass:
            self.grace_deadline = None
            return self._emit(EnforcementOutcome("locked", "schedule", 0.0))

        out = EnforcementOutcome("active", "", remaining_sec)
        for mark in WARN_MARKS_SEC:
            if remaining_sec > mark:
                self._fired_marks.discard(mark)
        for mark in sorted(WARN_MARKS_SEC):
            if 0 < remaining_sec <= mark and mark not in self._fired_marks:
                for m2 in WARN_MARKS_SEC:
                    if m2 >= mark:
                        self._fired_marks.add(m2)
                out.alerts.append(("quota_warning", str(mark // 60)))
                break

        if remaining_sec <= 0:
            if self.grace_deadline is None:
                self.grace_deadline = now + GRACE_PERIOD_SEC
            left = self.grace_deadline - now
            if left > 0:
                return self._emit(EnforcementOutcome("grace", "quota", 0.0, left, out.alerts))
            return self._emit(EnforcementOutcome("locked", "quota", 0.0, 0.0, out.alerts))

        self.grace_deadline = None
        return self._emit(out)

    def _emit(self, out: EnforcementOutcome) -> EnforcementOutcome:
        if out.status == "locked" and self._prev_status != "locked":
            out.alerts.append(("locked", out.reason))
        if out.status == "grace" and self._prev_status != "grace":
            out.alerts.append(("grace", str(GRACE_PERIOD_SEC)))
        self._prev_status = out.status
        return out
