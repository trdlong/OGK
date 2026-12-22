"""Thêm cột children.avatar_image: ảnh đại diện phụ huynh tự tải lên, lưu mã hóa AES-GCM (F4.1, F5.5).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-22 19:40:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('children', schema=None) as batch_op:
        batch_op.add_column(sa.Column('avatar_image', sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('children', schema=None) as batch_op:
        batch_op.drop_column('avatar_image')
