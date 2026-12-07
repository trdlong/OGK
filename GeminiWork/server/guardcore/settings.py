"""Typed runtime configuration loaded strictly from environment / .env."""
from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]


def parse_aes_key(raw: str) -> bytes:
    cleaned = raw.strip()
    if not cleaned:
        raise RuntimeError("Thiếu OGK_MASTER_KEY trong .env (chạy setup.bat hoặc tools/init_env.py).")
    if len(cleaned) == 64:
        try:
            b = bytes.fromhex(cleaned)
            if len(b) == 32:
                return b
        except ValueError:
            pass
    for dec in (base64.urlsafe_b64decode, base64.b64decode):
        try:
            padded = cleaned + "=" * (-len(cleaned) % 4)
            b = dec(padded)
            if len(b) == 32:
                return b
        except Exception:
            pass
    raise RuntimeError("OGK_MASTER_KEY phải giải mã ra đúng 32 byte cho AES-256-GCM.")


@dataclass(frozen=True)
class ServerSettings:
    host: str
    port: int
    storage_dir: Path
    db_file: Path
    tls_cert: Path
    tls_key: Path
    frontend_dist: Path
    master_key: bytes
    cookie_secure: bool = True
    parent_session_hours: int = 12
    kid_session_hours: int = 2
    access_ttl_minutes: int = 15
    refresh_ttl_days: int = 90
    pairing_ttl_minutes: int = 10
    max_login_failures: int = 5
    lockout_minutes: int = 15
    heartbeat_interval_sec: int = 60
    retention_days: int = 90
    max_body_bytes: int = 512 * 1024  # 512 KiB
    global_rpm: int = 600
    auth_rpm: int = 25
    sensitive_rpm: int = 15
    tz_offset_min: int = 420  # UTC+7 Vietnam
    consent_version: str = "2026-v3"


def load_settings() -> ServerSettings:
    load_dotenv(WORKSPACE_ROOT / ".env", override=False)
    storage = Path(os.environ.get("OGK_STORAGE_DIR", str(WORKSPACE_ROOT / "server" / "storage")))
    certs = Path(os.environ.get("OGK_CERT_DIR", str(WORKSPACE_ROOT / "certs")))
    return ServerSettings(
        host=os.environ.get("OGK_HOST", "127.0.0.1"),
        port=int(os.environ.get("OGK_PORT", "8443")),
        storage_dir=storage,
        db_file=Path(os.environ.get("OGK_DB_FILE", str(storage / "guardcore.db"))),
        tls_cert=Path(os.environ.get("OGK_TLS_CERT", str(certs / "server.crt"))),
        tls_key=Path(os.environ.get("OGK_TLS_KEY", str(certs / "server.key"))),
        frontend_dist=Path(os.environ.get("OGK_FRONTEND_DIST", str(WORKSPACE_ROOT / "dashboard" / "dist"))),
        master_key=parse_aes_key(os.environ.get("OGK_MASTER_KEY", "")),
        cookie_secure=os.environ.get("OGK_COOKIE_SECURE", "1") != "0",
        retention_days=int(os.environ.get("OGK_RETENTION_DAYS", "90")),
        tz_offset_min=int(os.environ.get("OGK_TZ_OFFSET_MIN", "420")),
    )
