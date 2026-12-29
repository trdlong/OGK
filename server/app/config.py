"""Cấu hình OGK-Server, đọc từ biến môi trường và tệp .env ở thư mục gốc.

Liên quan: F5.5 (khóa dữ liệu lấy từ biến môi trường, không hardcode), F5.2 (hạn phiên 12 giờ),
F3.4 (lưu trữ 90 ngày), P1 (mã ghép đôi 10 phút), F5.4 (access token 15 phút).
"""
from __future__ import annotations

import base64
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVER_DIR = ROOT_DIR / "server"


def load_dotenv(path: Path = ROOT_DIR / ".env") -> None:
    """Nạp tệp .env đơn giản (KEY=VALUE) vào os.environ nếu biến chưa được đặt.

    Tự viết vài dòng thay vì thêm thư viện python-dotenv để giữ danh sách phụ thuộc ngắn.
    """
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@dataclass
class Settings:
    """Toàn bộ tham số cấu hình của server. Có giá trị mặc định an toàn cho phòng lab."""

    data_key: bytes = b""
    db_path: Path = SERVER_DIR / "instance" / "ogk.db"
    instance_dir: Path = SERVER_DIR / "instance"
    cert_file: Path = ROOT_DIR / "certs" / "server.crt"
    key_file: Path = ROOT_DIR / "certs" / "server.key"
    dashboard_dist: Path = ROOT_DIR / "dashboard" / "dist"
    host: str = "0.0.0.0"
    port: int = 8443
    session_hours: int = 12
    access_token_minutes: int = 15
    refresh_token_days: int = 90
    pairing_minutes: int = 10
    retention_days: int = 90
    login_max_failures: int = 5
    lockout_minutes: int = 15
    rate_limit_auth_per_min: int = 20
    rate_limit_global_per_min: int = 600
    max_body_bytes: int = 1_000_000
    heartbeat_seconds: int = 60
    consent_version: str = "2026.2"
    cookie_secure: bool = True
    extra: dict = field(default_factory=dict)


def get_settings() -> Settings:
    """Tạo Settings từ môi trường. Báo lỗi rõ ràng bằng tiếng Việt nếu thiếu OGK_DATA_KEY."""
    load_dotenv()
    raw_key = os.environ.get("OGK_DATA_KEY", "")
    if not raw_key:
        raise RuntimeError(
            "Thiếu biến môi trường OGK_DATA_KEY. Hãy chạy setup.bat (hoặc python tools/gen_env.py)."
        )
    key = base64.b64decode(raw_key)
    if len(key) != 32:
        raise RuntimeError("OGK_DATA_KEY phải là 32 byte mã hóa base64 (AES-256-GCM).")
    s = Settings(data_key=key)
    if os.environ.get("OGK_DB_PATH"):
        s.db_path = Path(os.environ["OGK_DB_PATH"])
    if os.environ.get("OGK_INSTANCE_DIR"):
        s.instance_dir = Path(os.environ["OGK_INSTANCE_DIR"])
    if os.environ.get("OGK_CERT_FILE"):
        s.cert_file = Path(os.environ["OGK_CERT_FILE"])
    if os.environ.get("OGK_KEY_FILE"):
        s.key_file = Path(os.environ["OGK_KEY_FILE"])
    s.host = os.environ.get("OGK_HOST", s.host)
    s.port = int(os.environ.get("OGK_PORT", s.port))
    s.retention_days = int(os.environ.get("OGK_RETENTION_DAYS", s.retention_days))
    return s
