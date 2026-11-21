from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.db.models.base_mixin import UUIDMixin, TimestampMixin


class INDBRecipe(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "indb_recipes"

    recipe_code = Column(String(32), unique=True, nullable=False, index=True)
    recipe_name = Column(String(255), nullable=False, index=True)
    local_name = Column(String(255), nullable=True)
    primary_source = Column(String(64), nullable=False)  # asc_manual, bfp_manual, open_source_recipes
    serving_size = Column(Numeric(8, 2), nullable=True)
    serving_unit = Column(String(64), nullable=True)
    no_of_servings = Column(Numeric(8, 2), nullable=True)
    total_weight_g = Column(Numeric(10, 2), nullable=True)
    cooking_method = Column(String(128), nullable=True)
    recipe_link = Column(String(512), nullable=True)
    nutrients_per_100g = Column(JSONB, default=dict, nullable=False)
    nutrients_per_serving = Column(JSONB, default=dict, nullable=False)
    source_reference = Column(String(255), nullable=True)
    data_quality_status = Column(String(64), default="CALCULATED", nullable=False)

    ingredients = relationship("INDBRecipeIngredient", back_populates="recipe", cascade="all, delete-orphan")


class INDBRecipeIngredient(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "indb_recipe_ingredients"

    recipe_id = Column(UUID(as_uuid=True), ForeignKey("indb_recipes.id", ondelete="CASCADE"), nullable=False, index=True)
    recipe_code = Column(String(32), nullable=False, index=True)
    food_code = Column(String(32), nullable=False, index=True)
    food_name = Column(String(255), nullable=False)
    amount = Column(Numeric(10, 3), nullable=True)
    unit = Column(String(64), nullable=True)
    amount_org = Column(String(64), nullable=True)
    unit_org = Column(String(64), nullable=True)
    ingredient_name_org = Column(String(255), nullable=True)
    source_food_code = Column(String(32), nullable=True)

    recipe = relationship("INDBRecipe", back_populates="ingredients")


class NutrientRetentionFactor(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "nutrient_retention_factors"

    retention_code = Column(Integer, unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=False)
    food_group = Column(String(128), nullable=True)
    cooking_method = Column(String(128), nullable=True)
    factors = Column(JSONB, default=dict, nullable=False)
    source = Column(String(128), default="USDA Table of Nutrient Retention Factors Release 6", nullable=False)


class HouseholdUnitConversion(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "household_unit_conversions"

    food_item_or_measure = Column(String(255), nullable=False, index=True)
    standard_unit = Column(String(64), nullable=False)
    volume_ml = Column(Numeric(8, 2), nullable=True)
    weight_g = Column(Numeric(8, 2), nullable=True)
    remarks = Column(Text, nullable=True)
    source = Column(String(128), nullable=True)

