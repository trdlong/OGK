"""Process watcher & blocker with SHA-256 rename detection, multi-process dedup & NT4 notifications (F2.1, F2.2)."""
from __future__ import annotations

import hashlib
import os
import threading
from collections.abc import Callable
from dataclasses import dataclass

import psutil

# OS-critical & transparency processes (Task Manager is NEVER blocked — DANH MỤC CẤM!)
PROTECTED_EXES = frozenset({
    "system", "registry", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe",
    "lsass.exe", "svchost.exe", "dwm.exe", "explorer.exe", "taskmgr.exe", "logonui.exe", "lockapp.exe",
    "conhost.exe", "python.exe", "pythonw.exe", "pythonservice.exe", "cmd.exe", "powershell.exe", "pwsh.exe",
    "windowsterminal.exe", "sihost.exe", "taskhostw.exe", "runtimebroker.exe", "ctfmon.exe", "audiodg.exe",
})

NOISY_DAEMONS = frozenset({
    "onedrive.exe", "msedgewebview2.exe", "crashpad_handler.exe", "searchindexer.exe",
    "backgroundtaskhost.exe", "dllhost.exe", "wmiprvse.exe", "smartscreen.exe",
})

NOTIFY_COOLDOWN_SEC = 5.0


class ExeHashCache:
    """Caches SHA-256 by (path, mtime_ns, size) to avoid redundant disk reads."""

    def __init__(self) -> None:
        self._cache: dict[str, tuple[int, int, str]] = {}
        self._lock = threading.Lock()

    def digest(self, exe_path: str | None) -> str | None:
        if not exe_path:
            return None
        try:
            st = os.stat(exe_path)
            with self._lock:
                hit = self._cache.get(exe_path)
                if hit and hit[0] == st.st_mtime_ns and hit[1] == st.st_size:
                    return hit[2]
            h = hashlib.sha256()
            with open(exe_path, "rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    h.update(chunk)
            val = h.hexdigest()
            with self._lock:
                if len(self._cache) > 1000:
                    self._cache.clear()
                self._cache[exe_path] = (st.st_mtime_ns, st.st_size, val)
            return val
        except OSError:
            return None


@dataclass
class AppDecision:
    action: str  # block | allow | track
    app_name: str
    group: str | None = None
    reason: str = ""
    matched_hash: bool = False


class AppPolicyRules:
    def __init__(self, policy_body: dict):
        apps = policy_body.get("apps", {})
        self.owner = policy_body.get("rule_owner") or "Bố mẹ"
        self.block = apps.get("block", [])
        self.allow = apps.get("allow", [])
        self.assign = apps.get("assign", [])
        self.any_sha = any(
            bool((r.get("sha256") or "").strip()) for grp in (self.block, self.allow, self.assign) for r in grp
        )

    @staticmethod
    def _match(rule: dict, low_name: str, sha: str | None, strict_sha: bool) -> str | None:
        r_sha = (rule.get("sha256") or "").strip().lower()
        if r_sha and sha and r_sha == sha:
            return "hash"
        if strict_sha and r_sha:
            return None
        return "name" if (rule.get("name") or "").strip().lower() == low_name else None

    def evaluate(self, name: str, sha: str | None) -> AppDecision:
        low = name.lower()
        for r in self.block:
            how = self._match(r, low, sha, strict_sha=False)
            if how:
                return AppDecision(
                    "block",
                    (r.get("name") or low).lower(),
                    r.get("group"),
                    r.get("reason") or f"{self.owner} đã đặt quy tắc tạm chặn ứng dụng này.",
                    matched_hash=(how == "hash"),
                )
        for r in self.allow:
            if self._match(r, low, sha, strict_sha=True):
                return AppDecision("allow", (r.get("name") or low).lower(), r.get("group"))
        for r in self.assign:
            if self._match(r, low, sha, strict_sha=False):
                return AppDecision("track", (r.get("name") or low).lower(), r.get("group"))
        return AppDecision("track", low, None)


def _live_processes() -> list[dict]:
    out = []
    for p in psutil.process_iter(["pid", "name", "exe"]):
        try:
            info = p.info
            if info.get("name"):
                out.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return out


def _terminate_pid(pid: int) -> None:
    try:
        p = psutil.Process(pid)
        p.terminate()
        try:
            p.wait(timeout=2.0)
        except psutil.TimeoutExpired:
            p.kill()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass


class ProcessGuard:
    def __init__(
        self,
        *,
        rules_fn: Callable[[], AppPolicyRules],
        record_event: Callable[[str, str, int], None],
        on_block_ui: Callable[[str, str], None],
        is_group_exhausted: Callable[[str], bool],
        enforce_fn: Callable[[], bool] = lambda: True,
        list_fn: Callable[[], list[dict]] | None = None,
        kill_fn: Callable[[int], None] | None = None,
    ):
        self.rules_fn = rules_fn
        self.record_event = record_event
        self.on_block_ui = on_block_ui
        self.is_group_exhausted = is_group_exhausted
        self.enforce_fn = enforce_fn
        self.list_fn = list_fn or _live_processes
        self.kill_fn = kill_fn or _terminate_pid
        self.hashes = ExeHashCache()
        # Deduplicated by normalized app_name (NOT per-PID) so Chrome's 12 tabs count 1x!
        self.active: dict[str, tuple[float, str | None]] = {}
        self._cooldowns: dict[str, float] = {}
        self._lock = threading.RLock()
        self._self_pids = {os.getpid(), os.getppid()}

    def reset(self) -> None:
        with self._lock:
            self.active.clear()
            self._cooldowns.clear()

    def scan(self, now: float) -> set[str]:
        rules = self.rules_fn()
        enforce = self.enforce_fn()
        seen: dict[str, str | None] = {}
        active_groups: set[str] = set()

        for p in self.list_fn():
            pid = p["pid"]
            name = (p.get("name") or "").strip().lower()
            exe = p.get("exe")
            if pid in self._self_pids or not name:
                continue

            sha = self.hashes.digest(exe) if (exe and rules.any_sha) else None
            dec = rules.evaluate(name, sha)

            if name in PROTECTED_EXES and not (dec.action == "block" and dec.matched_hash):
                continue

            if enforce:
                if dec.action == "block":
                    self._stop_and_explain(pid, dec.app_name, dec.reason, now)
                    continue
                if dec.group and dec.action != "allow" and self.is_group_exhausted(dec.group):
                    self._stop_and_explain(
                        pid,
                        dec.app_name,
                        f"Hôm nay em đã dùng hết ngân sách cho nhóm ứng dụng này. Luật do {rules.owner} đặt.",
                        now,
                    )
                    continue

            if name in NOISY_DAEMONS:
                continue
            seen[dec.app_name] = dec.group
            if dec.group:
                active_groups.add(dec.group)

        with self._lock:
            for app_name, grp in seen.items():
                if app_name not in self.active:
                    self.active[app_name] = (now, grp)
                    self.record_event("app_start", app_name, 0)
            for app_name in list(self.active.keys()):
                if app_name not in seen:
                    started, _ = self.active.pop(app_name)
                    dur = max(1, int(round(now - started)))
                    self.record_event("app_stop", app_name, dur)
        return active_groups

    def _stop_and_explain(self, pid: int, app_name: str, reason: str, now: float) -> None:
        self.kill_fn(pid)
        with self._lock:
            if app_name in self.active:
                started, _ = self.active.pop(app_name)
                self.record_event("app_stop", app_name, max(1, int(round(now - started))))
            last = self._cooldowns.get(app_name, -999.0)
            if now - last >= NOTIFY_COOLDOWN_SEC:
                self._cooldowns[app_name] = now
                self.record_event("blocked_app", app_name, 0)
                self.on_block_ui(app_name, reason)
