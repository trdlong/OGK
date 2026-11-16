"""Cấu hình Alembic: dùng chung metadata với mô hình SQLAlchemy của server."""
from __future__ import annotations

import os
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine

from server.app.db import Base
from server.app import models  # noqa: F401  (đăng ký bảng)

config = context.config
default_db = Path(__file__).resolve().parents[1] / "instance" / "ogk.db"
db_path = Path(config.attributes.get("db_path") or os.environ.get("OGK_DB_PATH") or default_db)
db_path.parent.mkdir(parents=True, exist_ok=True)
url = f"sqlite:///{db_path.as_posix()}"
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
