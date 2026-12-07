"""TLS 1.2+ SPKI Certificate-Pinned REST & WebSocket uplink with lock-synchronized token refresh (F5.3, M1, M4)."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import socket
import ssl
import threading
import time
from collections.abc import Callable
from urllib.parse import urlparse

import httpx
from cryptography import x509
from cryptography.hazmat.primitives import serialization

log = logging.getLogger("guardagent.uplink")


class PinMismatchError(Exception):
    pass


class DeviceRevokedError(Exception):
    pass


class UplinkOfflineError(Exception):
    pass


def compute_spki_pin(der_cert: bytes) -> str:
    cert = x509.load_der_x509_certificate(der_cert)
    spki = cert.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return "sha256/" + base64.b64encode(hashlib.sha256(spki).digest()).decode("ascii")


def verify_server_spki_pin(url: str, expected_pin: str, ca_bundle: str = "", timeout: float = 4.0) -> None:
    if not expected_pin:
        return
    parsed = urlparse(url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 443
    ctx = ssl.create_default_context(cafile=ca_bundle) if ca_bundle else ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    with socket.create_connection((host, port), timeout=timeout) as raw:
        with ctx.wrap_socket(raw, server_hostname=host) as tls:
            der = tls.getpeercert(binary_form=True)
            if not der:
                raise PinMismatchError("Không đọc được chứng chỉ TLS từ máy chủ.")
            got = compute_spki_pin(der)
            if got != expected_pin.strip():
                raise PinMismatchError(f"SPKI pin mismatch: got {got}, expected {expected_pin}")


class ServerUplink:
    def __init__(self, server_url: str, *, spki_pin: str = "", ca_bundle: str = "", secret_vault=None):
        self.base = server_url.rstrip("/") + "/api/v2/agent"
        self.server_url = server_url.rstrip("/")
        self.spki_pin = spki_pin.strip()
        self.ca_bundle = ca_bundle.strip()
        self.secrets = secret_vault
        self._refresh_lock = threading.Lock()
        creds = self.secrets.read("creds") if self.secrets else None
        self.device_id: str = (creds or {}).get("device_id", "")
        self.kid_id: int = int((creds or {}).get("kid_id", 0))
        self.access_token: str = (creds or {}).get("access_token", "")
        self.refresh_token: str = (creds or {}).get("refresh_token", "")
        self.policy_pubkey: str = (creds or {}).get("policy_public_key", "")
        self.uninstall_verifier: str = (creds or {}).get("uninstall_verifier", "")
        self._client = httpx.Client(verify=self.ca_bundle or True, timeout=10.0)

    def is_paired(self) -> bool:
        return bool(self.device_id and self.refresh_token)

    def _save_creds(self) -> None:
        if self.secrets:
            self.secrets.write(
                "creds",
                {
                    "device_id": self.device_id,
                    "kid_id": self.kid_id,
                    "access_token": self.access_token,
                    "refresh_token": self.refresh_token,
                    "policy_public_key": self.policy_pubkey,
                    "uninstall_verifier": self.uninstall_verifier,
                },
            )

    def clear_pairing(self) -> None:
        self.device_id = ""
        self.kid_id = 0
        self.access_token = ""
        self.refresh_token = ""
        if self.secrets:
            self.secrets.erase("creds")

    def check_pin(self) -> None:
        verify_server_spki_pin(self.server_url, self.spki_pin, self.ca_bundle)

    def enroll(self, code: str, fingerprint: str, label: str, version: str) -> dict:
        self.check_pin()
        r = self._client.post(
            f"{self.base}/enroll",
            json={"code": code, "fingerprint": fingerprint, "label": label, "agent_version": version},
        )
        if r.status_code != 200:
            raise RuntimeError(r.json().get("detail", f"Ghép đôi thất bại ({r.status_code})"))
        d = r.json()
        self.device_id = d["device_id"]
        self.kid_id = int(d["kid_id"])
        self.access_token = d["access_token"]
        self.refresh_token = d["refresh_token"]
        self.policy_pubkey = d["policy_public_key"]
        self.uninstall_verifier = d.get("uninstall_verifier", "")
        self._save_creds()
        return d

    def refresh(self) -> str:
        """Thread-safe token rotation: prevents WebSocket & Heartbeat threads racing on refresh token!"""
        with self._refresh_lock:
            if not self.device_id or not self.refresh_token:
                raise DeviceRevokedError("Chưa ghép đôi.")
            self.check_pin()
            try:
                r = self._client.post(
                    f"{self.base}/token/refresh",
                    json={"device_id": self.device_id, "refresh_token": self.refresh_token},
                )
            except httpx.HTTPError as exc:
                raise UplinkOfflineError(str(exc)) from exc
            if r.status_code == 401:
                raise DeviceRevokedError("Thiết bị đã bị thu hồi.")
            if r.status_code != 200:
                raise UplinkOfflineError(f"Refresh HTTP {r.status_code}")
            d = r.json()
            self.access_token = d["access_token"]
            self.refresh_token = d["refresh_token"]
            self._save_creds()
            return self.access_token

    def _authed(self, method: str, path: str, payload: dict | None = None) -> dict:
        for attempt in range(2):
            self.check_pin()
            hdrs = {"Authorization": f"Bearer {self.access_token}"}
            try:
                r = self._client.request(method, f"{self.base}{path}", headers=hdrs, json=payload)
            except httpx.HTTPError as exc:
                raise UplinkOfflineError(str(exc)) from exc
            if r.status_code == 401 and attempt == 0:
                self.refresh()
                continue
            if r.status_code == 401:
                raise DeviceRevokedError("Token bị từ chối.")
            if r.status_code >= 400:
                raise RuntimeError(r.text)
            return r.json()
        raise UplinkOfflineError("Không kết nối được máy chủ.")

    def heartbeat(self, payload: dict) -> tuple[dict, float]:
        t0 = time.monotonic()
        res = self._authed("POST", "/heartbeat", payload)
        return res, time.monotonic() - t0

    def fetch_policy(self) -> dict:
        return self._authed("GET", "/policy")

    def push_events(self, events: list[dict]) -> dict:
        return self._authed("POST", "/events", {"events": events})

    def send_request(self, payload: dict) -> dict:
        return self._authed("POST", "/requests", payload)

    def mint_kid_ticket(self) -> str:
        return self._authed("POST", "/kid-ticket")["code"]

    def verify_uninstall(self, password: str) -> bool:
        try:
            res = self._authed("POST", "/uninstall", {"password": password})
            return bool(res.get("ok"))
        except Exception:
            return False


class UrgentWsLoop:
    def __init__(self, uplink: ServerUplink, on_message: Callable[[dict], None], on_revoked: Callable[[], None]):
        self.uplink = uplink
        self.on_message = on_message
        self.on_revoked = on_revoked
        self._stop = threading.Event()

    def start(self) -> None:
        threading.Thread(target=self._thread_main, daemon=True, name="agent-ws").start()

    def stop(self) -> None:
        self._stop.set()

    def _thread_main(self) -> None:
        asyncio.run(self._run())

    async def _run(self) -> None:
        import websockets

        backoff = 1.5
        while not self._stop.is_set():
            if not self.uplink.is_paired():
                await asyncio.sleep(2.0)
                continue
            try:
                self.uplink.check_pin()
                ws_url = self.uplink.base.replace("https://", "wss://").replace("http://", "ws://") + "/ws"
                ssl_ctx = ssl.create_default_context(cafile=self.uplink.ca_bundle) if self.uplink.ca_bundle else ssl.create_default_context()
                ssl_ctx.minimum_version = ssl.TLSVersion.TLSv1_2
                async with websockets.connect(ws_url, ssl=ssl_ctx if ws_url.startswith("wss://") else None, open_timeout=8) as ws:
                    await ws.send(json.dumps({"type": "auth", "token": self.uplink.access_token}))
                    backoff = 1.5
                    while not self._stop.is_set():
                        try:
                            raw = await asyncio.wait_for(ws.recv(), timeout=20.0)
                            msg = json.loads(raw)
                            self.on_message(msg)
                            if msg.get("type") == "directive" and isinstance(msg.get("directive"), dict):
                                did = msg["directive"].get("id")
                                if isinstance(did, int) and did > 0:
                                    await ws.send(json.dumps({"type": "ack", "ids": [did]}))
                        except asyncio.TimeoutError:
                            await ws.send(json.dumps({"type": "ping"}))
            except Exception as exc:
                code = getattr(exc, "code", None)
                if code == 4401:
                    try:
                        self.uplink.refresh()
                    except DeviceRevokedError:
                        self.on_revoked()
                await asyncio.sleep(min(25.0, backoff))
                backoff = min(25.0, backoff * 1.6)
