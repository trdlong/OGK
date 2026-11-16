"""Chạy migration Alembic lên phiên bản mới nhất (gọi từ setup.bat và khi server khởi động).

Chạy: python -m server.migrate
"""
from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config

SERVER_DIR = Path(__file__).resolve().parent


def upgrade(db_path: Path | None = None) -> None:
    cfg = Config(str(SERVER_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(SERVER_DIR / "alembic"))
    if db_path is not None:
        cfg.attributes["db_path"] = str(db_path)
    command.upgrade(cfg, "head")


if __name__ == "__main__":
    from server.app.config import get_settings

    upgrade(get_settings().db_path)
    print("Migration xong.")
