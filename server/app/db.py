"""Kết nối SQLite qua SQLAlchemy, bật chế độ WAL và khóa ngoại.

WAL (Write-Ahead Logging) cho phép nhiều luồng đọc trong khi một luồng ghi — phù hợp khi
nhiều agent gửi heartbeat cùng lúc với dashboard đang đọc báo cáo.
"""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Lớp gốc cho mọi mô hình SQLAlchemy."""


_engine: Engine | None = None
_SessionLocal: sessionmaker | None = None


def _sqlite_pragmas(dbapi_conn, _record) -> None:
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL")
    cur.execute("PRAGMA foreign_keys=ON")
    cur.execute("PRAGMA busy_timeout=5000")
    cur.close()


def init_engine(db_path: Path) -> Engine:
    """Khởi tạo engine (gọi một lần lúc server khởi động hoặc trong test)."""
    global _engine, _SessionLocal
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False, "timeout": 15},
    )
    event.listen(_engine, "connect", _sqlite_pragmas)
    _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def get_engine() -> Engine:
    assert _engine is not None, "Chưa gọi init_engine()"
    return _engine


def new_session() -> Session:
    """Mở một phiên DB mới (dùng ngoài FastAPI, ví dụ trong job nền hoặc WebSocket)."""
    assert _SessionLocal is not None, "Chưa gọi init_engine()"
    return _SessionLocal()


def get_db() -> Iterator[Session]:
    """Dependency của FastAPI: mỗi request một phiên DB, tự đóng khi xong."""
    db = new_session()
    try:
        yield db
    finally:
        db.close()


def create_all() -> None:
    """Tạo bảng theo mô hình (Alembic dùng cho nâng cấp; lần đầu dùng hàm này cho nhanh)."""
    from . import models  # noqa: F401  (đăng ký mô hình)

    Base.metadata.create_all(get_engine())
