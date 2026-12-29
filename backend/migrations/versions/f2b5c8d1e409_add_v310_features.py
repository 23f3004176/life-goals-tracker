"""add v3.1.0 focus_presence, push_subscriptions, and creator blueprint columns

Revision ID: f2b5c8d1e409
Revises: e1a4b7c9d203
Create Date: 2026-12-29 08:10:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "f2b5c8d1e409"
down_revision = "e1a4b7c9d203"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("goal_templates", schema=None) as batch_op:
        batch_op.add_column(sa.Column("slug", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("author_id", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column("author_name", sa.String(length=120), server_default="Sankalp Curated", nullable=False)
        )
        batch_op.add_column(sa.Column("is_public", sa.Boolean(), server_default=sa.true(), nullable=False))
        batch_op.add_column(sa.Column("adopt_count", sa.Integer(), server_default="0", nullable=False))
        batch_op.create_index(batch_op.f("ix_goal_templates_slug"), ["slug"], unique=True)
        batch_op.create_foreign_key(
            "fk_goal_templates_author_id_users", "users", ["author_id"], ["id"], ondelete="SET NULL"
        )

    op.create_table(
        "focus_presence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("room_slug", sa.String(length=60), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("display_name", sa.String(length=80), nullable=False),
        sa.Column("pillar", sa.String(length=20), nullable=False),
        sa.Column("status_note", sa.String(length=100), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("room_slug", "user_id", name="uq_focus_room_user"),
    )
    with op.batch_alter_table("focus_presence", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_focus_presence_last_seen_at"), ["last_seen_at"], unique=False)
        batch_op.create_index(batch_op.f("ix_focus_presence_room_slug"), ["room_slug"], unique=False)
        batch_op.create_index(batch_op.f("ix_focus_presence_user_id"), ["user_id"], unique=False)

    op.create_table(
        "push_subscriptions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("endpoint", sa.String(length=500), nullable=False),
        sa.Column("p256dh", sa.String(length=256), nullable=False),
        sa.Column("auth", sa.String(length=128), nullable=False),
        sa.Column("user_agent", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("endpoint"),
    )
    with op.batch_alter_table("push_subscriptions", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_push_subscriptions_user_id"), ["user_id"], unique=False)


def downgrade():
    with op.batch_alter_table("push_subscriptions", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_push_subscriptions_user_id"))
    op.drop_table("push_subscriptions")

    with op.batch_alter_table("focus_presence", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_focus_presence_user_id"))
        batch_op.drop_index(batch_op.f("ix_focus_presence_room_slug"))
        batch_op.drop_index(batch_op.f("ix_focus_presence_last_seen_at"))
    op.drop_table("focus_presence")

    with op.batch_alter_table("goal_templates", schema=None) as batch_op:
        batch_op.drop_constraint("fk_goal_templates_author_id_users", type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_goal_templates_slug"))
        batch_op.drop_column("adopt_count")
        batch_op.drop_column("is_public")
        batch_op.drop_column("author_name")
        batch_op.drop_column("author_id")
        batch_op.drop_column("slug")
