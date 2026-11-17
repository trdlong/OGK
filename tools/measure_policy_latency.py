r"""M4 — Độ trễ áp chính sách từ dashboard đến máy trẻ, và độ trễ lệnh khẩn (≥ 30 mẫu).

Phương pháp (tiến trình thật, tools/demo_stack.py):
- Chính sách: phụ huynh PUT /children/{id}/policy (đổi quota ngày thường luân phiên) → đo đến khi API cục bộ
  của agent báo `policy_version` mới (hỏi mỗi 20 ms). Đường đi: server ký → đẩy "policy_update" qua WebSocket
  → agent GET /device/policy → kiểm chữ ký → áp dụng.
- Lệnh khẩn: POST /children/{id}/commands {"type":"lock"} → đo đến khi agent ở trạng thái "locked";
  rồi "unlock" → đo đến khi về "active".
- Thời điểm bắt đầu = ngay TRƯỚC khi gửi request của phụ huynh; mọi tiến trình chạy trên cùng máy (localhost),
  nên số đo KHÔNG gồm độ trễ mạng Internet/LAN thật.
- Kết quả: tests/results/m4/policy_latency_samples.csv, policy_latency_summary.md

Chạy: .venv\Scripts\python tools\measure_policy_latency.py [--samples 30]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from demo_stack import start_stack  # noqa: E402
from measure_common import summarize, write_csv, write_summary  # noqa: E402


def wait_for(pred, timeout: float = 90, step: float = 0.02) -> float | None:
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        if pred():
            return time.perf_counter() - t0
        time.sleep(step)
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=30)
    a = ap.parse_args()
    n = max(30, a.samples)
    st = start_stack()
    rows = []
    try:
        c, cid = st.client, st.child_id
        settings = c.get(f"/children/{cid}/policy").json()["settings"]
        time.sleep(3)  # chờ WebSocket kết nối
        for i in range(n):
            settings["quota"]["weekday_min"] = 600 + i  # quota lớn để không bị khóa vì hết giờ
            settings["quota"]["weekend_min"] = 600 + i
            t0 = time.perf_counter()
            ver = c.put(f"/children/{cid}/policy", json=settings).json()["version"]
            dt = wait_for(lambda: st.local("GET", "/status")["policy_version"] >= ver)
            rows.append({"kind": "policy", "i": i, "seconds": (time.perf_counter() - t0) if dt is not None else None})
            time.sleep(0.3)
        for i in range(n):
            t0 = time.perf_counter()
            c.post(f"/children/{cid}/commands", json={"type": "lock"}).raise_for_status()
            ok = wait_for(lambda: st.local("GET", "/status")["state"] == "locked", 15)
            rows.append({"kind": "lock", "i": i, "seconds": (time.perf_counter() - t0) if ok is not None else None})
            t0 = time.perf_counter()
            c.post(f"/children/{cid}/commands", json={"type": "unlock"}).raise_for_status()
            ok = wait_for(lambda: st.local("GET", "/status")["state"] == "active", 15)
            rows.append({"kind": "unlock", "i": i, "seconds": (time.perf_counter() - t0) if ok is not None else None})
    finally:
        st.stop()
    write_csv("policy_latency_samples.csv", rows)
    table = []
    for kind, label, target in [("policy", "Áp chính sách mới", "≤ 60 s"), ("lock", "Lệnh Khóa ngay", "< 5 s"),
                                ("unlock", "Lệnh Mở khóa", "< 5 s")]:
        vals = [r["seconds"] * 1000 for r in rows if r["kind"] == kind and r["seconds"] is not None]
        miss = sum(1 for r in rows if r["kind"] == kind and r["seconds"] is None)
        s = summarize(vals)
        table.append({"Loại": label, "Yêu cầu": target, "Số mẫu": s["n"], "Quá hạn": miss, "TB (ms)": s["mean"],
                      "p50 (ms)": s["p50"], "p95 (ms)": s["p95"], "Max (ms)": s["max"]})
    write_summary("policy_latency_summary.md", "M4 — Độ trễ áp chính sách và lệnh khẩn", table,
                  "Server và agent chạy trên cùng một máy (localhost) — chưa gồm độ trễ mạng LAN/Internet thật. "
                  "Thời gian gồm cả bước agent hỏi API cục bộ mỗi 20 ms (sai số đo ≤ 20 ms).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
