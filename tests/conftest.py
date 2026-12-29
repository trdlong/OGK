"""Fixture dùng chung cho pytest.

- `make_settings`: Settings trỏ tới thư mục tạm (DB, khóa ký riêng cho từng test).
- `client`: TestClient của FastAPI (in-process, không cần mạng) với base_url HTTPS để cookie
  Secure được gửi.
- `live_server`: chạy Uvicorn thật có TLS trên cổng ngẫu nhiên trong một luồng — dùng cho test
  tích hợp với agent (ghim chứng chỉ, WebSocket).
Không test nào cần Internet hay quyền Administrator.
"""
from __future__ import annotations

import base64
import os
import secrets
import socket
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "agent"))

os.environ.setdefault("OGK_DATA_KEY", base64.b64encode(secrets.token_bytes(32)).decode())

from server.app.config import Settings  # noqa: E402

PARENT_PW = "MatKhauThu@2026"


@pytest.fixture
def make_settings(tmp_path):
    def _make(name: str = "srv") -> Settings:
        d = tmp_path / name
        d.mkdir(exist_ok=True)
        s = Settings(data_key=base64.b64decode(os.environ["OGK_DATA_KEY"]))
        s.db_path = d / "ogk.db"
        s.instance_dir = d
        s.rate_limit_auth_per_min = 1000
        return s
    return _make


@pytest.fixture
def app(make_settings):
    from server.app.main import create_app
    return create_app(make_settings())


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient
    with TestClient(app, base_url="https://testserver") as c:
        yield c


def register(client, email: str = "me@example.com", password: str = PARENT_PW, name: str = "Mẹ") -> str:
    """Đăng ký phụ huynh, trả về CSRF token và gắn sẵn vào header của client."""
    r = client.post("/api/v1/auth/register", json={"email": email, "password": password, "display_name": name})
    assert r.status_code == 201, r.text
    csrf = r.json()["csrf_token"]
    client.headers["X-CSRF-Token"] = csrf
    return csrf


def free_port() -> int:
    """Cổng trống ở cả TCP lẫn UDP: DNS cần cả hai, mà Windows/Hyper-V hay giữ riêng một dải cổng UDP."""
    import random

    for _ in range(50):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp, socket.socket() as tcp:
            udp.bind(("127.0.0.1", 0))
            port = udp.getsockname()[1]
            try:
                tcp.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    for port in random.sample(range(20000, 49000), 200):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp, socket.socket() as tcp:
            try:
                udp.bind(("127.0.0.1", port))
                tcp.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise OSError("Không tìm được cổng trống ở cả TCP và UDP")


class LiveServer:
    """Uvicorn chạy trong luồng nền với TLS; dừng bằng stop()."""

    def __init__(self, settings: Settings, certs_dir: Path):
        import uvicorn
        from server.app.main import create_app

        self.settings = settings
        self.port = free_port()
        self.app = create_app(settings)
        cfg = uvicorn.Config(self.app, host="127.0.0.1", port=self.port, log_level="warning",
                             ssl_certfile=str(certs_dir / "server.crt"), ssl_keyfile=str(certs_dir / "server.key"))
        self.server = uvicorn.Server(cfg)
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    @property
    def url(self) -> str:
        return f"https://localhost:{self.port}"

    def start(self) -> "LiveServer":
        self.thread.start()
        deadline = time.time() + 15
        while not self.server.started:
            if time.time() > deadline:
                raise RuntimeError("Server không khởi động được")
            time.sleep(0.05)
        return self

    def stop(self) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=10)


@pytest.fixture(scope="session")
def certs_dir(tmp_path_factory) -> Path:
    """Sinh bộ chứng chỉ riêng cho phiên test (không đụng tới certs/ thật)."""
    sys.path.insert(0, str(ROOT / "tools"))
    from gen_certs import generate
    d = tmp_path_factory.mktemp("certs")
    generate(d, force=True)
    return d


@pytest.fixture(scope="session")
def other_certs_dir(tmp_path_factory) -> Path:
    """Bộ chứng chỉ KHÁC (khóa khác) để kiểm tra agent từ chối khi pin không khớp."""
    sys.path.insert(0, str(ROOT / "tools"))
    from gen_certs import generate
    d = tmp_path_factory.mktemp("certs_other")
    generate(d, force=True)
    return d


@pytest.fixture
def live_server(make_settings, certs_dir):
    srv = LiveServer(make_settings("live"), certs_dir).start()
    yield srv
    srv.stop()
