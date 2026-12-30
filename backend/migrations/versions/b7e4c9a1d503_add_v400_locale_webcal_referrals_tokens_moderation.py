"""add v4.0.0 locale, webcal, referrals, api tokens, blueprint reports, and room reactions

Revision ID: b7e4c9a1d503
Revises: a3c9e1f4b720
Create Date: 2026-12-30 04:20:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "b7e4c9a1d503"
down_revision = "a3c9e1f4b720"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("preferred_locale", sa.String(length=16), server_default="en", nullable=False)
        )
        batch_op.add_column(sa.Column("webcal_token", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("referral_code", sa.String(length=16), nullable=True))
        batch_op.add_column(sa.Column("referred_by_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_users_webcal_token", ["webcal_token"], unique=True)
        batch_op.create_index("ix_users_referral_code", ["referral_code"], unique=True)
        batch_op.create_index("ix_users_referred_by_id", ["referred_by_id"], unique=False)

    op.create_table(
        "api_tokens",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("token_prefix", sa.String(length=20), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_api_tokens_user_id", "api_tokens", ["user_id"], unique=False)
    op.create_index("ix_api_tokens_token_hash", "api_tokens", ["token_hash"], unique=True)

    op.create_table(
        "blueprint_reports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("template_id", sa.Integer(), nullable=False),
        sa.Column("reporter_id", sa.Integer(), nullable=True),
        sa.Column("reason", sa.String(length=240), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="open", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["template_id"], ["goal_templates.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_blueprint_reports_template_id", "blueprint_reports", ["template_id"], unique=False)
    op.create_index("ix_blueprint_reports_status", "blueprint_reports", ["status"], unique=False)

    op.create_table(
        "room_reactions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("room_slug", sa.String(length=60), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("display_name", sa.String(length=60), nullable=False),
        sa.Column("glyph", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_room_reactions_room_slug", "room_reactions", ["room_slug"], unique=False)
    op.create_index("ix_room_reactions_created_at", "room_reactions", ["created_at"], unique=False)


def downgrade():
    op.drop_index("ix_room_reactions_created_at", table_name="room_reactions")
    op.drop_index("ix_room_reactions_room_slug", table_name="room_reactions")
    op.drop_table("room_reactions")

    op.drop_index("ix_blueprint_reports_status", table_name="blueprint_reports")
    op.drop_index("ix_blueprint_reports_template_id", table_name="blueprint_reports")
    op.drop_table("blueprint_reports")

    op.drop_index("ix_api_tokens_token_hash", table_name="api_tokens")
    op.drop_index("ix_api_tokens_user_id", table_name="api_tokens")
    op.drop_table("api_tokens")

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_index("ix_users_referred_by_id")
        batch_op.drop_index("ix_users_referral_code")
        batch_op.drop_index("ix_users_webcal_token")
        batch_op.drop_column("referred_by_id")
        batch_op.drop_column("referral_code")
        batch_op.drop_column("webcal_token")
        batch_op.drop_column("preferred_locale")
