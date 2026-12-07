"""Cryptography & security engine: Argon2id, AES-256-GCM, Ed25519, SHA-256 Ledger Chain, TOTP, Rate Limiter."""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from collections import deque
from pathlib import Path

import pyotp
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from passlib.hash import argon2
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

# ---------- Password Hashing (Argon2id — OWASP Parameters) ----------
_ARGON2 = argon2.using(type="ID", memory_cost=65536, time_cost=3, parallelism=4)
_dummy_lock = threading.Lock()
_dummy_hash_cache: str | None = None


def check_password_strength(pw: str) -> str | None:
    if not pw or not pw.strip():
        return "Mật khẩu không được để trống."
    if len(pw) < 10:
        return "Mật khẩu cần tối thiểu 10 ký tự."
    if len(pw) > 256:
        return "Mật khẩu tối đa 256 ký tự."
    if not any(c.isupper() for c in pw):
        return "Mật khẩu cần ít nhất 1 chữ hoa."
    if not any(c.islower() for c in pw):
        return "Mật khẩu cần ít nhất 1 chữ thường."
    if not any(c.isdigit() for c in pw):
        return "Mật khẩu cần ít nhất 1 chữ số."
    if not any((not c.isalnum()) and (not c.isspace()) for c in pw):
        return "Mật khẩu cần ít nhất 1 ký tự đặc biệt."
    return None


def hash_secret(plain: str) -> str:
    return _ARGON2.hash(plain)


def verify_secret(plain: str, hashed: str) -> bool:
    try:
        return _ARGON2.verify(plain, hashed)
    except (ValueError, TypeError):
        return False


def dummy_argon2_hash() -> str:
    global _dummy_hash_cache
    if _dummy_hash_cache is None:
        with _dummy_lock:
            if _dummy_hash_cache is None:
                _dummy_hash_cache = hash_secret("GuardCore#DummyTimingEqualizer2026")
    return _dummy_hash_cache


# ---------- AES-256-GCM Encrypted Column ----------
_AES_KEY: bytes | None = None
_CIPHER_TAG = "gcm1:"


def configure_aes_key(key: bytes) -> None:
    global _AES_KEY
    if len(key) != 32:
        raise ValueError("AES-256 key must be 32 bytes.")
    _AES_KEY = key


def aes_encrypt(text: str, key: bytes | None = None) -> str:
    k = key if key is not None else _AES_KEY
    if k is None:
        raise RuntimeError("AES master key not configured.")
    nonce = os.urandom(12)
    ct = AESGCM(k).encrypt(nonce, text.encode("utf-8"), None)
    return _CIPHER_TAG + base64.b64encode(nonce + ct).decode("ascii")


def aes_decrypt(token: str, key: bytes | None = None) -> str:
    k = key if key is not None else _AES_KEY
    if k is None:
        raise RuntimeError("AES master key not configured.")
    if not token.startswith(_CIPHER_TAG):
        raise ValueError("Invalid ciphertext prefix.")
    raw = base64.b64decode(token[len(_CIPHER_TAG):])
    if len(raw) < 28:
        raise ValueError("Truncated ciphertext.")
    return AESGCM(k).decrypt(raw[:12], raw[12:], None).decode("utf-8")


class SealedString(TypeDecorator):
    """Transparent SQLAlchemy AES-256-GCM encrypted text column."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else aes_encrypt(str(value))

    def process_result_value(self, value, dialect):
        return None if value is None else aes_decrypt(value)


# ---------- Digests, Tokens & Constant-Time Compare ----------
def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def random_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def safe_equals(a: str | None, b: str | None) -> bool:
    if a is None or b is None:
        return False
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


# ---------- Ed25519 Canonical Policy Signing ----------
def canonical_bytes(obj: object) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class Ed25519Authority:
    def __init__(self, key_file: Path):
        key_file.parent.mkdir(parents=True, exist_ok=True)
        if key_file.exists():
            self._priv = serialization.load_pem_private_key(key_file.read_bytes(), password=None)
        else:
            self._priv = Ed25519PrivateKey.generate()
            key_file.write_bytes(
                self._priv.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
            try:
                os.chmod(key_file, 0o600)
            except OSError:
                pass

    def sign_payload(self, payload: dict) -> str:
        return base64.b64encode(self._priv.sign(canonical_bytes(payload))).decode("ascii")

    def public_key_b64(self) -> str:
        raw = self._priv.public_key().public_bytes(
            serialization.Encoding.Raw,
            serialization.PublicFormat.Raw,
        )
        return base64.b64encode(raw).decode("ascii")


def verify_ed25519(public_key_b64: str, payload: dict, signature_b64: str) -> bool:
    try:
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_b64))
        pub.verify(base64.b64decode(signature_b64), canonical_bytes(payload))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


# ---------- SHA-256 Tamper-Evident Ledger Chain ----------
GENESIS_HASH = "0" * 64


def compute_ledger_hash(
    prev_hash: str,
    ts: dt.datetime,
    account_id: int | None,
    kid_id: int | None,
    actor_kind: str,
    actor_ref: str,
    ip: str,
    event_code: str,
    subject_ref: str,
    before_json: str | None,
    after_json: str | None,
) -> str:
    material = canonical_bytes(
        {
            "prev": prev_hash,
            "ts": ts.isoformat(timespec="seconds"),
            "acc": account_id,
            "kid": kid_id,
            "ak": actor_kind,
            "ar": actor_ref,
            "ip": ip,
            "ec": event_code,
            "sr": subject_ref,
            "old": before_json,
            "new": after_json,
        }
    )
    return hashlib.sha256(material).hexdigest()


# ---------- Replay-Proof TOTP 2FA ----------
def verify_totp_step(secret: str, code: str, last_used_step: int | None) -> int | None:
    digits = code.strip().replace(" ", "")
    if not digits.isdigit() or len(digits) != 6:
        return None
    totp = pyotp.TOTP(secret)
    cur_step = int(time.time()) // 30
    floor_step = last_used_step if last_used_step is not None else -1
    for delta in (-1, 0, 1):
        step = cur_step + delta
        if step <= floor_step:
            continue
        if totp.verify(digits, for_time=step * 30, valid_window=0):
            return step
    return None


# ---------- Bounded Memory Sliding-Window Rate Limiter ----------
class RateLimiter:
    def __init__(self, max_hits: int, window_sec: float = 60.0, max_buckets: int = 8192):
        self.max_hits = max_hits
        self.window_sec = window_sec
        self.max_buckets = max_buckets
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()
        self._ops = 0

    def check(self, key: str, now: float | None = None) -> bool:
        t = time.monotonic() if now is None else now
        cutoff = t - self.window_sec
        with self._lock:
            self._ops += 1
            if self._ops >= 400 or len(self._buckets) > self.max_buckets:
                self._evict(cutoff)
                self._ops = 0
            dq = self._buckets.get(key)
            if dq is None:
                dq = deque()
                self._buckets[key] = dq
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= self.max_hits:
                return False
            dq.append(t)
            return True

    def _evict(self, cutoff: float) -> None:
        stale = []
        for k, dq in self._buckets.items():
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if not dq:
                stale.append(k)
        for k in stale:
            self._buckets.pop(k, None)
        if len(self._buckets) > self.max_buckets:
            for k in list(self._buckets.keys())[: len(self._buckets) - self.max_buckets]:
                self._buckets.pop(k, None)
