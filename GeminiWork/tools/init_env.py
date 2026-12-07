"""Idempotently initialize GeminiWork/.env with a cryptographically secure 32-byte AES-256-GCM key."""
from __future__ import annotations

import argparse
import base64
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"


def ensure_env(force: bool = False) -> Path:
    if ENV_PATH.exists() and not force:
        text = ENV_PATH.read_text(encoding="utf-8")
        if "OGK_MASTER_KEY=" in text and len(text.split("OGK_MASTER_KEY=", 1)[1].splitlines()[0].strip()) >= 32:
            print(f"[init_env] Existing .env is valid: {ENV_PATH}")
            return ENV_PATH

    key = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii")
    content = (
        "# OpenGuard Kids Studio v3 — Environment Configuration (auto-generated, DO NOT COMMIT)\n"
        f"OGK_MASTER_KEY={key}\n"
        "OGK_HOST=127.0.0.1\n"
        "OGK_PORT=8443\n"
        "OGK_COOKIE_SECURE=1\n"
        "OGK_RETENTION_DAYS=90\n"
        "OGK_TZ_OFFSET_MIN=420\n"
    )
    ENV_PATH.write_text(content, encoding="utf-8")
    print(f"[init_env] Generated fresh .env with 256-bit OGK_MASTER_KEY at {ENV_PATH}")
    return ENV_PATH


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="Overwrite existing .env")
    args = ap.parse_args()
    ensure_env(force=args.force)


if __name__ == "__main__":
    main()
