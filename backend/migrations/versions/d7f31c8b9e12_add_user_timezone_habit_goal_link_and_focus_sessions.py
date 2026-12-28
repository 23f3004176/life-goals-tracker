"""add user timezone, habit goal link, and focus_sessions table

Revision ID: d7f31c8b9e12
Revises: c4e91f2a7b30
Create Date: 2026-12-28 15:40:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "d7f31c8b9e12"
down_revision = "c4e91f2a7b30"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "timezone",
                sa.String(length=64),
                server_default="Asia/Kolkata",
                nullable=False,
            )
        )

    with op.batch_alter_table("habits", schema=None) as batch_op:
        batch_op.add_column(sa.Column("goal_id", sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f("ix_habits_goal_id"), ["goal_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_habits_goal_id_goals",
            "goals",
            ["goal_id"],
            ["id"],
            ondelete="SET NULL",
        )

    op.create_table(
        "focus_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("goal_id", sa.Integer(), nullable=True),
        sa.Column("habit_id", sa.Integer(), nullable=True),
        sa.Column("label", sa.String(length=180), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("session_date", sa.String(length=20), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["goal_id"], ["goals.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("focus_sessions", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_focus_sessions_user_id"), ["user_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_focus_sessions_session_date"), ["session_date"], unique=False)
        batch_op.create_index(batch_op.f("ix_focus_sessions_completed_at"), ["completed_at"], unique=False)


def downgrade():
    with op.batch_alter_table("focus_sessions", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_focus_sessions_completed_at"))
        batch_op.drop_index(batch_op.f("ix_focus_sessions_session_date"))
        batch_op.drop_index(batch_op.f("ix_focus_sessions_user_id"))
    op.drop_table("focus_sessions")

    with op.batch_alter_table("habits", schema=None) as batch_op:
        batch_op.drop_constraint("fk_habits_goal_id_goals", type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_habits_goal_id"))
        batch_op.drop_column("goal_id")

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("timezone")
