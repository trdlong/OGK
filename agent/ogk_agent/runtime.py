"""Bộ điều phối OGK-Agent: ghép các thành phần lõi lại và chạy vòng nhịp 1 giây.

Một nhịp (tick):
    1. ClockGuard.check()           → giờ tin cậy, phát hiện chỉnh đồng hồ (F1.5)
    2. Xác định ngày/giờ địa phương  → đổi ngày thì đặt lại bộ đếm (chỉ khi ngày TIẾN)
    3. Timekeeper.tick()            → cộng giờ nếu đang dùng thật (F1.3) + ngân sách nhóm (F1.6)
    4. Enforcer.step()              → active / grace / locked / paused (F1.1, F1.2, F1.4)
    5. Tín hiệu → ghi sự kiện + thông báo cho Tray (cảnh báo, khóa…)
    6. Giám sát biểu tượng khay (F5.9) và dự phòng khóa bằng ngắt phiên (chế độ service)

Các luồng nền: DNS proxy (UDP+TCP), trang giải thích, API cục bộ cho Tray, quét ứng dụng,
heartbeat 60 giây, WebSocket lệnh khẩn.
"""
from __future__ import annotations

import collections
import datetime as dt
import math
import logging
import threading
import time
from pathlib import Path

from . import VERSION
from .apps.app_controller import AppController, AppRules
from .config import AgentConfig
from .core.clock_guard import ClockGuard
from .core.enforcer import Decision, Enforcer
from .core.events import EventRecorder
from .core.policy import (EMERGENCY_NUMBERS, Policy, PolicyRejected, default_unpaired_policy, fallback_paired_policy,
                          verify_envelope)
from .core.timekeeper import Timekeeper
from .dns.blockpage import BlockPageServer
from .dns.connection_guard import ConnectionGuard
from .dns.tls_notice import TlsNoticeServer
from .dns.matcher import Decision as DnsDecision
from .dns.matcher import DomainMatcher
from .dns.proxy import DnsProxy, DnsResolver
from .ipc.local_api import LocalApiServer
from .platform.base import Platform
from .storage.local_db import LocalStore
from .storage.secrets import SecretStore
from .sync.api_client import ApiClient, ApiError, OfflineError
from .sync.heartbeat import SyncLoop
from .sync.ws_client import WsClient

log = logging.getLogger("ogk.runtime")

# Một lần mở trang sinh ra nhiều kết nối (Edge thử https 2–8 lần rồi mới sang http) → gộp thành một lần báo.
BLOCK_NOTIFY_GAP_SEC = 3
LOCK_OVERLAY_GRACE_SEC = 12  # Tray báo "lớp phủ đã hiện" theo nhịp 5 giây: chờ hơn hai nhịp rồi mới coi là không hiện được
BLOCK_NOTIFY_WINDOW_SEC, BLOCK_NOTIFY_MAX = 120, 8  # một trang: tối đa 8 lần báo trong 2 phút
APP_SCAN_MAX_GAP = 10  # hai lượt quét ứng dụng cách nhau lâu hơn 10 giây (máy ngủ) thì chỉ tính 10 giây

STATE_TEXT = {
    "active": "Đang dùng máy",
    "grace": "Sắp hết giờ — em lưu bài nhé",
    "locked": "Máy đang tạm nghỉ",
    "paused": "Bố/mẹ đang tạm tắt kiểm soát",
    "unpaired": "Chưa ghép đôi với bố mẹ",
}
LOCK_REASON_TEXT = {
    "quota": "Hôm nay em đã dùng máy đủ rồi. Hẹn gặp lại ngày mai!",
    "schedule": "Bây giờ là giờ nghỉ theo lịch bố mẹ đã đặt.",
    "parent": "Bố mẹ vừa tạm khóa máy.",
}

WEEKDAY_TEXT = ["thứ Hai", "thứ Ba", "thứ Tư", "thứ Năm", "thứ Sáu", "thứ Bảy", "Chủ Nhật"]


def when_text(at: dt.datetime, now: dt.datetime) -> str:
    """'15:00', '6:00 ngày mai', '7:30 thứ Bảy' — câu ngắn trẻ đọc được."""
    hhmm = f"{at.hour}:{at.minute:02d}"
    days = (at.date() - now.date()).days
    if days <= 0:
        return hhmm
    return f"{hhmm} ngày mai" if days == 1 else f"{hhmm} {WEEKDAY_TEXT[at.weekday()]}"


