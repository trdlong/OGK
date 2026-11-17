r"""M4 — Độ trễ DNS p50/p95 khi CÓ và KHÔNG CÓ agent (≥ 30 mẫu mỗi trường hợp).

Phương pháp:
- "Không agent": gửi truy vấn A trực tiếp tới DNS thượng nguồn (mặc định 1.1.1.1).
- "Có agent": chạy DnsProxy của OGK (cùng mã với agent) ở 127.0.0.1:<cổng> với chính sách mặc định,
  thượng nguồn như trên; gửi cùng bộ truy vấn qua proxy. Đo hai trạng thái:
    * cold  — tên miền chưa có trong cache của proxy (lần đầu mỗi tên)
    * warm  — lặp lại (trả từ cache theo TTL)
    * blocked — tên miền bị chặn (trả ngay 127.0.0.1, không hỏi thượng nguồn)
- Thời gian đo bằng time.perf_counter() quanh một lượt gửi/nhận UDP (dnslib), đơn vị mili-giây.
- Cần Internet. Kết quả: tests/results/m4/dns_samples.csv và dns_summary.md

Chạy: .venv\Scripts\python tools\measure_dns.py [--samples 40] [--upstream 1.1.1.1] [--port 15353]
"""
from __future__ import annotations

import argparse
import socket
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "agent"))
sys.path.insert(0, str(ROOT / "tools"))

from dnslib import DNSRecord  # noqa: E402

from measure_common import summarize, write_csv, write_summary  # noqa: E402

ALLOWED = ["olm.vn", "hocmai.vn", "vnexpress.net", "wikipedia.org", "khanacademy.org", "duolingo.com", "vtv.vn",
           "scratch.mit.edu", "code.org", "quizlet.com", "kahoot.com", "geogebra.org", "nhandan.vn", "tuoitre.vn",
           "zingmp3.vn", "pbskids.org", "nasa.gov", "britannica.com", "ted.com", "coursera.org", "edx.org",
           "desmos.com", "typing.com", "w3schools.com", "codecademy.com", "brilliant.org", "ixl.com", "starfall.com",
           "readworks.org", "getepic.com", "cambridge.org", "merriam-webster.com", "lego.com", "disney.com",
           "spotify.com", "canva.com", "zoom.us", "office.com", "vietjack.com", "loigiaihay.com"]
BLOCKED = ["www.facebook.com", "www.tiktok.com", "www.instagram.com", "discord.com", "x.com"]


def query(server: tuple[str, int], name: str, timeout: float = 3.0) -> float | None:
    q = DNSRecord.question(name, "A").pack()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        t0 = time.perf_counter()
        try:
            s.sendto(q, server)
            s.recvfrom(4096)
        except OSError:
            return None
        return (time.perf_counter() - t0) * 1000


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--upstream", default="1.1.1.1")
    ap.add_argument("--port", type=int, default=15353)
    a = ap.parse_args()
    n = max(30, a.samples)
    names = (ALLOWED * ((n // len(ALLOWED)) + 1))[:n]

    from ogk_agent.core.policy import Policy
    from ogk_agent.dns.matcher import DomainMatcher
    from ogk_agent.dns.proxy import DnsProxy, DnsResolver
    from server.app.services.categories import load_categories
    from server.app.services.policy_service import DEFAULT_SETTINGS
    from server.app.services.safelist import SAFE_DOMAINS

    body = dict(DEFAULT_SETTINGS, version=1, rule_owner="Mẹ", safe_domains=list(SAFE_DOMAINS),
                domain_categories=load_categories())
    proxy = DnsProxy(DnsResolver(DomainMatcher(Policy(body)), [(a.upstream, 53)], 3.0), "127.0.0.1", a.port)
    proxy.start()
    rows = []
    try:
        uniq = list(dict.fromkeys(names))
        for i, name in enumerate(names):  # không agent
            ms = query((a.upstream, 53), name)
            rows.append({"case": "khong_agent", "i": i, "domain": name, "ms": ms})
        for i, name in enumerate(uniq):  # có agent, lần đầu (cache trống)
            rows.append({"case": "co_agent_cold", "i": i, "domain": name, "ms": query(("127.0.0.1", a.port), name)})
        for i, name in enumerate(names):  # có agent, đã có cache
            rows.append({"case": "co_agent_warm", "i": i, "domain": name, "ms": query(("127.0.0.1", a.port), name)})
        for i in range(n):  # bị chặn
            name = BLOCKED[i % len(BLOCKED)]
            rows.append({"case": "co_agent_blocked", "i": i, "domain": name, "ms": query(("127.0.0.1", a.port), name)})
    finally:
        proxy.stop()
    write_csv("dns_samples.csv", rows)
    table = []
    for case, label in [("khong_agent", f"Không agent (trực tiếp {a.upstream})"),
                        ("co_agent_cold", "Có agent — lần đầu (cache trống)"),
                        ("co_agent_warm", "Có agent — đã có trong cache"),
                        ("co_agent_blocked", "Có agent — tên miền bị chặn")]:
        vals = [r["ms"] for r in rows if r["case"] == case and r["ms"] is not None]
        lost = sum(1 for r in rows if r["case"] == case and r["ms"] is None)
        s = summarize(vals)
        table.append({"Trường hợp": label, "Số mẫu": s["n"], "Mất gói": lost, "TB (ms)": s["mean"],
                      "p50 (ms)": s["p50"], "p95 (ms)": s["p95"], "Max (ms)": s["max"]})
    write_summary("dns_summary.md", "M4 — Độ trễ phân giải DNS", table,
                  "Đo từ chính máy chạy agent; mạng gia đình/ký túc xá nên kết quả dao động theo thời điểm.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
