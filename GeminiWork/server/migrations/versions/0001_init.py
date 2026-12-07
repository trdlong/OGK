"""Initial schema creation for guardcore v3."""
from alembic import op
from guardcore.database import ORMBase
from guardcore import schema_models  # noqa: F401

revision = "0001_init"
down_revision = None


def upgrade() -> None:
    ORMBase.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    ORMBase.metadata.drop_all(bind=op.get_bind())
