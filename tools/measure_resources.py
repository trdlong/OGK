r"""M4 — CPU và RAM của OGK-Agent lúc RẢNH và lúc CAO ĐIỂM (≥ 30 mẫu mỗi pha).

Phương pháp:
- Dựng hệ thống thật bằng tools/demo_stack.py (server + agent dev đã ghép đôi; Tray giả lập), hoặc
  đo một agent đang chạy bằng --pid.
- Lấy mẫu mỗi 1 giây bằng psutil: cpu_percent (quy về % của TOÀN máy = % một lõi / số luồng logic) và RSS (MiB)
  của tiến trình agent.
- Pha "rảnh": agent chạy bình thường (nhịp 1 giây, quét ứng dụng 2 giây, heartbeat), không truy vấn DNS thêm.
- Pha "cao điểm": trong lúc lấy mẫu, 4 luồng gửi liên tục truy vấn DNS (tên miền khác nhau, có chặn và
  cho phép) tới DNS proxy của agent → mô phỏng trình duyệt mở nhiều trang cùng lúc.
- Kết quả: tests/results/m4/resources_samples.csv, resources_summary.md

Chạy: .venv\Scripts\python tools\measure_resources.py [--samples 40] [--pid PID --dns-port 15353]
"""
from __future__ import annotations

import argparse
import random
import socket
import sys
import threading
import time
from pathlib import Path

import psutil
from dnslib import DNSRecord

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from measure_common import summarize, write_csv, write_summary  # noqa: E402


def dns_load(port: int, stop: threading.Event, counter: list[int]) -> None:
    names = ["olm.vn", "www.facebook.com", "vnexpress.net", "www.tiktok.com", "wikipedia.org", "hocmai.vn"]
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(2)
        while not stop.is_set():
            name = f"t{random.randint(0, 99999)}.{random.choice(names)}"
            try:
                s.sendto(DNSRecord.question(name).pack(), ("127.0.0.1", port))
                s.recvfrom(4096)
                counter[0] += 1
            except OSError:
                pass


def real_process(proc: psutil.Process) -> psutil.Process:
    """python.exe của môi trường ảo trên Windows chỉ là trình khởi chạy, nó sinh ra tiến trình python THẬT.
    Đo nhầm trình khởi chạy sẽ ra RAM ~4 MiB, CPU ~0% → chọn tiến trình con lớn nhất nếu có."""
    try:
        kids = proc.children(recursive=True)
    except psutil.Error:
        kids = []
    return max(kids, key=lambda p: p.memory_info().rss) if kids else proc


def sample(proc: psutil.Process, n: int, phase: str) -> list[dict]:
    cpus = psutil.cpu_count(logical=True) or 1
    proc.cpu_percent(None)
    rows = []
    for i in range(n):
        time.sleep(1)
        rows.append({"phase": phase, "i": i, "cpu_percent_machine": proc.cpu_percent(None) / cpus,
                     "rss_mib": proc.memory_info().rss / 2**20})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--pid", type=int)
    ap.add_argument("--dns-port", type=int, default=15353)
    a = ap.parse_args()
    n = max(30, a.samples)
    stack = None
    if a.pid:
        proc = real_process(psutil.Process(a.pid))
        port = a.dns_port
    else:
        from demo_stack import start_stack
        stack = start_stack()
        proc = real_process(psutil.Process(stack.agent.pid))
        print(f'Đo tiến trình PID {proc.pid} ({proc.name()})')
        port = stack.local("GET", "/status").get("dns_port") or a.dns_port
        time.sleep(10)  # cho agent ổn định sau khởi động
    try:
        rows = sample(proc, n, "ranh")
        stop, counter = threading.Event(), [0]
        threads = [threading.Thread(target=dns_load, args=(port, stop, counter), daemon=True) for _ in range(4)]
        for t in threads:
            t.start()
        t0 = time.time()
        rows += sample(proc, n, "cao_diem")
        stop.set()
        qps = counter[0] / (time.time() - t0)
    finally:
        if stack:
            stack.stop()
    write_csv("resources_samples.csv", rows)
    table = []
    for phase, label in [("ranh", "Rảnh"), ("cao_diem", f"Cao điểm (~{qps:.0f} truy vấn DNS/giây)")]:
        c = summarize([r["cpu_percent_machine"] for r in rows if r["phase"] == phase])
        m = summarize([r["rss_mib"] for r in rows if r["phase"] == phase])
        table.append({"Pha": label, "Số mẫu": c["n"], "CPU TB (% máy)": c["mean"], "CPU p95 (% máy)": c["p95"],
                      "CPU max (% máy)": c["max"], "RAM TB (MiB)": m["mean"], "RAM max (MiB)": m["max"]})
    write_summary("resources_summary.md", "M4 — Tài nguyên của OGK-Agent", table,
                  "CPU quy về phần trăm của toàn bộ CPU máy (100% = mọi luồng logic bận). RAM là RSS của tiến trình "
                  "python chạy agent (chưa gồm Tray UI).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
