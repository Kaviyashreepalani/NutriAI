"""Add INDB recipes, nutrient retention factors, household units, clinical bioavailability, food fortification, and validation protocol tables

Revision ID: 002_indb_ref
Revises: 001_initial_schema
Create Date: 2026-11-16 15:40:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '002_indb_ref'
down_revision: Union[str, None] = '001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _create_table_if_missing(name, *args, **kwargs):
    # Migration 001 builds tables from the current models, so on a fresh database these
    # tables already exist; only create them on databases that predate them.
    if not sa.inspect(op.get_bind()).has_table(name):
        op.create_table(name, *args, **kwargs)


def upgrade() -> None:
    # 1. Update nutrient_source_enum if needed
    conn = op.get_bind()
    for val in ['INDB_2024', 'UK_FCT', 'USDA_SR', 'NIN_2024']:
        try:
            op.execute(sa.text(f"ALTER TYPE nutrient_source_enum ADD VALUE IF NOT EXISTS '{val}';"))
        except Exception:
            pass

    # 2. Add columns to ingredients
    insp = sa.inspect(conn)
    existing_cols = {c["name"] for c in insp.get_columns("ingredients")}
    new_cols = [
        sa.Column("food_code", sa.String(32), nullable=True),
        sa.Column("scientific_name", sa.String(255), nullable=True),
        sa.Column("food_group", sa.String(128), nullable=True),
        sa.Column("source_db", sa.String(64), server_default="IFCT_2017", nullable=False),
        sa.Column("data_quality_status", sa.String(64), server_default="PENDING_EXPERT_REVIEW", nullable=False),
        sa.Column("retention_factor_id", sa.Integer(), nullable=True),
    ]
    for col in new_cols:
        if col.name not in existing_cols:
            op.add_column("ingredients", col)
    op.execute("CREATE INDEX IF NOT EXISTS ix_ingredients_food_code ON ingredients (food_code)")

    # 3. Create indb_recipes table
    _create_table_if_missing(
        "indb_recipes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("recipe_code", sa.String(32), unique=True, nullable=False, index=True),
        sa.Column("recipe_name", sa.String(255), nullable=False, index=True),
        sa.Column("local_name", sa.String(255), nullable=True),
        sa.Column("primary_source", sa.String(64), nullable=False),
        sa.Column("serving_size", sa.Numeric(8, 2), nullable=True),
        sa.Column("serving_unit", sa.String(64), nullable=True),
        sa.Column("no_of_servings", sa.Numeric(8, 2), nullable=True),
        sa.Column("total_weight_g", sa.Numeric(10, 2), nullable=True),
        sa.Column("cooking_method", sa.String(128), nullable=True),
        sa.Column("recipe_link", sa.String(512), nullable=True),
        sa.Column("nutrients_per_100g", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("nutrients_per_serving", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("source_reference", sa.String(255), nullable=True),
        sa.Column("data_quality_status", sa.String(64), server_default="CALCULATED", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # 4. Create indb_recipe_ingredients table
    _create_table_if_missing(
        "indb_recipe_ingredients",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("recipe_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("indb_recipes.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("recipe_code", sa.String(32), nullable=False, index=True),
        sa.Column("food_code", sa.String(32), nullable=False, index=True),
        sa.Column("food_name", sa.String(255), nullable=False),
        sa.Column("amount", sa.Numeric(10, 3), nullable=True),
        sa.Column("unit", sa.String(64), nullable=True),
        sa.Column("amount_org", sa.String(64), nullable=True),
        sa.Column("unit_org", sa.String(64), nullable=True),
        sa.Column("ingredient_name_org", sa.String(255), nullable=True),
        sa.Column("source_food_code", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # 5. Create nutrient_retention_factors table
    _create_table_if_missing(
        "nutrient_retention_factors",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("retention_code", sa.Integer(), unique=True, nullable=False, index=True),
        sa.Column("description", sa.String(255), nullable=False),
        sa.Column("food_group", sa.String(128), nullable=True),
        sa.Column("cooking_method", sa.String(128), nullable=True),
        sa.Column("factors", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("source", sa.String(128), server_default="USDA Table of Nutrient Retention Factors Release 6", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # 6. Create household_unit_conversions table
    _create_table_if_missing(
        "household_unit_conversions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("food_item_or_measure", sa.String(255), nullable=False, index=True),
        sa.Column("standard_unit", sa.String(64), nullable=False),
        sa.Column("volume_ml", sa.Numeric(8, 2), nullable=True),
        sa.Column("weight_g", sa.Numeric(8, 2), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("source", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # 7. Create bioavailability_studies table
    _create_table_if_missing(
        "bioavailability_studies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("study_title", sa.String(255), nullable=False),
        sa.Column("authors", sa.String(255), nullable=False),
        sa.Column("publication_year", sa.Integer(), nullable=False),
        sa.Column("journal_or_publisher", sa.String(255), nullable=False),
        sa.Column("doi_or_url", sa.String(255), nullable=True),
        sa.Column("evidence_type", sa.String(64), nullable=False),
        sa.Column("study_population", sa.String(128), nullable=False),
        sa.Column("nutrient_studied", sa.String(64), nullable=False),
        sa.Column("enhancer_or_inhibitor", sa.String(32), nullable=False),
        sa.Column("reported_absorption_range", sa.String(64), nullable=False),
        sa.Column("key_findings", sa.Text(), nullable=False),
        sa.Column("methodological_limitations", sa.Text(), nullable=False),
        sa.Column("data_quality_status", sa.String(64), server_default="VERIFIED_PRIMARY", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # 8. Create food_fortification_standards table
    _create_table_if_missing(
        "food_fortification_standards",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("food_vehicle", sa.String(64), nullable=False, index=True),
        sa.Column("regulation_reference", sa.String(128), nullable=False),
        sa.Column("nutrient", sa.String(64), nullable=False, index=True),
        sa.Column("fortificant_compound", sa.String(128), nullable=False),
        sa.Column("minimum_level", sa.Numeric(10, 2), nullable=False),
        sa.Column("maximum_level", sa.Numeric(10, 2), nullable=False),
        sa.Column("unit", sa.String(32), nullable=False),
        sa.Column("status", sa.String(64), server_default="MANDATORY_OR_VOLUNTARY_GAZETTE", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # 9. Create validation_protocols table
    _create_table_if_missing(
        "validation_protocols",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("test_type", sa.String(64), nullable=False, index=True),
        sa.Column("formulation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("product_formulations.id", ondelete="CASCADE"), nullable=True),
        sa.Column("sample_batch_id", sa.String(64), nullable=True),
        sa.Column("testing_facility", sa.String(255), nullable=True),
        sa.Column("test_date", sa.Date(), nullable=True),
        sa.Column("protocol_standard", sa.String(128), nullable=False),
        sa.Column("parameters_tested", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("hedonic_scale_scores", postgresql.JSONB(), nullable=True),
        sa.Column("shelf_life_days_accelerated", sa.Integer(), nullable=True),
        sa.Column("water_activity_aw", sa.Numeric(4, 3), nullable=True),
        sa.Column("approval_status", sa.String(64), server_default="PENDING_LAB_SUBMISSION", nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("validation_protocols")
    op.drop_table("food_fortification_standards")
    op.drop_table("bioavailability_studies")
    op.drop_table("household_unit_conversions")
    op.drop_table("nutrient_retention_factors")
    op.drop_table("indb_recipe_ingredients")
    op.drop_table("indb_recipes")

    with op.batch_alter_table("ingredients") as batch_op:
        batch_op.drop_index("ix_ingredients_food_code")
        batch_op.drop_column("retention_factor_id")
        batch_op.drop_column("data_quality_status")
        batch_op.drop_column("source_db")
        batch_op.drop_column("food_group")
        batch_op.drop_column("scientific_name")
        batch_op.drop_column("food_code")

