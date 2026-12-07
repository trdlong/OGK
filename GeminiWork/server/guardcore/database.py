"""SQLite WAL + SQLAlchemy 2.0 engine & session management."""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class ORMBase(DeclarativeBase):
    pass


class DatabaseManager:
    def __init__(self, db_file: Path):
        self.db_file = db_file
        db_file.parent.mkdir(parents=True, exist_ok=True)
        self.engine: Engine = create_engine(
            f"sqlite:///{db_file.as_posix()}",
            connect_args={"check_same_thread": False, "timeout": 15},
        )
        event.listen(self.engine, "connect", self._apply_pragmas)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)

    @staticmethod
    def _apply_pragmas(dbapi_conn, _record) -> None:
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA busy_timeout=5000")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    def create_schema(self) -> None:
        from . import schema_models  # noqa: F401

        ORMBase.metadata.create_all(self.engine)

    def session(self) -> Session:
        return self.session_factory()

    def dispose(self) -> None:
        self.engine.dispose()


_active_db: DatabaseManager | None = None


def bind_database(db_file: Path) -> DatabaseManager:
    global _active_db
    if _active_db is not None:
        _active_db.dispose()
    _active_db = DatabaseManager(db_file)
    _active_db.create_schema()
    return _active_db


def get_database() -> DatabaseManager:
    if _active_db is None:
        raise RuntimeError("Database not initialized.")
    return _active_db


def db_dependency() -> Iterator[Session]:
    db = get_database().session()
    try:
        yield db
    finally:
        db.close()
