"""Sinh tệp .env với khóa dữ liệu ngẫu nhiên OGK_DATA_KEY (F5.5).

Khóa KHÔNG hardcode trong mã: mỗi máy cài có khóa riêng, nằm trong .env (đã .gitignore).
Chạy lại nhiều lần không ghi đè khóa cũ (nếu ghi đè, dữ liệu đã mã hóa sẽ không đọc được nữa).
"""
from __future__ import annotations

import base64
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def ensure_env(path: Path = ROOT / ".env") -> None:
    """Tạo .env nếu chưa có; chỉ bổ sung các biến còn thiếu."""
    existing: dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                existing[k.strip()] = v.strip()
    defaults = {
        "OGK_DATA_KEY": base64.b64encode(secrets.token_bytes(32)).decode(),
        "OGK_HOST": "0.0.0.0",
        "OGK_PORT": "8443",
        "OGK_RETENTION_DAYS": "90",
    }
    missing = {k: v for k, v in defaults.items() if k not in existing}
    if not missing and path.exists():
        print(".env da day du, giu nguyen")
        return
    existing.update(missing)
    body = "# Tu sinh boi tools/gen_env.py - KHONG commit tep nay\n"
    body += "".join(f"{k}={v}\n" for k, v in existing.items())
    path.write_text(body, encoding="utf-8")
    print(f"Da cap nhat {path}")


if __name__ == "__main__":
    ensure_env()
