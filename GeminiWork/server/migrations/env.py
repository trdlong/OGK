from __future__ import annotations

from alembic import context
from sqlalchemy import create_engine

from guardcore.database import ORMBase
from guardcore import schema_models  # noqa: F401

target_metadata = ORMBase.metadata


def run_migrations_online() -> None:
    url = context.config.get_main_option("sqlalchemy.url")
    engine = create_engine(url)
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations_online()
