"""Đợi OGK-Server sẵn sàng (dùng trong run_demo.bat). Thoát 0 khi /api/v1/health trả 200."""
from __future__ import annotations

import ssl
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(url: str = "https://localhost:8443/api/v1/health", timeout: float = 60) -> int:
    ctx = ssl.create_default_context(cafile=str(ROOT / "certs" / "ca.crt"))
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, context=ctx, timeout=3) as r:
                if r.status == 200:
                    print("Server da san sang.")
                    return 0
        except Exception:
            pass
        time.sleep(1)
    print("Server chua san sang sau", timeout, "giay. Xem cua so 'OGK Server' de biet loi.")
    return 1


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:2])))
