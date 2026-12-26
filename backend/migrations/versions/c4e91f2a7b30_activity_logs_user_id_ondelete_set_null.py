"""enforce ondelete SET NULL on activity_logs.user_id

Revision ID: c4e91f2a7b30
Revises: 28a621df0a76
Create Date: 2026-12-26 06:45:00.000000

"""
from alembic import context, op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "c4e91f2a7b30"
down_revision = "28a621df0a76"
branch_labels = None
depends_on = None

FK_NAME = "fk_activity_logs_user_id_users"


def _find_user_fk_name(bind):
    if context.is_offline_mode():
        return None
    inspector = sa.inspect(bind)
    for fk in inspector.get_foreign_keys("activity_logs"):
        if fk.get("constrained_columns") == ["user_id"] and fk.get("referred_table") == "users":
            return fk.get("name")
    return None


def upgrade():
    bind = op.get_bind()
    existing_name = _find_user_fk_name(bind)
    if bind.dialect.name == "sqlite":
        # SQLite needs table recreation with a naming convention to replace an unnamed FK
        with op.batch_alter_table(
            "activity_logs",
            naming_convention={"fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"},
        ) as batch_op:
            batch_op.drop_constraint(existing_name or FK_NAME, type_="foreignkey")
            batch_op.create_foreign_key(
                FK_NAME,
                "users",
                ["user_id"],
                ["id"],
                ondelete="SET NULL",
            )
    else:
        if existing_name:
            op.drop_constraint(existing_name, "activity_logs", type_="foreignkey")
        op.create_foreign_key(
            FK_NAME,
            "activity_logs",
            "users",
            ["user_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade():
    bind = op.get_bind()
    existing_name = _find_user_fk_name(bind)
    if bind.dialect.name == "sqlite":
        with op.batch_alter_table(
            "activity_logs",
            naming_convention={"fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"},
        ) as batch_op:
            batch_op.drop_constraint(existing_name or FK_NAME, type_="foreignkey")
            batch_op.create_foreign_key(
                FK_NAME,
                "users",
                ["user_id"],
                ["id"],
            )
    else:
        if existing_name:
            op.drop_constraint(existing_name, "activity_logs", type_="foreignkey")
        op.create_foreign_key(
            FK_NAME,
            "activity_logs",
            "users",
            ["user_id"],
            ["id"],
        )
