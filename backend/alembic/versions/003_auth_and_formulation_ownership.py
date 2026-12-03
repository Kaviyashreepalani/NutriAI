"""Password auth columns, user-owned formulations, bioavailability and validation snapshots

Revision ID: 003_auth_owned_formulations
Revises: 002_indb_ref
Create Date: 2026-12-03 13:00:00.000000

Idempotent: safe on databases created by 001 (which builds tables from the current models)
and on older databases that are missing these columns.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "003_auth_owned_formulations"
down_revision: Union[str, None] = "002_indb_ref"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _add_missing(table: str, columns: list) -> None:
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}
    for col in columns:
        if col.name not in existing:
            op.add_column(table, col)


def upgrade() -> None:
    _add_missing(
        "users",
        [
            sa.Column("password_hash", sa.String(255), nullable=True),
            sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        ],
    )
    _add_missing(
        "product_formulations",
        [
            sa.Column("owner_user_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("is_catalog", sa.Boolean(), server_default=sa.false(), nullable=False),
            sa.Column("product_name", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
            sa.Column("strategy", sa.String(32), nullable=True),
            sa.Column("bioavailability", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
            sa.Column("validation_report", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        ],
    )
    op.execute(
        "DO $$ BEGIN "
        "IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_product_formulations_owner') THEN "
        "ALTER TABLE product_formulations ADD CONSTRAINT fk_product_formulations_owner "
        "FOREIGN KEY (owner_user_id) REFERENCES users(id) ON DELETE CASCADE; "
        "END IF; END $$;"
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_product_formulations_owner_user_id ON product_formulations (owner_user_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_product_formulations_is_catalog ON product_formulations (is_catalog)")

    # Old demo build stored placeholder formulations (fixed sesame bar) with no owner: mark them as catalog
    # items only if they were never part of a recommendation, so nothing a user already has disappears.
    op.execute(
        "UPDATE product_formulations pf SET is_catalog = true "
        "WHERE pf.owner_user_id IS NULL AND NOT EXISTS "
        "(SELECT 1 FROM generated_recommendations gr WHERE gr.formulation_id = pf.id) "
        "AND pf.formulation_code LIKE 'CAT-%'"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE product_formulations DROP CONSTRAINT IF EXISTS fk_product_formulations_owner")
    for col in ("validation_report", "bioavailability", "strategy", "product_name", "is_catalog", "owner_user_id"):
        op.execute(f"ALTER TABLE product_formulations DROP COLUMN IF EXISTS {col}")
    for col in ("last_login_at", "password_hash"):
        op.execute(f"ALTER TABLE users DROP COLUMN IF EXISTS {col}")
