"""Client HTTPS của agent gọi OGK-Server (P1–P5), luôn qua kết nối đã ghim chứng chỉ (F5.3).

- Dùng http.client của thư viện chuẩn (đủ đơn giản để giải thích từng dòng) + PinnedHTTPSConnection.
- Access token hết hạn (401) → tự gọi refresh một lần rồi thử lại.
- Token lưu bằng DPAPI qua SecretStore (F5.5).
"""
from __future__ import annotations

import json
import threading
import time
from urllib.parse import urlparse

from .pinning import PinMismatch, PinnedHTTPSConnection, make_ssl_context


class ApiError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(f"{status}: {detail}")
        self.status = status
        self.detail = detail


class OfflineError(Exception):
    """Không kết nối được server (mất mạng, server tắt, pin sai…)."""


class ApiClient:
    def __init__(self, server_url: str, pin: str, ca_file: str | None = None, secrets=None, timeout: float = 10):
        u = urlparse(server_url)
        self.host = u.hostname or "localhost"
        self.port = u.port or 443
        self.pin = pin
        self.ctx = make_ssl_context(ca_file or None)
        self.timeout = timeout
        self.secrets = secrets  # SecretStore hoặc None (test)
        self._tokens: dict = secrets.load() if secrets else {}
        self._lock = threading.Lock()

    # ---------- token ----------
    @property
    def device_id(self) -> str | None:
        return self._tokens.get("device_id")

    @property
    def paired(self) -> bool:
        return bool(self._tokens.get("refresh_token"))

    def _store_tokens(self, **kw) -> None:
        self._tokens.update(kw)
        if self.secrets:
            self.secrets.save(self._tokens)

    def forget_tokens(self) -> None:
        self._tokens = {}
        if self.secrets:
            self.secrets.clear()

    # ---------- HTTP ----------
    def _raw(self, method: str, path: str, body=None, auth: bool = True) -> dict:
        headers = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "OGK-Agent"}
        if auth and self._tokens.get("access_token"):
            headers["Authorization"] = f"Bearer {self._tokens['access_token']}"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        conn = PinnedHTTPSConnection(self.host, self.port, self.pin, self.ctx, timeout=self.timeout)
        try:
            conn.request(method, "/api/v1" + path, body=data, headers=headers)
            resp = conn.getresponse()
            raw = resp.read()
        except PinMismatch:
            raise
        except OSError as exc:
            raise OfflineError(str(exc)) from exc
        finally:
            conn.close()
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except ValueError:
            payload = {"detail": raw[:200].decode("utf-8", "replace")}
        if resp.status >= 400:
            detail = payload.get("detail") if isinstance(payload, dict) else str(payload)
            if isinstance(detail, dict):
                detail = detail.get("message", str(detail))
            raise ApiError(resp.status, str(detail))
        return payload

    def call(self, method: str, path: str, body=None) -> dict:
        """Gọi API có xác thực; tự làm mới token khi gặp 401."""
        with self._lock:
            try:
                return self._raw(method, path, body)
            except ApiError as e:
                if e.status != 401 or not self._tokens.get("refresh_token"):
                    raise
            self.refresh()
            return self._raw(method, path, body)

    # ---------- API cụ thể ----------
    def enroll(self, code: str, fingerprint: str, device_name: str, agent_version: str) -> dict:
        res = self._raw("POST", "/enroll", {"code": code, "fingerprint": fingerprint,
                                            "device_name": device_name, "agent_version": agent_version}, auth=False)
        self._store_tokens(device_id=res["device_id"], child_id=res["child_id"], access_token=res["access_token"],
                           refresh_token=res["refresh_token"], access_expires=time.time() + res["expires_in"])
        return res

    def refresh(self) -> None:
        res = self._raw("POST", "/device/token/refresh",
                        {"device_id": self._tokens["device_id"], "refresh_token": self._tokens["refresh_token"]},
                        auth=False)
        self._store_tokens(access_token=res["access_token"], refresh_token=res["refresh_token"],
                           access_expires=time.time() + res["expires_in"])

    def access_token(self) -> str | None:
        return self._tokens.get("access_token")

    def heartbeat(self, payload: dict) -> dict:
        return self.call("POST", "/device/heartbeat", payload)

    def get_policy(self) -> dict:
        return self.call("GET", "/device/policy")

    def post_events(self, events: list[dict]) -> dict:
        return self.call("POST", "/device/events", {"events": events})

    def ack_commands(self, ids: list[int]) -> dict:
        return self.call("POST", "/device/commands/ack", {"ids": ids})

    def create_request(self, kind: str, minutes: int = 0, subject: str = "", reason: str = "") -> dict:
        return self.call("POST", "/device/requests", {"kind": kind, "minutes": minutes, "subject": subject,
                                                      "reason": reason})

    def list_requests(self) -> dict:
        return self.call("GET", "/device/requests")

    def child_login_code(self) -> dict:
        return self.call("POST", "/device/child-login-code", {})

    def report_incidents(self, incidents: list[dict]) -> dict:
        return self.call("POST", "/device/incidents", {"incidents": incidents})

    def uninstall(self, password: str) -> dict:
        return self.call("POST", "/device/uninstall", {"password": password})
