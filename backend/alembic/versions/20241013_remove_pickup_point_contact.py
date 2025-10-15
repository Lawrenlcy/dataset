"""Remove contact field from pickup_points

Revision ID: 20241013_0001
Revises: 20241011_0001
Create Date: 2025-10-13 22:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20241013_0001"
down_revision = "20241011_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # SQLite不支持直接删除列，需要重建表
    with op.batch_alter_table('pickup_points', schema=None) as batch_op:
        batch_op.drop_column('contact')


def downgrade() -> None:
    # 恢复contact字段
    with op.batch_alter_table('pickup_points', schema=None) as batch_op:
        batch_op.add_column(sa.Column('contact', sa.String(length=30), nullable=True))
