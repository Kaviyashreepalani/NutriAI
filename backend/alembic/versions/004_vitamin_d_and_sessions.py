"""Vitamin D designs, and password_changed_at so old sessions end when the password changes

Revision ID: 004_vitamin_d_sessions
Revises: 003_auth_owned_formulations
Create Date: 2026-12-24 10:00:00.000000

Idempotent, because 001 builds a fresh database from the current models.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "004_vitamin_d_sessions"
down_revision: Union[str, None] = "003_auth_owned_formulations"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if "password_changed_at" not in {c["name"] for c in insp.get_columns("users")}:
        op.add_column("users", sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=True))
    if not insp.has_table("vitamin_d_designs"):
        op.create_table(
            "vitamin_d_designs",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("format_slug", sa.String(32), nullable=False),
            sa.Column("dose_iu", sa.Integer(), nullable=False),
            sa.Column("request", postgresql.JSONB(), nullable=False),
            sa.Column("result", postgresql.JSONB(), nullable=False),
            sa.Column("rule_version", sa.String(64), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_vitamin_d_designs_user_id", "vitamin_d_designs", ["user_id"])
    op.execute("ALTER TABLE vitamin_d_designs ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("vitamin_d_designs")
    op.drop_column("users", "password_changed_at")
