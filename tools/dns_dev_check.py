r"""Kiểm tra DNS proxy chế độ dev với DNS thượng nguồn THẬT (cần Internet) — nghiệm thu GĐ5 (F2.3, F2.5, F2.6).

Chạy proxy ở 127.0.0.1:15353 với chính sách mặc định 6–11 tuổi rồi truy vấn bằng `dnslib.client`.
Lý do không dùng `nslookup -port=…`: trên máy phát triển (Windows 11), `nslookup` của Windows KHÔNG gửi
gói nào tới cổng khác 53 (đã bắt gói bằng socket nghe thử). Ở chế độ service (cổng 53) dùng nslookup bình thường.

Chạy: .venv\Scripts\python tools\dns_dev_check.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "agent"))

from ogk_agent.core.policy import Policy  # noqa: E402
from ogk_agent.dns.matcher import DomainMatcher  # noqa: E402
from ogk_agent.dns.proxy import DnsProxy, DnsResolver  # noqa: E402
from server.app.services.categories import load_categories  # noqa: E402
from server.app.services.policy_service import DEFAULT_SETTINGS  # noqa: E402
from server.app.services.safelist import SAFE_DOMAINS  # noqa: E402

NAMES = ["www.facebook.com", "olm.vn", "www.google.com", "forcesafesearch.google.com", "www.youtube.com",
         "restrict.youtube.com", "use-application-dns.net", "dns.google"]


def main(port: int = 15353) -> None:
    body = dict(DEFAULT_SETTINGS, version=1, rule_owner="Mẹ", safe_domains=list(SAFE_DOMAINS),
                domain_categories=load_categories())
    proxy = DnsProxy(DnsResolver(DomainMatcher(Policy(body)), [("1.1.1.1", 53), ("8.8.8.8", 53)]), "127.0.0.1", port)
    proxy.start()
    try:
        for name in NAMES:
            r = subprocess.run([sys.executable, "-m", "dnslib.client", "--server", f"127.0.0.1:{port}", "--short",
                                "--noretry", name], capture_output=True, text=True, timeout=20)
            answer = " ".join(r.stdout.split()) or "(NXDOMAIN/rỗng)"
            print(f"{name:28s} -> {answer}")
    finally:
        proxy.stop()


if __name__ == "__main__":
    main()
