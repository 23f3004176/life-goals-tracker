"""add challenges, sangha circles, and telegram link columns

Revision ID: e1a4b7c9d203
Revises: d7f31c8b9e12
Create Date: 2026-12-28 16:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "e1a4b7c9d203"
down_revision = "d7f31c8b9e12"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("telegram_chat_id", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("telegram_link_code", sa.String(length=32), nullable=True))
        batch_op.create_unique_constraint("uq_users_telegram_chat_id", ["telegram_chat_id"])
        batch_op.create_unique_constraint("uq_users_telegram_link_code", ["telegram_link_code"])

    op.create_table(
        "challenges",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("devanagari", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("pillar", sa.String(length=20), nullable=False),
        sa.Column("duration_days", sa.Integer(), nullable=False),
        sa.Column("daily_ritual_title", sa.String(length=160), nullable=False),
        sa.Column("featured", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    with op.batch_alter_table("challenges", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_challenges_slug"), ["slug"], unique=True)

    op.create_table(
        "challenge_participants",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("habit_id", sa.Integer(), nullable=True),
        sa.Column("start_date", sa.String(length=20), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("challenge_id", "user_id", name="uq_challenge_user"),
    )
    with op.batch_alter_table("challenge_participants", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_challenge_participants_challenge_id"), ["challenge_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_challenge_participants_user_id"), ["user_id"], unique=False)

    op.create_table(
        "sangha_circles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("invite_code", sa.String(length=16), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("invite_code"),
    )
    with op.batch_alter_table("sangha_circles", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_sangha_circles_invite_code"), ["invite_code"], unique=True)

    op.create_table(
        "sangha_members",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("circle_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["circle_id"], ["sangha_circles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("circle_id", "user_id", name="uq_sangha_circle_user"),
    )
    with op.batch_alter_table("sangha_members", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_sangha_members_circle_id"), ["circle_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_sangha_members_user_id"), ["user_id"], unique=False)


def downgrade():
    with op.batch_alter_table("sangha_members", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_sangha_members_user_id"))
        batch_op.drop_index(batch_op.f("ix_sangha_members_circle_id"))
    op.drop_table("sangha_members")

    with op.batch_alter_table("sangha_circles", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_sangha_circles_invite_code"))
    op.drop_table("sangha_circles")

    with op.batch_alter_table("challenge_participants", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_challenge_participants_user_id"))
        batch_op.drop_index(batch_op.f("ix_challenge_participants_challenge_id"))
    op.drop_table("challenge_participants")

    with op.batch_alter_table("challenges", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_challenges_slug"))
    op.drop_table("challenges")

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_constraint("uq_users_telegram_link_code", type_="unique")
        batch_op.drop_constraint("uq_users_telegram_chat_id", type_="unique")
        batch_op.drop_column("telegram_link_code")
        batch_op.drop_column("telegram_chat_id")
