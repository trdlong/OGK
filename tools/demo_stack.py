"""Dựng nhanh một "hệ thống demo" bằng TIẾN TRÌNH THẬT trong thư mục tạm (dùng cho công cụ đo M4 và e2e).

- OGK-Server: `python -m server.app.main` với DB/khóa ký riêng trong thư mục tạm (không đụng dữ liệu thật).
- Phụ huynh đăng ký, tạo trẻ, tạo mã ghép đôi qua HTTPS (đúng như dashboard).
- OGK-Agent chế độ dev: `python -m ogk_agent run --console … <mã>` (không cần Admin).
- Tray được giả lập bằng nhịp tim tới API cục bộ (biểu tượng hiện, đang thao tác).
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
PASSWORD = "MatKhauDo@2026"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@dataclass
class Stack:
    tmp: Path
    server: subprocess.Popen
    agent: subprocess.Popen | None = None
    client: httpx.Client | None = None
    child_id: int = 0
    data_dir: Path = Path()
    _stop: threading.Event = field(default_factory=threading.Event)

    def local(self, method: str, path: str, body: dict | None = None):
        info = json.loads((self.data_dir / "ipc" / "tray_token").read_text(encoding="utf-8"))
        req = urllib.request.Request(f"http://127.0.0.1:{info['port']}{path}", method=method,
                                     data=json.dumps(body or {}).encode() if method == "POST" else None,
                                     headers={"X-OGK-Token": info["token"], "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read().decode("utf-8"))

    def beat(self) -> None:
        self.local("POST", "/tray/beat", {"idle_sec": 0, "session_locked": False, "icon_visible": True,
                                          "overlay_visible": True, "pid": os.getpid()})

    def start_beating(self) -> None:
        """Giả lập Tray: gửi nhịp tim mỗi 2 giây ở luồng nền."""
        def loop():
            while not self._stop.is_set():
                try:
                    self.beat()
                except Exception:
                    pass
                self._stop.wait(2)
        threading.Thread(target=loop, daemon=True).start()

    def stop(self) -> None:
        self._stop.set()
        for p in (self.agent, self.server):
            if p is not None:
                p.terminate()
                try:
                    p.wait(10)
                except subprocess.TimeoutExpired:
                    p.kill()


def start_stack(log=print) -> Stack:
    tmp = Path(tempfile.mkdtemp(prefix="ogk_stack_"))
    port = free_port()  # không dùng 8443: có thể đang là server demo thật, số đo và tài khoản thử sẽ lẫn vào đó
    url = f"https://localhost:{port}"
    env = dict(os.environ, PYTHONUTF8="1", OGK_DB_PATH=str(tmp / "stack.db"), OGK_INSTANCE_DIR=str(tmp),
               OGK_PORT=str(port))
    server = subprocess.Popen([PY, "-m", "server.app.main"], cwd=ROOT, env=env,
                              stdout=open(tmp / "server.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
    st = Stack(tmp=tmp, server=server, data_dir=tmp / "devdata")
    if subprocess.call([PY, str(ROOT / "tools" / "wait_server.py"), url + "/api/v1/health"], cwd=ROOT) != 0:
        st.stop()
        raise RuntimeError("Server không khởi động (xem server.log)")
    c = httpx.Client(base_url=url + "/api/v1", verify=str(ROOT / "certs" / "ca.crt"), timeout=15)
    r = c.post("/auth/register", json={"email": f"do{int(time.time() * 1000)}@example.com", "password": PASSWORD,
                                       "display_name": "Mẹ"})
    r.raise_for_status()
    c.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    st.client = c
    st.child_id = c.post("/children", json={"display_name": "Con đo đạc"}).json()["id"]
    ver = c.get("/meta").json()["consent_version"]
    code = c.post(f"/children/{st.child_id}/pairing", json={"password": PASSWORD, "consent_accepted": True,
                                                             "consent_version": ver}).json()["code"]
    aenv = dict(env, PYTHONPATH=str(ROOT / "agent"))
    st.agent = subprocess.Popen([PY, "-m", "ogk_agent", "run", "--console", "--server", url,
                                 "--pin-file", "certs/server_pin.txt", "--ca-file", "certs/ca.crt",
                                 "--data-dir", str(st.data_dir), "--no-tray-launch", code],
                                cwd=ROOT, env=aenv, stdin=subprocess.DEVNULL,
                                stdout=open(tmp / "agent.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
    deadline = time.time() + 40
    while True:
        try:
            if st.local("GET", "/status")["paired"]:
                break
        except Exception:
            pass
        if time.time() > deadline:
            st.stop()
            raise RuntimeError("Agent không ghép đôi được (xem agent.log)")
        time.sleep(0.5)
    st.start_beating()
    log(f"Hệ thống đo đã sẵn sàng (thư mục tạm {tmp})")
    return st
