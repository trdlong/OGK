r"""M4/M5 — Hai số đo khi kênh truyền có sự cố, 30 agent độc lập mỗi phép đo (khoảng 4 phút).

Dựng hệ thống: server là tiến trình riêng (TLS thật, CSDL tạm); 30 `AgentRuntime` thật (luồng heartbeat và WebSocket
thật) chạy trong tiến trình đo, mỗi agent là một trẻ + một thiết bị đã ghép đôi. Dùng nhiều agent song song thay cho
một agent lặp 30 lần: mẫu vẫn độc lập mà không phải chờ 30 chu kỳ heartbeat 60 giây nối tiếp.

1. `no_ws` — lệnh khẩn khi MẤT WEBSOCKET (P3, dự phòng bằng P2): luồng WebSocket của agent bị tắt. Mỗi agent chờ một
   khoảng NGẪU NHIÊN 0–60 giây rồi nhận lệnh Khóa (rơi đều vào mọi vị trí trong chu kỳ heartbeat). Đo từ ngay trước
   khi phụ huynh gửi lệnh tới khi agent chuyển sang "locked".
2. `recover` — PHỤC HỒI sau mất mạng (P4, M5): mỗi agent đi qua một bộ chuyển tiếp TCP riêng. Bộ này bị ngắt 5–60 giây
   (ngẫu nhiên, thời điểm ngắt cũng ngẫu nhiên) rồi mở lại. Đo từ lúc mở lại tới khi (a) WebSocket nối lại,
   (b) heartbeat đầu tiên thành công.

Giới hạn: cùng một máy, không có độ trễ mạng thật; kết nối bị đóng ngay nên agent biết mất mạng liền. Rút cáp thật có
thể lâu hơn vì TCP phải chờ hết hạn (ping WebSocket 20 giây).

Kết quả: tests/results/m4/fallback_samples.csv, fallback_summary.md
Chạy: .venv\Scripts\python tools\measure_fallback.py
"""
from __future__ import annotations

import csv
import logging
import os
import random
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "agent")]
from measure_common import summarize, write_csv, write_summary  # noqa: E402

AGENTS = 30
ENROLL_BATCH = 15  # server giới hạn 20 lần/phút/IP cho /enroll và 20 trẻ mỗi tài khoản → chia hai đợt, hai tài khoản
PASSWORD = "MatKhauDo@2026"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Relay:
    """Bộ chuyển tiếp TCP trong suốt (không giải mã TLS): ngắt được đường mạng của RIÊNG một agent."""

    def __init__(self, target: int):
        self.target, self.port = target, free_port()
        self._socks: set[socket.socket] = set()
        self._lock = threading.Lock()
        self._listener: socket.socket | None = None
        self.up()

    def up(self) -> None:
        self._listener = socket.create_server(("127.0.0.1", self.port))
        threading.Thread(target=self._accept, args=(self._listener,), daemon=True).start()

    def down(self) -> None:
        self._listener.close()
        with self._lock:
            socks, self._socks = self._socks, set()
        for s in socks:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.close()

    def _accept(self, listener: socket.socket) -> None:
        while True:
            try:
                a, _ = listener.accept()
                b = socket.create_connection(("127.0.0.1", self.target))
            except OSError:
                return
            with self._lock:
                self._socks |= {a, b}
            for src, dst in ((a, b), (b, a)):
                threading.Thread(target=self._pump, args=(src, dst), daemon=True).start()

    def _pump(self, src: socket.socket, dst: socket.socket) -> None:
        try:
            while data := src.recv(65536):
                dst.sendall(data)
        except OSError:
            pass
        for s in (src, dst):
            with self._lock:
                self._socks.discard(s)
            s.close()


class NoWebSocket:
    """Thay cho WsClient để mô phỏng mạng chặn WebSocket; mọi phần khác của agent giữ nguyên."""
    connected = False

    def start(self) -> None: ...
    def stop(self) -> None: ...
    def poke(self) -> None: ...


def wait_for(pred, timeout: float, t0: float) -> float | None:
    while time.perf_counter() - t0 < timeout:
        if pred():
            return time.perf_counter() - t0
        time.sleep(0.02)
    return None


def new_parent(port: int, n: int) -> httpx.Client:
    c = httpx.Client(base_url=f"https://localhost:{port}/api/v1", verify=str(ROOT / "certs" / "ca.crt"), timeout=30)
    r = c.post("/auth/register", json={"email": f"do{n}@example.com", "password": PASSWORD, "display_name": "Mẹ"})
    r.raise_for_status()
    c.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    return c


def start_server(tmp: Path) -> tuple[subprocess.Popen, int]:
    port = free_port()
    env = dict(os.environ, PYTHONUTF8="1", OGK_DB_PATH=str(tmp / "m.db"), OGK_INSTANCE_DIR=str(tmp), OGK_PORT=str(port))
    proc = subprocess.Popen([sys.executable, "-m", "server.app.main"], cwd=ROOT, env=env,
                            stdout=(tmp / "server.log").open("w", encoding="utf-8"), stderr=subprocess.STDOUT)
    for _ in range(150):
        try:
            if httpx.get(f"https://localhost:{port}/api/v1/health", verify=str(ROOT / "certs" / "ca.crt")).status_code == 200:
                return proc, port
        except httpx.HTTPError:
            time.sleep(0.2)
    proc.kill()
    raise RuntimeError(f"Server không khởi động, xem {tmp}")


