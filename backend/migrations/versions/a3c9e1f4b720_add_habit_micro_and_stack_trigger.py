"""add habit micro_version and stack_trigger columns

Revision ID: a3c9e1f4b720
Revises: f2b5c8d1e409
Create Date: 2026-12-29 08:55:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "a3c9e1f4b720"
down_revision = "f2b5c8d1e409"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("habits", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("micro_version", sa.String(length=160), server_default="", nullable=False)
        )
        batch_op.add_column(
            sa.Column("stack_trigger", sa.String(length=160), server_default="", nullable=False)
        )


def downgrade():
    with op.batch_alter_table("habits", schema=None) as batch_op:
        batch_op.drop_column("stack_trigger")
        batch_op.drop_column("micro_version")
