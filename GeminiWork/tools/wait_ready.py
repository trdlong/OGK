"""Wait until GuardCore HTTPS server responds 200 OK on /api/v2/health."""
from __future__ import annotations

import argparse
import ssl
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def wait_for_health(url: str, timeout: float = 25.0) -> bool:
    ca_file = ROOT / "certs" / "lab_ca.crt"
    ctx = ssl.create_default_context()
    if ca_file.exists():
        ctx.load_verify_locations(cafile=str(ca_file))
    else:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, context=ctx, timeout=2.5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.4)
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="https://127.0.0.1:8443/api/v2/health")
    ap.add_argument("--timeout", type=float, default=25.0)
    args = ap.parse_args()
    if wait_for_health(args.url, args.timeout):
        print(f"[wait_ready] Server healthy at {args.url}")
        sys.exit(0)
    print(f"[wait_ready] Timeout waiting for {args.url}")
    sys.exit(1)


if __name__ == "__main__":
    main()