def start_agent(c: httpx.Client, consent: str, port: int, data: Path, websocket: bool):
    from ogk_agent.config import AgentConfig
    from ogk_agent.platform.dev_impl import DevPlatform
    from ogk_agent.runtime import AgentRuntime

    child = c.post("/children", json={"display_name": data.name}).json()["id"]
    code = c.post(f"/children/{child}/pairing", json={"password": PASSWORD, "consent_accepted": True,
                                                      "consent_version": consent}).json()["code"]
    cfg = AgentConfig(server_url=f"https://localhost:{port}", data_dir=str(data), local_api_port=0, enable_dns=False,
                      enable_apps=False, ca_file=str(ROOT / "certs" / "ca.crt"),
                      pin_sha256=(ROOT / "certs" / "server_pin.txt").read_text(encoding="ascii").strip())
    rt = AgentRuntime(cfg, DevPlatform(data, launch_tray_enabled=False), tray_required=False)
    if not websocket:
        rt.ws = NoWebSocket()
    rt.pair(code)
    threading.Thread(target=rt.run, daemon=True).start()
    return rt, child


def sample_no_ws(c: httpx.Client, rt, child: int, relay: Relay) -> list[tuple]:
    time.sleep(random.uniform(0, 60))
    t0 = time.perf_counter()
    r = c.post(f"/children/{child}/commands", json={"type": "lock"})
    r.raise_for_status()
    if r.json()["delivered_live"]:
        raise RuntimeError("WebSocket vẫn hoạt động — phép đo không hợp lệ")
    return [("no_ws", "", wait_for(lambda: rt.status.state == "locked", 130, t0))]


def sample_recover(c: httpx.Client, rt, child: int, relay: Relay) -> list[tuple]:
    if wait_for(lambda: rt.ws.connected, 30, time.perf_counter()) is None:
        raise RuntimeError("WebSocket chưa nối được trước khi thử")
    time.sleep(random.uniform(0, 60))
    outage = random.uniform(5, 60)
    relay.down()
    time.sleep(outage)
    relay.up()
    t0, wall = time.perf_counter(), time.time()
    ws = wait_for(lambda: rt.ws.connected, 120, t0)
    hb = wait_for(lambda: (rt.sync.last_success or 0) > wall, 120, t0)
    return [("recover_ws", f"{outage:.1f}", ws), ("recover_heartbeat", f"{outage:.1f}", hb)]


def run_phase(phase: str, out: Path) -> None:
    """Chạy một phép đo rồi ghi mẫu ra `out`. Hai phép đo là hai tiến trình riêng nên chạy song song được."""
    logging.disable(logging.CRITICAL)
    tmp = out.parent / phase
    tmp.mkdir()
    proc, port = start_server(tmp)
    try:
        c = new_parent(port, 0)
        consent = c.get("/meta").json()["consent_version"]
        agents = []
        for i in range(AGENTS):
            if i == ENROLL_BATCH:
                time.sleep(61)
                c = new_parent(port, 1)
            relay = Relay(port)
            agents.append((c, *start_agent(c, consent, relay.port, tmp / f"a{i}", phase == "recover"), relay))
        rows, errors = [], []

        def work(i: int, client: httpx.Client, rt, child: int, relay: Relay) -> None:
            try:
                for kind, outage, sec in (sample_recover if phase == "recover" else sample_no_ws)(client, rt, child, relay):
                    rows.append({"kind": kind, "agent": i, "outage_s": outage, "seconds": sec})
            except Exception as exc:
                errors.append(f"agent {i}: {exc!r}")

        threads = [threading.Thread(target=work, args=(i, *a)) for i, a in enumerate(agents)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        if errors:
            raise RuntimeError("; ".join(errors))
        with out.open("w", encoding="utf-8", newline="") as f:  # phải đóng tệp trước os._exit
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    finally:
        proc.terminate()
    os._exit(0)  # các luồng agent là luồng nền, không cần đóng từng cái


def main() -> int:
    if len(sys.argv) == 3:
        run_phase(sys.argv[1], Path(sys.argv[2]))
    tmp = Path(tempfile.mkdtemp(prefix="ogk_fallback_"))
    jobs = {p: subprocess.Popen([sys.executable, __file__, p, str(tmp / f"{p}.csv")], cwd=ROOT) for p in ("recover", "no_ws")}
    if any(j.wait() for j in jobs.values()):
        print(f"Phép đo lỗi, xem {tmp}")
        return 1
    rows = [r for p in jobs for r in csv.DictReader((tmp / f"{p}.csv").open(encoding="utf-8"))]
    write_csv("fallback_samples.csv", rows)
    table = []
    for kind, label in [("no_ws", "Lệnh Khóa ngay khi mất WebSocket (đi qua heartbeat)"),
                        ("recover_ws", "WebSocket nối lại sau khi có mạng"),
                        ("recover_heartbeat", "Heartbeat đầu tiên sau khi có mạng")]:
        got = [r["seconds"] for r in rows if r["kind"] == kind]
        s = summarize([float(x) for x in got if x])
        table.append({"Đại lượng": label, "Số mẫu": s["n"], "Quá hạn": sum(1 for x in got if not x), "TB (s)": s["mean"],
                      "p50 (s)": s["p50"], "p95 (s)": s["p95"], "Max (s)": s["max"]})
    write_summary("fallback_summary.md", "M4/M5 — Mất WebSocket và phục hồi sau mất mạng", table,
                  "30 agent thật song song với một server, cùng một máy. Mất mạng 5–60 giây được tạo bằng cách ngắt bộ chuyển "
                  "tiếp TCP riêng của từng agent; chưa thử rút cáp mạng thật.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
