"""GuardDaemon: 1-second control loop, F5.9 anti-abuse watchdog, DNS/Process/Time coordination."""
from __future__ import annotations

import collections
import logging
import os
import platform
import socket
import threading
import time
import uuid
from pathlib import Path

import psutil

from . import VERSION
from .dns_shield import BlockPageServer, DnsPacketEngine, DnsShieldServer, DomainFilter, DnsVerdict
from .ipc_bridge import IpcBridgeServer
from .monotonic_clock import MonotonicClock
from .policy_engine import ActivePolicy, PolicyVerificationError, TimeEnforcer, verify_signed_envelope
from .process_guard import AppPolicyRules, ProcessGuard
from .screen_meter import ScreenMeter
from .settings import AgentSettings
from .uplink import DeviceRevokedError, PinMismatchError, ServerUplink, UplinkOfflineError, UrgentWsLoop
from .vault import LocalVault, SecretVault
from .win_service import has_active_console_user, idle_seconds_win64

log = logging.getLogger("guardagent.daemon")


def machine_fingerprint() -> str:
    return f"{platform.node()}-{platform.machine()}-{os.environ.get('PROCESSOR_IDENTIFIER', 'x64')}"


class GuardDaemon:
    def __init__(self, cfg: AgentSettings, *, require_tray: bool = True):
        self.cfg = cfg
        self.state_dir = Path(cfg.state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.vault = LocalVault(self.state_dir / "agent_vault.db")
        self.secrets = SecretVault(self.state_dir / "secrets")
        self.uplink = ServerUplink(cfg.server_url, spki_pin=cfg.spki_pin, ca_bundle=cfg.ca_bundle, secret_vault=self.secrets)

        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._incidents: list[dict] = []
        self._notifications: collections.deque[dict] = collections.deque(maxlen=40)
        self._block_reasons: dict[str, str] = {}

        self.clock = MonotonicClock(self.vault, drift_threshold=cfg.clock_drift_sec, on_incident=self._queue_incident)
        cached_pol = self.vault.get("active_policy") or {"version": 0, "quota": {"weekday_min": 90, "weekend_min": 150}}
        self.policy = ActivePolicy(cached_pol)
        today = self.policy.local_dt(self.clock.now()).date().isoformat()
        self.meter = ScreenMeter(self.vault, today, time.monotonic())
        self.enforcer = TimeEnforcer()
        self.status = "active" if self.uplink.is_paired() else "unpaired"
        self.lock_reason = ""

        # F5.9 anti-abuse state: strictly tracks last time Tray proved icon_visible=True!
        self.require_tray = require_tray
        self.tray_state: dict = {"last_icon_ok": None, "icon_visible": False, "idle_sec": 0.0, "session_locked": False}
        self._last_hb = 0.0
        self._last_app_scan = 0.0

        self.domain_filter = DomainFilter(
            self.policy,
            server_hosts={self._server_hostname()},
            paused_fn=lambda: self.policy.is_paused(self.clock.now()),
            group_exhausted_fn=self._group_exhausted,
        )
        self.dns_engine = DnsPacketEngine(
            self.domain_filter,
            [(u, 53) for u in cfg.upstreams],
            on_block=self._on_domain_blocked,
            on_allow=lambda sld: self.record_event("domain_query", sld, 0),
            enabled_fn=lambda: self.uplink.is_paired(),
        )
        self.proc_guard = ProcessGuard(
            rules_fn=lambda: AppPolicyRules(self.policy.body),
            record_event=self.record_event,
            on_block_ui=self._on_app_blocked,
            is_group_exhausted=self._group_exhausted,
            enforce_fn=lambda: self.uplink.is_paired() and not self.policy.is_paused(self.clock.now()),
        )

        self.dns_server: DnsShieldServer | None = None
        self.blockpage: BlockPageServer | None = None
        self.ipc = IpcBridgeServer(self, self.state_dir, cfg.ipc_port)
        self.ws = UrgentWsLoop(self.uplink, self._on_ws_message, self._on_revoked)

    def _server_hostname(self) -> str:
        from urllib.parse import urlparse

        return urlparse(self.cfg.server_url).hostname or "127.0.0.1"

    def _queue_incident(self, inc: dict) -> None:
        with self._lock:
            self._incidents.append(inc)

    def _group_exhausted(self, group: str) -> bool:
        b = (self.policy.body.get("app_groups") or {}).get(group, {}).get("budget_min")
        return self.meter.group_exhausted(group, b)

    def _on_domain_blocked(self, sld: str, verdict: DnsVerdict) -> None:
        with self._lock:
            self._block_reasons[sld] = verdict.reason
        self.record_event("blocked_domain", sld, 0)

    def _on_app_blocked(self, app_name: str, reason: str) -> None:
        with self._lock:
            self._notifications.append({"kind": "app_blocked", "app": app_name, "reason": reason, "ts": time.time()})

    def tray_visibly_alive(self) -> bool:
        with self._lock:
            last_ok = self.tray_state["last_icon_ok"]
            vis = self.tray_state["icon_visible"]
        return bool(vis and last_ok is not None and (time.monotonic() - last_ok) <= self.cfg.tray_timeout_sec)

    def collecting_allowed(self) -> bool:
        """F5.9: strictly zero data collection when Tray icon is hidden/unavailable."""
        return (not self.require_tray) or self.tray_visibly_alive()

    def on_tray_heartbeat(self, data: dict) -> None:
        if self.cfg.mode == "service":
            pid = data.get("pid")
            if not isinstance(pid, int) or pid <= 0:
                return
            try:
                cmd = " ".join(psutil.Process(pid).cmdline()).lower()
                if "guardagent.tray_ui" not in cmd:
                    return
            except Exception:
                return
        now_m = time.monotonic()
        vis = bool(data.get("icon_visible", False))
        with self._lock:
            self.tray_state["icon_visible"] = vis
            if vis:
                # Advance liveness timestamp ONLY when icon is genuinely visible (F5.9!)
                self.tray_state["last_icon_ok"] = now_m
            self.tray_state["idle_sec"] = max(0.0, float(data.get("idle_sec", 0.0)))
            if self.cfg.mode == "dev":
                self.tray_state["session_locked"] = bool(data.get("session_locked", False))

    def record_event(self, etype: str, subject: str, duration_sec: int = 0) -> None:
        if not self.uplink.is_paired() or not self.collecting_allowed():
            return
        ev = {
            "idem_key": str(uuid.uuid4()),
            "ts": self.clock.now(),
            "type": etype,
            "subject": subject.strip().lower()[:120],
            "duration_sec": max(0, int(duration_sec)),
            "policy_id": None,
        }
        self.vault.push_event(ev, time.time())

    def apply_signed_policy(self, envelope: dict) -> bool:
        try:
            body = verify_signed_envelope(
                envelope, self.uplink.policy_pubkey, self.uplink.kid_id, self.policy.version
            )
        except PolicyVerificationError as exc:
            self._queue_incident({"type": "policy_rejected", "reason": exc.code})
            return False
        with self._lock:
            self.policy = ActivePolicy(body)
            self.vault.put("active_policy", body)
            self.domain_filter.apply_policy(self.policy)
            self.dns_engine.clear_cache()
        return True

    def pair_with_code(self, code: str) -> None:
        res = self.uplink.enroll(code, machine_fingerprint(), socket.gethostname(), VERSION)
        self.clock.sync_server_utc(res["server_time"])
        self.apply_signed_policy(res["policy"])
        self.status = "active"

    def submit_kid_request(self, body: dict) -> tuple[bool, str]:
        try:
            self.uplink.send_request(body)
            return True, "Đã gửi lời nhắn cho bố mẹ thành công!"
        except Exception as exc:
            return False, str(exc)

    def build_kid_portal_url(self) -> str:
        try:
            code = self.uplink.mint_kid_ticket()
            return f"{self.cfg.server_url}/#/kid?code={code}"
        except Exception:
            return ""

    def _handle_directive(self, d: dict) -> None:
        kind = d.get("kind")
        payload = d.get("payload") or {}
        now = self.clock.now()
        if kind == "lock":
            self.enforcer.force_lock()
        elif kind == "unlock":
            self.enforcer.force_unlock(now + 12 * 3600)
        elif kind == "add_time":
            mins = int(payload.get("minutes", 15))
            self.meter.grant_bonus(mins * 60.0)
            self.enforcer.add_bonus_minutes(now, mins)
        elif kind == "wipe":
            self.vault.wipe_usage_and_events()
            self.meter.reset_memory()
            self.proc_guard.reset()
            with self._lock:
                self._block_reasons.clear()
        elif kind == "sync_verifier" and payload.get("verifier"):
            self.uplink.uninstall_verifier = str(payload["verifier"])
            self.uplink._save_creds()
        elif kind == "request_reply":
            with self._lock:
                self._notifications.append({"kind": "request_reply", "payload": payload, "ts": time.time()})

    def _on_ws_message(self, msg: dict) -> None:
        mtype = msg.get("type")
        if mtype == "policy_update" and isinstance(msg.get("policy"), dict):
            self.apply_signed_policy(msg["policy"])
        elif mtype == "directive" and isinstance(msg.get("directive"), dict):
            self._handle_directive(msg["directive"])

    def _on_revoked(self) -> None:
        self.uplink.clear_pairing()
        self.status = "unpaired"
        self.enforcer.force_unlock(time.time() + 3600)

    def ipc_snapshot(self) -> dict:
        local = self.policy.local_dt(self.clock.now())
        quota = self.policy.daily_quota_min(local)
        rem = max(0, int(self.meter.remaining_sec(quota)))
        with self._lock:
            notes = list(self._notifications)
            self._notifications.clear()
        return {
            "paired": self.uplink.is_paired(),
            "status": self.status,
            "lock_reason": self.lock_reason,
            "guardian": self.policy.guardian_name,
            "used_min": round(self.meter.used_sec / 60),
            "quota_min": quota,
            "remaining_sec": rem,
            "policy_version": self.policy.version,
            "notifications": notes,
        }

    def start(self) -> None:
        self.ipc.start()
        if self.cfg.enable_dns:
            try:
                self.dns_server = DnsShieldServer(self.dns_engine, self.cfg.dns_host, self.cfg.dns_port)
                self.dns_server.start()
                self.blockpage = BlockPageServer(lambda h: self._block_reasons.get(h, ""), self.cfg.blockpage_port)
                self.blockpage.start()
            except OSError as exc:
                log.warning("DNS/BlockPage bind skipped: %s", exc)
        self.ws.start()
        threading.Thread(target=self._loop, daemon=True, name="guard-tick").start()

    def stop(self) -> None:
        self._stop.set()
        self.ws.stop()
        self.ipc.stop()
        if self.dns_server:
            self.dns_server.stop()
        if self.blockpage:
            self.blockpage.stop()
        self.meter.flush()
        self.clock.save()
        self.vault.close()

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self._tick()
            except Exception as exc:
                log.exception("Tick error: %s", exc)
            self._stop.wait(1.0)

    def _tick(self) -> None:
        now_m = time.monotonic()
        self.clock.check_drift()
        now_u = self.clock.now()
        local = self.policy.local_dt(now_u)
        day_iso = local.date().isoformat()
        self.meter.advance_day(day_iso)

        if not self.uplink.is_paired():
            self.status = "unpaired"
            return

        # Service mode boot-screen check: never count phantom usage when no user is logged in!
        user_logged_in = True if self.cfg.mode == "dev" else has_active_console_user()
        idle_s = self.tray_state["idle_sec"] if self.cfg.mode == "dev" else idle_seconds_win64()
        sess_locked = (not user_logged_in) or bool(self.tray_state["session_locked"])

        active_groups: set[str] = set()
        if self.cfg.enable_process_guard and now_m - self._last_app_scan >= 2.0:
            self._last_app_scan = now_m
            active_groups = self.proc_guard.scan(now_u)

        quota_min = self.policy.daily_quota_min(local)
        rem_sec = self.meter.remaining_sec(quota_min)
        outcome = self.enforcer.evaluate(
            now=now_u,
            day=day_iso,
            remaining_sec=rem_sec,
            schedule_ok=self.policy.schedule_allows(local),
            paused=self.policy.is_paused(now_u),
        )
        self.status = outcome.status
        self.lock_reason = outcome.reason

        counting = ScreenMeter.should_count(
            session_locked=sess_locked,
            idle_sec=idle_s,
            idle_limit=self.cfg.idle_limit_sec,
            ogk_locked=(outcome.status == "locked"),
            paused=(outcome.status == "paused"),
            in_grace=(outcome.status == "grace"),
        )
        self.meter.step(now_m, counting, active_groups, idle_sec=idle_s, idle_limit=self.cfg.idle_limit_sec)

        for kind, val in outcome.alerts:
            self.record_event(kind if kind != "grace" else "quota_warning", val, 0)
            with self._lock:
                self._notifications.append({"kind": kind, "value": val, "ts": time.time()})

        if now_m - self._last_hb >= 60.0:
            self._last_hb = now_m
            self._sync_server(day_iso, quota_min)

    def _sync_server(self, day_iso: str, quota_min: int) -> None:
        with self._lock:
            incs = list(self._incidents)
            self._incidents.clear()
        try:
            hb, rtt = self.uplink.heartbeat(
                {
                    "policy_version": self.policy.version,
                    "status": self.status,
                    "used_today_sec": int(self.meter.used_sec),
                    "remaining_sec": int(self.meter.remaining_sec(quota_min)),
                    "day": day_iso,
                    "agent_version": VERSION,
                    "acked_ids": [],
                    "incidents": incs,
                }
            )
            self.clock.sync_server_utc(hb["server_time"], rtt)
            if hb.get("policy_version", 0) > self.policy.version:
                pol_res = self.uplink.fetch_policy()
                self.apply_signed_policy(pol_res["policy"])
            for d in hb.get("directives", []):
                self._handle_directive(d)
            batch = self.vault.peek_events(200)
            if batch:
                res = self.uplink.push_events(batch)
                done = res.get("accepted", []) + res.get("duplicate", []) + res.get("rejected", [])
                self.vault.drop_events(done)
        except PinMismatchError:
            with self._lock:
                self._notifications.append({"kind": "pin_mismatch", "ts": time.time()})
        except DeviceRevokedError:
            self._on_revoked()
        except UplinkOfflineError:
            with self._lock:
                self._incidents = incs + self._incidents