class AgentRuntime:
    def __init__(self, cfg: AgentConfig, platform: Platform, *, wall=time.time, mono=time.monotonic,
                 secrets: SecretStore | None = None, tray_required: bool = True):
        self.cfg = cfg
        self.platform = platform
        self.wall = wall
        self.mono = mono
        self.tray_required = tray_required
        data = Path(cfg.data_dir)
        data.mkdir(parents=True, exist_ok=True)
        self.store = LocalStore(data / "agent.db")
        self.secrets = secrets if secrets is not None else SecretStore(data / "token.bin", platform.machine_secret_scope)
        self.api = ApiClient(cfg.server_url, cfg.pin_sha256, cfg.ca_file or None, self.secrets)
        self._lock = threading.RLock()
        self.sync = SyncLoop(self.api, self.store, self)
        self.ws = WsClient(self.api, self)
        self.clock = ClockGuard(self.store, cfg.clock_threshold_seconds, wall, mono,
                                on_incident=self.add_incident, is_online=lambda: self.sync.online)
        self.policy = self._load_cached_policy()
        local = self.policy.local_time(self.clock.trusted_now())
        self.timekeeper = Timekeeper(self.store, local.date().isoformat(), mono())
        self.enforcer = Enforcer()
        saved = self.store.get("enforcer", {})
        self.enforcer.manual_lock = bool(saved.get("manual_lock"))
        self.enforcer.lock_at = saved.get("lock_at")  # tắt máy trong lúc đếm ngược thì bật lại vẫn khóa
        self.enforcer.override_until = saved.get("override_until")
        self.recorder = EventRecorder(self.store, self._ids, lambda: self.policy.policy_id, self.clock.trusted_now,
                                      self.collecting)
        server_host = self.api.host
        self.matcher = DomainMatcher(self.policy, {server_host}, games_exhausted=lambda: self.group_exhausted("games"),
                                     paused=self.is_paused, expired_limited=self.expired_limited)
        self.guard = ConnectionGuard(self._must_cut, lambda ips: self.platform.cut_connections(ips), mono,
                                     is_safe=lambda name: self.matcher.decide(name).source == "nt6")
        self.resolver = DnsResolver(self.matcher, [(h, 53) for h in cfg.upstream_dns], cfg.upstream_timeout,
                                    on_blocked=self.on_domain_blocked, on_allowed=self.recorder.domain_seen,
                                    filtering_enabled=self.filtering_on, on_answer=self.guard.remember)
        self.apps = AppController(lambda: AppRules(self.policy.body), self.recorder, self.on_app_blocked,
                                  self.group_exhausted, max_gap=APP_SCAN_MAX_GAP, enforcement_enabled=lambda: self.paired and not self.is_paused() and not self.expired_fail_open())
        self.status = Decision("unpaired" if not self.paired else "active")
        self.notifications: collections.deque = collections.deque(maxlen=50)
        self._notif_id = 0
        self._block_reasons: dict[str, str] = {}
        # tên miền → (lần chạm gần nhất, các lần đã báo gần đây) theo đồng hồ đơn điệu
        self._block_notified: dict[str, tuple[float, list[float]]] = {}
        self._processed_cmds: set[int] = set(self.store.get("processed_cmds", []))
        self._pending_acks: list[int] = []
        self._running_groups: set[str] = set()
        self._counting = True  # nhịp gần nhất có tính giờ không (con có đang thật sự dùng máy)
        self.tray = {"last_beat": None, "idle_sec": 0.0, "session_locked": False, "icon_visible": False,
                     "overlay_visible": False, "pid": None, "session_id": None}
        self._start_mono = mono()
        self._front: tuple[bool, int | None] | None = None  # (có người đăng nhập, mã phiên) ở nhịp trước
        self._front_since = self._start_mono
        self._last_tray_launch = 0.0
        self._tray_missing_reported = False
        self._last_disconnect = 0.0
        self._locked_since: float | None = None
        self._report_soon = False  # vừa làm lệnh của bố mẹ hoặc vừa đổi trạng thái: báo ngay, không đợi nhịp heartbeat 60 giây
        self._last_persist = mono()
        self.self_stop = False
        self._stop = threading.Event()
        self._wake = threading.Event()  # lệnh khẩn đánh thức nhịp chính ngay, không chờ hết 1 giây
        self.dns_proxy: DnsProxy | None = None
        self.blockpage: BlockPageServer | None = None
        self.tls_notice: TlsNoticeServer | None = None
        self.local_api: LocalApiServer | None = None
        self.http_proxy = None
        self.dns_error: str | None = None
        self.dns_port_active: int | None = None

    # ================= trạng thái ghép đôi / chính sách =================
    @property
    def paired(self) -> bool:
        return self.api.paired and self.store.get("policy_pubkey") is not None

    def _ids(self) -> tuple[str | None, int | None]:
        return self.store.get("device_id"), self.store.get("child_id")

    def _load_cached_policy(self) -> Policy:
        env = self.store.get("policy_envelope")
        pub = self.store.get("policy_pubkey")
        child = self.store.get("child_id")
        if env and pub and child is not None:
            try:
                return Policy(verify_envelope(env, pub, child, 0))
            except PolicyRejected as exc:
                self.add_incident({"type": "policy_rejected", "reason": "cache_" + exc.reason})
                return fallback_paired_policy()  # không để máy "thoát" kiểm soát bằng cách sửa tệp cache
        return default_unpaired_policy()

    def pair(self, code: str, device_name: str = "Máy tính của con") -> dict:
        """P1: ghép đôi bằng mã 8 ký tự phụ huynh tạo trên dashboard."""
        res = self.api.enroll(code.strip().upper(), self.platform.fingerprint(), device_name, VERSION)
        self.store.set("device_id", res["device_id"])
        self.store.set("child_id", res["child_id"])
        self.store.set("policy_pubkey", res["policy_public_key"])
        self.store.set("uninstall_verifier", res["uninstall_verifier"])
        self.store.set("last_sync_ts", res["server_time"])
        self.clock.on_server_time(res["server_time"])
        with self._lock:
            self.timekeeper.start_over(self.mono())  # giờ dùng máy chỉ tính từ lúc ghép đôi
        self.apply_envelope(res["policy"])
        self.status = Decision("active")
        self.sync.kick()
        self.ws.poke()
        self.notify("info", "Đã ghép đôi", "Máy tính của em đã được kết nối với bố mẹ qua OGK.")
        return res

    def apply_envelope(self, env: dict) -> bool:
        """Kiểm chữ ký + phiên bản rồi áp dụng (F4.3). Sai → giữ chính sách cũ, ghi sự cố."""
        try:
            body = verify_envelope(env, self.store.get("policy_pubkey"), self.store.get("child_id"),
                                   self.policy.version)
        except PolicyRejected as exc:
            log.warning("Từ chối chính sách: %s", exc.reason)
            self.add_incident({"type": "policy_rejected", "reason": exc.reason,
                               "version": int(env.get("body", {}).get("version", -1)) if isinstance(env, dict) else -1})
            return False
        with self._lock:
            changed = int(body["version"]) != self.policy.version
            quota_before = self.policy.quota_minutes(self.local_now())
            self.policy = Policy(body)
            if self.policy.quota_minutes(self.local_now()) != quota_before:
                # Bố mẹ vừa đặt lại hạn mức của hôm nay: tính đúng theo số mới. Cộng dồn giờ cho thêm trước đó thì đặt
                # 75 phút mà máy lại cho 105 phút (24/12/2026)
                self.timekeeper.clear_bonus()
            self.store.set("policy_envelope", env)
            self.matcher.update_policy(self.policy)
            self.resolver.cache.clear()
        if changed:
            log.info("Áp dụng chính sách phiên bản %s", body["version"])
            self.notify("info", "Luật mới", f"{self.policy.rule_owner} vừa cập nhật luật dùng máy.")
            self.sync.kick()  # báo lại ngay cho server biết đã nhận phiên bản mới
            self.platform.flush_dns_cache()  # quên địa chỉ cũ để luật chặn có hiệu lực ngay
            self.guard.kick()  # ngắt luôn trang đang mở nếu trang đó vừa bị chặn
        return True

    def fetch_policy(self) -> None:
        try:
            self.apply_envelope(self.api.get_policy())
        except (ApiError, OfflineError) as exc:
            log.info("Chưa tải được chính sách: %s", exc)

    # ================= các callback đồng bộ =================
    def heartbeat_payload(self) -> dict:
        with self._lock:
            acks, self._pending_acks = self._pending_acks, []
            incidents = self.store.get("pending_incidents", [])
            self.store.set("pending_incidents", [])
        self._sent_incidents = incidents
        quota_min = self.policy.quota_minutes(self.local_now())
        return {"policy_version": self.policy.version, "state": self.status.state,
                "used_today_sec": int(self.timekeeper.used_sec),
                "remaining_sec": int(self.timekeeper.remaining_sec(quota_min)),
                "day": self.timekeeper.day, "agent_version": VERSION,
                "acked_commands": acks, "incidents": incidents[:50]}

    def on_heartbeat(self, res: dict, rtt: float) -> None:
        self.clock.on_server_time(float(res.get("server_time", self.wall())), rtt)
        self.store.set("last_sync_ts", self.clock.trusted_now())
        self._expired_reported = False
        # Server quyết định chu kỳ heartbeat (mặc định 60 s); chặn trong khoảng 10–300 s để an toàn.
        self.sync.interval = float(max(10, min(300, int(res.get("heartbeat_seconds", 60)))))
        acks = [c["id"] for c in res.get("commands", []) if self.handle_command(c)]
        if acks:
            try:
                self.api.ack_commands(acks)
            except (ApiError, OfflineError):
                with self._lock:
                    self._pending_acks.extend(acks)
        if int(res.get("policy_version", 0)) > self.policy.version:
            self.fetch_policy()
        self._retry_pending_requests()

    def on_sync_error(self, kind: str, message: str) -> None:
        # Heartbeat thất bại: trả lại sự cố chưa gửi được vào hàng đợi
        sent = getattr(self, "_sent_incidents", [])
        if sent:
            with self._lock:
                self.store.set("pending_incidents", sent + self.store.get("pending_incidents", []))
            self._sent_incidents = []
        if kind == "pin_mismatch":
            self.notify("warning", "Không kết nối được máy chủ",
                        "Chứng chỉ máy chủ không đúng. OGK từ chối kết nối để bảo vệ em.")

    def on_revoked(self, detail: str = "") -> None:
        """F5.4: server khẳng định thiết bị đã bị gỡ/thu hồi → quay về trạng thái "chưa ghép đôi".

        Vì sao không thử lại mãi: refresh token đã bị server vô hiệu, thử lại không bao giờ thành công, còn máy
        thì kẹt ở trạng thái "đã ghép đôi" mà không đồng bộ được. Bố mẹ gỡ thiết bị nghĩa là thôi quản lý máy này,
        nên OGK ngừng áp luật, bỏ khóa, xóa token + khóa công khai + hàng đợi sự kiện chưa gửi (không còn nơi nhận —
        tối thiểu hóa dữ liệu), rồi Tray hiện lại cửa sổ nhập mã để ghép đôi lại nếu cần.
        Chỉ gọi khi có phản hồi 401 thật từ server đã kiểm pin, nên máy chủ giả không thể gây ra.
        """
        with self._lock:
            if not self.api.paired:
                return  # luồng heartbeat và WebSocket có thể cùng phát hiện — chỉ xử lý một lần
            log.warning("Thiết bị đã bị gỡ khỏi OGK (%s) — quay về trạng thái chưa ghép đôi. "
                        "Muốn ghép lại: tạo mã mới trên dashboard rồi nhập ở cửa sổ OGK của Tray.", detail)
            self.api.forget_tokens()
            for key in ("device_id", "child_id", "policy_pubkey", "policy_envelope", "uninstall_verifier",
                        "processed_cmds", "enforcer", "pending_incidents", "last_sync_ts"):
                self.store.delete(key)
            self.store.forget_pairing_data()
            self.timekeeper.start_over(self.mono())
            self._processed_cmds = set()
            self._pending_acks = []
            self._sent_incidents = []
            self.policy = default_unpaired_policy()
            self.matcher.update_policy(self.policy)
            self.resolver.cache.clear()
            self.guard.forget()
            self.enforcer = Enforcer()
            self.status = Decision("unpaired")
        self.notify("info", "Đã ngắt kết nối với bố mẹ",
                    "Bố mẹ đã gỡ máy này khỏi OGK. OGK không áp luật nữa cho đến khi được ghép đôi lại.")
        self._wake.set()

    def on_policy_update(self, version: int) -> None:
        if version > self.policy.version:
            self.fetch_policy()

    def on_server_hello(self, server_ts: float) -> None:
        if server_ts:
            self.clock.on_server_time(server_ts)

    def handle_command(self, cmd: dict) -> bool:
        """Thực hiện lệnh từ phụ huynh (P3). Lệnh trùng id (đến qua cả WS và heartbeat) chỉ chạy 1 lần."""
        cid = int(cmd["id"])
        with self._lock:
            if cid in self._processed_cmds:
                return True
            self._processed_cmds.add(cid)
            self.store.set("processed_cmds", sorted(self._processed_cmds)[-300:])
        ctype, payload = cmd.get("type"), cmd.get("payload", {}) or {}
        who = payload.get("by") or self.policy.rule_owner
        now = self.clock.trusted_now()
        if ctype == "lock" and payload.get("delay_sec"):
            self.enforcer.lock_soon(now)
        elif ctype == "lock":
            self.enforcer.lock_now()
            self.notify("lock", "Máy tạm khóa", f"{who} vừa tạm khóa máy.")
        elif ctype == "unlock" and payload.get("scope") == "keep":
            out = self.timekeeper.remaining_sec(self.policy.quota_minutes(self.local_now())) <= 0
            self.enforcer.unlock_keep_limits(now, out)
            self.recorder.record("override_granted", "unlock")
            self.notify("info", "Đã mở khóa", f"{who} đã mở khóa, nhưng hôm nay em đã dùng hết giờ rồi." if out
                        else f"{who} đã mở khóa. Giới hạn thời gian vẫn như thường.")
        elif ctype == "unlock":
            self.enforcer.unlock_until(self._end_of_day_ts(now))
            self.recorder.record("override_granted", "unlock")
            self.notify("info", "Đã mở khóa", f"{who} đã mở khóa máy đến hết hôm nay.")
        elif ctype == "add_time":
            minutes = int(payload.get("minutes", 15))
            # Đã dùng quá hạn mức (phút ân hạn, hoặc bố mẹ vừa hạ hạn mức) thì bù phần thiếu, để con có đủ số phút
            # được cho; không bù thì máy báo "đã cộng 15 phút" mà vẫn khóa.
            over = max(0.0, -self.timekeeper.remaining_sec(self.policy.quota_minutes(self.local_now())))
            self.timekeeper.add_bonus(minutes * 60 + over)
            self.enforcer.on_bonus(now, minutes)
            self.recorder.record("override_granted", f"+{minutes}")
            self.notify("info", "Thêm giờ", f"{who} đã cộng thêm {minutes} phút cho em.")
        elif ctype == "wipe":
            self.store.wipe_child_data()
            with self._lock:
                self.notifications.clear()  # thông báo cũ chỉ nằm trong bộ nhớ
            self.notify("info", "Đã xóa dữ liệu", "Bố mẹ đã xóa toàn bộ dữ liệu sử dụng của em.")
        elif ctype == "request_update":
            self._update_request_cache(payload)
            status = "đồng ý" if payload.get("status") == "approved" else "chưa đồng ý"
            msg = payload.get("response_message", "")
            self.notify("response", f"Bố mẹ đã trả lời: {status}", msg, request=payload)
        elif ctype == "policy_update":
            self.fetch_policy()
        self._save_enforcer()
        self._report_soon = ctype in ("lock", "unlock", "add_time")
        self._wake.set()
        return True

    def _save_enforcer(self) -> None:
        self.store.set("enforcer", {"manual_lock": self.enforcer.manual_lock, "lock_at": self.enforcer.lock_at,
                                    "override_until": self.enforcer.override_until})

    def _end_of_day_ts(self, trusted: float) -> float:
        local = self.policy.local_time(trusted)
        midnight = dt.datetime.combine(local.date() + dt.timedelta(days=1), dt.time())
        return trusted + (midnight - local).total_seconds()

    # ================= yêu cầu của trẻ (NT3) =================
    def request_more_time(self, minutes: int, reason: str) -> dict:
        self.recorder.record("unlock_request", "more_time")
        return self._send_request({"kind": "more_time", "minutes": int(minutes), "subject": "", "reason": reason[:200]})

    def report_wrong_block(self, domain: str, reason: str) -> dict:
        from .dns.categories import registrable_domain
        sld = registrable_domain(domain.strip().lower()) if domain else ""
        self.recorder.record("unlock_request", sld or "wrong_block")
        return self._send_request({"kind": "wrong_block", "minutes": 0, "subject": sld, "reason": reason[:200]})

    def _send_request(self, req: dict) -> dict:
        """Gửi yêu cầu của trẻ. Mất mạng/server lỗi → xếp hàng gửi sau. Server từ chối nội dung (4xx) → báo lại
        cho trẻ ngay, không xếp hàng (gửi lại mãi cũng bị từ chối, trẻ lại tưởng đã gửi được)."""
        if not self.paired:
            return {"ok": False, "detail": "Máy chưa ghép đôi với bố mẹ nên chưa gửi được."}
        try:
            res = self.api.create_request(**req)
            self._update_request_cache(res)
            return {"ok": True, "queued": False, "request": res}
        except ApiError as exc:
            if 400 <= exc.status < 500 and exc.status != 401:
                return {"ok": False, "detail": exc.detail}
            return self._queue_request(req)
        except OfflineError:
            return self._queue_request(req)

    def _queue_request(self, req: dict) -> dict:
        pending = self.store.get("pending_requests", [])
        pending.append(req)
        self.store.set("pending_requests", pending[-20:])
        return {"ok": True, "queued": True}

    def _retry_pending_requests(self) -> None:
        pending = self.store.get("pending_requests", [])
        if not pending:
            return
        left = []
        for req in pending:
            try:
                self._update_request_cache(self.api.create_request(**req))
            except ApiError as exc:
                if not (400 <= exc.status < 500 and exc.status != 401):
                    left.append(req)  # 4xx: server từ chối nội dung → bỏ, không thử lại mãi
            except OfflineError:
                left.append(req)
        self.store.set("pending_requests", left)

    def _update_request_cache(self, req: dict) -> None:
        cache = [r for r in self.store.get("requests_cache", []) if r.get("id") != req.get("id")]
        cache.insert(0, req)
        self.store.set("requests_cache", cache[:20])

    def list_requests(self) -> list[dict]:
        try:
            items = self.api.list_requests().get("items", [])
            self.store.set("requests_cache", items[:20])
            return items
        except (OfflineError, ApiError):
            return self.store.get("requests_cache", [])

    def child_web_url(self) -> str | None:
        """URL mở trang web của trẻ; mã đặt sau dấu # để không đi vào log của máy chủ."""
        try:
            code = self.api.child_login_code()["code"]
        except (OfflineError, ApiError):
            return None
        return f"{self.cfg.server_url}/#/child/login?code={code}"

    # ================= chặn web / ứng dụng (NT4) =================
    def filtering_on(self) -> bool:
        return self.paired and not self.expired_fail_open()

    def _must_cut(self, name: str) -> bool:
        return self.filtering_on() and self.matcher.decide(name).action == "block"

    def on_domain_blocked(self, sld: str, decision: DnsDecision) -> None:
        self._block_reasons[sld] = decision.reason
        site = decision.site or sld  # YouTube gọi thêm ytimg.com, googlevideo.com: em chỉ thấy một cửa sổ "youtube.com"
        if self.recorder.blocked_domain(site):
            self._notify_blocked_domain(site, decision.reason, decision.source == "parent_block")

    def on_block_page_visit(self, host: str) -> None:
        """Em mở lại trang bị chặn (http hoặc https): báo lại dù trình duyệt không hỏi DNS nữa (NT4)."""
        decision = self.matcher.decide(host)
        if decision.action != "block":
            return
        from .dns.categories import registrable_domain
        sld = registrable_domain(host)
        self._block_reasons[sld] = decision.reason
        site = decision.site or sld
        self.recorder.blocked_domain(site)  # vẫn ghi tối đa 1 lần/phút/miền như khi hỏi DNS
        self._notify_blocked_domain(site, decision.reason, decision.source == "parent_block")

    def _notify_blocked_domain(self, sld: str, reason: str, chosen: bool = False) -> None:
        # Đo từ lần CHẠM gần nhất, không phải lần báo gần nhất: tab YouTube vừa bị ngắt tự thử lại vài giây một lần,
        # em không làm gì mà cửa sổ cứ hiện lại thì rất phiền. Em tự mở lại trang thì luôn có một khoảng nghỉ trước đó.
        now = self.mono()
        with self._lock:
            last, shown = self._block_notified.get(sld, (None, []))
            shown = [t for t in shown if now - t < BLOCK_NOTIFY_WINDOW_SEC]
            quiet = last is None or now - last >= BLOCK_NOTIFY_GAP_SEC
            show = quiet and len(shown) < BLOCK_NOTIFY_MAX
            self._block_notified[sld] = (now, [*shown, now] if show else shown)
        if not show:
            return
        self.notify("blocked_domain", f"Trang {sld} đang tạm nghỉ", reason, domain=sld, chosen=chosen)

    def block_reason(self, host: str) -> str:
        from .dns.categories import registrable_domain
        sld = registrable_domain(host) if host else ""
        return self._block_reasons.get(sld) or f"Luật do {self.policy.rule_owner} đặt."

    def on_app_blocked(self, app: str, reason: str) -> None:
        self.notify("blocked_app", "Ứng dụng này đang tạm nghỉ", reason, app=app)

    def group_exhausted(self, group: str) -> bool:
        budget = self.policy.group_budget_sec(group)
        rem = self.timekeeper.group_remaining_sec(group, budget)
        return rem is not None and rem <= 0

    # ================= tạm nghỉ, hết hạn (F4.6, P5) =================
    def is_paused(self) -> bool:
        until = self.policy.pause_until_ts()
        return bool(until and until > self.clock.trusted_now())

    def offline_days(self) -> float:
        last = self.store.get("last_sync_ts")
        if last is None:
            return 0.0
        return max(0.0, (self.clock.trusted_now() - float(last)) / 86400)

    def expired(self) -> bool:
        return self.paired and self.offline_days() > self.policy.offline_expiry_days()

    def expired_limited(self) -> bool:
        return self.expired() and self.policy.offline_mode() == "fail_closed_limited"

    def expired_fail_open(self) -> bool:
        """P5, phương án fail-open: hết hạn thì tắt mọi cưỡng chế (thời gian, lọc web, chặn ứng dụng)."""
        return self.expired() and self.policy.offline_mode() == "fail_open"

    def _check_expiry(self) -> None:
        """Báo một lần khi chính sách hết hạn: sự cố cho phụ huynh (gửi khi có mạng) + thông báo cho trẻ."""
        if not self.expired() or getattr(self, "_expired_reported", False):
            return
        self._expired_reported = True
        mode = self.policy.offline_mode()
        self.add_incident({"type": "policy_expired", "offline_days": round(self.offline_days(), 1), "mode": mode})
        if mode == "fail_open":
            self.notify("info", "Luật đã hết hạn", "Máy không kết nối được với bố mẹ đã lâu nên OGK tạm ngừng kiểm soát. "
                        "Em nhắc bố mẹ kiểm tra mạng nhé.")
        else:
            self.notify("info", "Luật đã hết hạn", "Máy không kết nối được với bố mẹ đã lâu. OGK vẫn giữ luật cũ; "
                        "trang học tập và trang an toàn luôn mở. Em nhắc bố mẹ kiểm tra mạng nhé.")

    # ================= Tray (F5.9, NT1) =================
    def tray_beat(self, data: dict) -> None:
        session, active = data.get("session_id"), self.platform.active_session_id()
        if session is not None and active is not None and session != active:
            return  # Tray của tài khoản đang ở nền: người ngồi trước máy không thấy biểu tượng đó
        with self._lock:
            self.tray.update({"last_beat": self.mono(), "idle_sec": float(data.get("idle_sec", 0)),
                              "session_locked": bool(data.get("session_locked", False)),
                              "icon_visible": bool(data.get("icon_visible", False)),
                              "overlay_visible": bool(data.get("overlay_visible", False)),
                              "pid": data.get("pid"), "session_id": session})

    def tray_alive(self) -> bool:
        last = self.tray["last_beat"]
        if last is None or self.mono() - last > self.cfg.tray_beat_timeout or not self.tray["icon_visible"]:
            return False
        session, active = self.tray["session_id"], self.platform.active_session_id()
        return session is None or active is None or session == active

    def collecting(self) -> bool:
        """F5.9: KHÔNG có đường chạy nào thu dữ liệu khi không có biểu tượng khay."""
        return (not self.tray_required) or self.tray_alive()

    def _note_session(self, now_mono: float) -> None:
        """Vừa đăng nhập hoặc chuyển người dùng → mở Tray ngay cho phiên mới, không đợi 15 giây (NT1)."""
        signed_in = self.platform.user_signed_in()
        front = (signed_in, self.platform.active_session_id())
        if front == self._front:
            return
        first, self._front, self._front_since = self._front is None, front, now_mono
        if first:
            return  # agent vừa chạy: nơi khởi động agent đã mở Tray
        self.tray["session_locked"] = False  # cờ khóa thuộc phiên cũ
        if self.tray_required and signed_in and not self.tray_alive():
            self._last_tray_launch = now_mono
            self.platform.launch_tray()

    def _watch_tray(self, now_mono: float, may_stop: bool = True) -> None:
        """may_stop=False khi chưa ghép đôi: vẫn mở lại biểu tượng, nhưng không tự dừng vì chưa thu gì cả."""
        if not self.tray_required:
            return
        if not self.platform.user_signed_in():
            self._front_since = now_mono  # màn hình đăng nhập: chưa có ai để hiện biểu tượng, cũng không thu gì
            return
        last = self.tray["last_beat"]
        age = now_mono - max(last if last is not None else self._start_mono, self._front_since)
        if self.tray_alive():
            self._tray_missing_reported = False
            return
        if age > self.cfg.tray_beat_timeout and now_mono - self._last_tray_launch > self.cfg.tray_beat_timeout:
            self._last_tray_launch = now_mono
            if may_stop and not self._tray_missing_reported:
                self.add_incident({"type": "tray_missing", "age_sec": int(age)})
                self._tray_missing_reported = True
            self.platform.launch_tray()
        if may_stop and age > self.cfg.tray_stop_timeout:
            log.error("Không hiển thị được biểu tượng khay sau %d giây — ngừng thu thập và tự dừng (F5.9)", int(age))
            self.add_incident({"type": "agent_self_stop", "reason": "no_tray_icon", "age_sec": int(age)})
            try:
                self.api.report_incidents(self.store.get("pending_incidents", []))
                self.store.set("pending_incidents", [])
            except Exception:
                pass
            self.self_stop = True
            self._stop.set()
            self._wake.set()

    # ================= thông báo cho Tray =================
    def notify(self, kind: str, title: str, message: str, **extra) -> None:
        with self._lock:
            self._notif_id += 1
            self.notifications.append({"id": self._notif_id, "kind": kind, "title": title, "message": message,
                                       "ts": time.time(), **extra})

    def add_incident(self, inc: dict) -> None:
        with self._lock:
            pending = self.store.get("pending_incidents", [])
            pending.append(dict(inc, at=round(self.wall())))
            self.store.set("pending_incidents", pending[-50:])

    # ================= nhịp chính =================
    def local_now(self) -> dt.datetime:
        return self.policy.local_time(self.clock.trusted_now())

    def tick(self) -> Decision:
        now_mono = self.mono()
        self.clock.check()
        trusted = self.clock.trusted_now()
        local = self.policy.local_time(trusted)
        day = local.date().isoformat()
        self.timekeeper.roll_day(day)
        self._note_session(now_mono)
        if not self.paired:
            self.status = Decision("unpaired")
            self._watch_tray(now_mono, may_stop=False)
            return self.status
        paused = self.is_paused()
        self._check_expiry()
        fail_open = self.expired_fail_open()
        idle = self.tray["idle_sec"] + (now_mono - self.tray["last_beat"] if self.tray["last_beat"] else 0)
        # Chế độ dev: Tray chạy cùng phiên người dùng và tự báo phiên có khóa không → tin Tray khi Tray còn sống.
        # Chế độ service: kết hợp báo cáo của Tray, thông báo WTS (SvcOtherEx) và truy vấn trực tiếp.
        if self.platform.name == "dev" and self.tray_alive():
            session_locked = self.tray["session_locked"]
        else:
            session_locked = self.tray["session_locked"] or self._platform_session_locked()
        active = Timekeeper.is_active(session_locked, idle, self.cfg.idle_limit_seconds,
                                      self.status.state == "locked", paused)
        # Máy vừa bật, còn ở màn hình đăng nhập: chưa ai dùng máy nên không tính giờ (F1.3)
        active = active and self.platform.user_signed_in()
        # 60 giây lưu bài (F1.4) là phần OGK cho thêm, không trừ vào giờ của em. Nếu trừ thì lúc bố mẹ cho 15 phút, máy
        # phải bù phút đó và hai bên lại thấy "đã cho thêm 16 phút".
        active = active and self.status.state != "grace"
        self._counting = active
        self.timekeeper.tick(now_mono, active, self._running_groups)
        quota_min = self.policy.quota_minutes(local)
        remaining = self.timekeeper.remaining_sec(quota_min)
        decision = self.enforcer.step(now=trusted, day=self.timekeeper.day, remaining_quota=remaining,
                                      schedule_ok=self.policy.schedule_allowed(local),
                                      secs_to_schedule_block=self.policy.seconds_until_schedule_block(local),
                                      paused=paused, expired_fail_open=fail_open)
        for kind, subject in decision.signals:
            if kind == "quota_warning":
                self.recorder.record("quota_warning", subject)  # chủ đề = mốc 10/5/1
                # Lời nhắc dùng số phút THẬT còn lại (ví dụ quota chỉ còn 3 phút thì không nói "còn 5 phút")
                left = max(1, math.ceil(decision.remaining_sec / 60))
                self.notify("warning", f"Còn {left} phút", f"Còn {left} phút nữa thôi. Em lưu bài lại nhé!",
                            minutes=left)
            elif kind == "locked":
                self.recorder.record("locked", subject)
                self.notify("lock", "Máy tạm nghỉ", LOCK_REASON_TEXT.get(subject, ""), reason=subject)
            elif kind == "grace" and decision.reason == "parent":
                self.notify("grace", "Máy sắp khóa", f"{self.policy.rule_owner} sẽ khóa máy sau 60 giây. Em lưu bài lại nhé!")
            elif kind == "grace":
                self.notify("grace", "Hết giờ rồi", "Em lưu bài lại nhé! Máy sẽ tạm nghỉ sau 60 giây.")
        # Vừa hết giờ, vừa khóa hay vừa mở: bố mẹ phải thấy ngay, không để dashboard ghi "Đang dùng được" thêm một phút
        self._report_soon = self._report_soon or decision.state != self.status.state
        self.status = decision
        if self._report_soon:
            self._report_soon = False
            self.sync.kick()
        self._eye_break()
        self._lock_fallback(now_mono)
        self._watch_tray(now_mono)
        if now_mono - self._last_persist >= 10:
            self.clock.persist()
            self.timekeeper.persist()
            self._save_enforcer()
            self._last_persist = now_mono
        return decision

    def _platform_session_locked(self) -> bool:
        try:
            return self.platform.session_locked()
        except Exception:
            return False

    def _eye_break(self) -> None:
        enabled, interval = self.policy.eye_break()
        if enabled and self.status.state == "active" and self.timekeeper.continuous_active_sec >= interval * 60:
            self.timekeeper.continuous_active_sec = 0.0
            self.notify("eye_break", "Nghỉ mắt một chút nhé",
                        "Em đã dùng máy 20 phút. Hãy nhìn ra xa khoảng 6 mét trong 20 giây nhé!")

    def _lock_fallback(self, now_mono: float) -> None:
        """Chế độ service: đang khóa mà lớp phủ không hiển thị → ngắt phiên, lặp lại mỗi 5 giây.

        Vừa khóa thì phải chờ Tray mở lớp phủ và báo về. Bản cũ ngắt phiên ngay giây đầu: em bị đẩy ra màn hình đăng
        nhập, và lớp phủ đang vẽ dở bị thủng một lỗ (lỗi 24/12/2026).
        """
        if self.status.state != "locked" or self.platform.name != "service":
            self._locked_since = None
            return
        if self._locked_since is None:
            self._locked_since = now_mono
        if self.tray["overlay_visible"] and self.tray_alive():
            return
        if now_mono - self._locked_since < LOCK_OVERLAY_GRACE_SEC:
            return
        # Màn hình đăng nhập thì không có gì để khóa; vừa đăng nhập thì chờ Tray kịp mở lớp phủ
        if not self.platform.user_signed_in() or (
                self._front_since > self._start_mono and now_mono - self._front_since < self.cfg.tray_beat_timeout):
            return
        if now_mono - self._last_disconnect >= 5:
            self._last_disconnect = now_mono
            self.platform.disconnect_session()

    def unlock_text(self, reason: str) -> str:
        """Khi nào máy mở lại — hiện trên màn hình khóa (F1.4: trẻ biết khi nào dùng lại được, không đoán)."""
        now = self.local_now()
        if reason == "parent":
            return "Em dùng lại được khi bố mẹ mở khóa."
        if reason == "schedule":
            at = self.policy.next_schedule_open(now)
            return f"Máy mở lại lúc {when_text(at, now)}." if at else "Em dùng lại được khi tới giờ bố mẹ cho phép."
        if reason == "quota":
            midnight = (now + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            at = self.policy.next_schedule_open(midnight)
            # Lịch cho dùng ngay từ 0:00 thì câu "Hẹn gặp lại ngày mai!" đã đủ, không thêm dòng thừa
            return f"Máy mở lại lúc {when_text(at, now)}." if at and at > midnight else ""
        return ""

    def status_dict(self, after: int = 0) -> dict:
        d = self.status
        quota_min = self.policy.quota_minutes(self.local_now())
        games_budget = self.policy.group_budget_sec("games")
        with self._lock:
            notes = [n for n in self.notifications if n["id"] > after]
        pause_ts = self.policy.pause_until_ts()
        return {
            "paired": self.paired, "state": d.state,
            "state_text": "Luật đã hết hạn — OGK tạm ngừng kiểm soát" if d.reason == "expired_open"
            else "Bố mẹ sắp khóa máy — em lưu bài nhé" if (d.state, d.reason) == ("grace", "parent")
            else STATE_TEXT.get(d.state, d.state),
            "reason": d.reason, "reason_text": LOCK_REASON_TEXT.get(d.reason, ""),
            "unlock_text": self.unlock_text(d.reason) if d.state == "locked" else "",
            "remaining_sec": int(max(0, self.timekeeper.remaining_sec(quota_min))) if self.paired else None,
            "grace_left": int(d.grace_left), "quota_min": quota_min, "used_sec": int(self.timekeeper.used_sec),
            "warn_left_sec": int(d.remaining_sec) if d.state == "active" and not d.reason else None,
            "bonus_sec": int(self.timekeeper.bonus_sec),  # giờ cho thêm của riêng hôm nay
            "games_remaining_sec": int(max(0, self.timekeeper.group_remaining_sec("games", games_budget)))
            if games_budget is not None else None,
            "rule_owner": self.policy.rule_owner, "policy_version": self.policy.version,
            "pause_until": pause_ts if pause_ts and pause_ts > self.clock.trusted_now() else None,
            "online": self.sync.online, "expired": self.expired(), "dns_error": self.dns_error,
            "dns_port": self.dns_port_active,
            "emergency_numbers": [list(x) for x in EMERGENCY_NUMBERS],
            "notifications": notes, "last_notification_id": self._notif_id,
            "requests": self.store.get("requests_cache", [])[:5],
            "server_url": self.cfg.server_url, "mode": self.platform.name,
        }

    # ================= vòng đời =================
    def start_services(self, network: bool = True) -> None:
        """Mở các luồng nền. network=False dùng trong test chỉ cần lõi."""
        if self.cfg.enable_dns:
            # Chế độ dev: cổng 5353 thường đã bị dịch vụ mDNS của Windows chiếm → thử cổng dự phòng 15353.
            ports = [self.cfg.dns_port] + ([15353] if self.platform.name == "dev" and self.cfg.dns_port != 15353 else [])
            for port in ports:
                try:
                    self.dns_proxy = DnsProxy(self.resolver, self.cfg.dns_listen, port)
                    self.dns_proxy.start()
                    self.dns_port_active = port
                    self.dns_error = None
                    if port != self.cfg.dns_port:
                        log.warning("Cổng DNS %s bận (thường do dịch vụ mDNS của Windows), dùng cổng dự phòng %s. "
                                    "Kiểm tra: .venv\\Scripts\\python tools\\dns_dev_check.py", self.cfg.dns_port, port)
                    break
                except (RuntimeError, OSError) as exc:
                    self.dns_proxy = None
                    self.dns_error = str(exc)
                    if port == ports[-1]:
                        log.error("%s", exc)  # mọi cổng đều bận mới là lỗi thật
            if self.cfg.enable_http_proxy:  # F2.8 — tùy chọn, mặc định tắt
                from .dns.http_proxy import HttpFilterProxy
                try:
                    self.http_proxy = HttpFilterProxy(self.matcher, lambda: self.policy.body.get("web", {}).get(
                        "path_block", []), self.cfg.http_proxy_port, on_blocked=self.on_domain_blocked)
                    self.http_proxy.start()
                except OSError as exc:
                    log.error("Không mở được proxy HTTP tùy chọn: %s", exc)
            try:
                self.blockpage = BlockPageServer(self.cfg.block_port, self.block_reason,
                                                 on_visit=self.on_block_page_visit)
                self.blockpage.start()
            except OSError as exc:
                log.error("Không mở được trang giải thích ở cổng %s: %s", self.cfg.block_port, exc)
            self.guard.start()
            threading.Thread(target=self.platform.block_quic, name="ogk-quic", daemon=True).start()
            if self.cfg.tls_notice_port:
                try:
                    self.tls_notice = TlsNoticeServer(self.cfg.tls_notice_port, self.on_block_page_visit)
                    self.tls_notice.start()
                except OSError as exc:  # máy đã có chương trình khác dùng cổng 443: vẫn chặn, chỉ ít thông báo hơn
                    self.tls_notice = None
                    log.warning("Không nghe được cổng %s: %s", self.cfg.tls_notice_port, exc)
        self.local_api = LocalApiServer(self, self.cfg.local_api_port, Path(self.cfg.data_dir))
        self.local_api.start()
        if self.cfg.enable_apps:
            threading.Thread(target=self._app_loop, name="ogk-apps", daemon=True).start()
        if network:
            self.sync.start()
            self.ws.start()
        admin = self.platform.current_user_is_admin()
        if admin:
            log.warning("CẢNH BÁO: tài khoản đang đăng nhập thuộc nhóm Administrators — trẻ có thể gỡ/tắt OGK. "
                        "Hãy tạo tài khoản chuẩn (Standard) cho trẻ (README mục 'Tài khoản cho trẻ').")
            self.add_incident({"type": "admin_user_warning"})

    def _app_loop(self) -> None:
        while not self._stop.is_set():
            try:
                if self.paired:  # việc chặn/ghi thật do enforcement_enabled và collecting() quyết định
                    self._running_groups = self.apps.scan_once(self.clock.trusted_now(), active=self._counting)
            except Exception:
                log.exception("Lỗi khi quét ứng dụng")
            self._stop.wait(self.cfg.app_scan_seconds)

    def run(self, network: bool = True) -> int:
        """Chạy đến khi stop() hoặc tự dừng (F5.9). Trả về mã thoát (3 = tự dừng vì không có biểu tượng)."""
        self.start_services(network)
        log.info("OGK-Agent %s đang chạy (chế độ %s)", VERSION, self.platform.name)
        self.notify("info", "OGK đang chạy", "OGK đang chạy để giúp em dùng máy tính hợp lý.")
        try:
            while not self._stop.is_set():
                try:
                    self.tick()
                except Exception:
                    log.exception("Lỗi trong nhịp chính")
                self._wake.wait(self.cfg.tick_seconds)
                self._wake.clear()
        finally:
            self.shutdown()
        return 3 if self.self_stop else 0

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()

    def shutdown(self) -> None:
        try:
            self.apps.flush_all(self.clock.trusted_now(), active=self._counting)
        except Exception:
            pass
        self.timekeeper.persist()
        self.clock.persist()
        self._save_enforcer()
        self.sync.stop()
        self.ws.stop()
        for comp in (self.guard, self.dns_proxy, self.blockpage, self.tls_notice, self.local_api, self.http_proxy):
            if comp is not None:
                try:
                    comp.stop()
                except Exception:
                    pass
