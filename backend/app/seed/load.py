"""Idempotent seed / upgrade of reference data. Safe to run on every start.

Run with:  python -m app.seed.load
"""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import selectinload

import app.db.models as models
from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SyncSessionLocal
from app.seed.data.education import EDUCATION_MODULES_SEED
from app.seed.data.ifct import UNITS as UNIT_BY_NUTRIENT
from app.seed.data.ingredients import INGREDIENTS_SEED
from app.seed.data.rules import PRODUCT_CATEGORIES_SEED
from app.seed.data.statistics import STATISTICS_SEED
from app.services.assessment.evaluator import evaluate
from app.services.assessment.reference import RULE_VERSION
from app.services.formulation.pipeline import run_pipeline
from app.services.formulation.repository import build_formulation_rows, load_ingredients_sync
from app.services.ocr.normalizer import PARAMETER_DEFINITIONS

def _years_ago(years: int) -> date:
    t = date.today()
    return date(t.year - years, 6, 15) if (t.month, t.day) >= (6, 15) else date(t.year - years - 1, 6, 15)


DEMO_USERS = [
    {"email": "ananya.demo@nutriai.app", "full_name": "Ananya (demo, 15 y)", "dob": lambda: _years_ago(15), "role": "user",
     "diet": "vegetarian", "allergens": ["peanut"], "guardian": True, "height": 152.0, "weight": 42.0},
    {"email": "kavita.demo@nutriai.app", "full_name": "Kavita (demo, 28 y)", "dob": lambda: _years_ago(28), "role": "user",
     "diet": "vegan", "allergens": [], "guardian": False, "height": 160.0, "weight": 52.0},
    {"email": "sunita.demo@nutriai.app", "full_name": "Sunita (demo, 42 y)", "dob": lambda: _years_ago(42), "role": "user",
     "diet": "eggetarian", "allergens": ["sesame"], "guardian": False, "height": 155.0, "weight": 60.0},
    {"email": "admin@nutriai.app", "full_name": "NutriAI Admin", "dob": lambda: _years_ago(35), "role": "admin",
     "diet": "vegetarian", "allergens": [], "guardian": False, "height": 165.0, "weight": 62.0},
]


def seed_lab_parameters(db):
    existing = {p.code for p in db.execute(select(models.LabParameter)).scalars()}
    for code, meta in PARAMETER_DEFINITIONS.items():
        if code not in existing:
            db.add(models.LabParameter(code=code, display_name={"en": code}, canonical_unit=meta["canonical_unit"],
                                       allowed_units=meta["allowed_units"], plausible_min=meta["plausible_min"],
                                       plausible_max=meta["plausible_max"], aliases=meta["aliases"]))
    db.commit()


def seed_rule_set(db):
    if not db.execute(select(models.AssessmentRuleSet).where(models.AssessmentRuleSet.version == RULE_VERSION)).scalar_one_or_none():
        db.add(models.AssessmentRuleSet(version=RULE_VERSION, rules={"engine": "app.services.assessment.evaluator", "version": RULE_VERSION},
                                        status="draft"))
        db.commit()


def seed_categories(db):
    for cat in PRODUCT_CATEGORIES_SEED:
        row = db.execute(select(models.ProductCategory).where(models.ProductCategory.slug == cat["slug"])).scalar_one_or_none()
        if row is None:
            db.add(models.ProductCategory(slug=cat["slug"], name=cat["name"], description=cat["description"], format_template=cat["format_template"]))
        else:
            row.name, row.description, row.format_template = cat["name"], cat["description"], cat["format_template"]
    db.commit()


def seed_ingredients(db):
    """Creates or refreshes ingredients. Nutrients always follow the sourced tables; prices, limits and status
    that staff have edited (version > 1) are left alone."""
    for data in INGREDIENTS_SEED:
        ing = db.execute(select(models.Ingredient).options(selectinload(models.Ingredient.nutrients))
                         .where(models.Ingredient.name == data["name"])).scalar_one_or_none()
        if ing is None:
            ing = models.Ingredient(name=data["name"], category=data["category"], diet_class=data["diet_class"],
                                    cost_per_kg_inr=data["cost_per_kg_inr"], cost_as_of=date.today(), version=1)
            db.add(ing)
        if (ing.version or 1) == 1:
            ing.local_names, ing.allergens = data["local_names"], data["allergens"]
            ing.availability = data.get("availability", "high")
            ing.processing_notes = data.get("processing_notes", "")
            ing.min_inclusion_pct, ing.max_inclusion_pct = data.get("min_inclusion_pct", 0.0), data.get("max_inclusion_pct", 100.0)
            ing.data_status = data["data_status"]
        ing.food_code, ing.scientific_name, ing.food_group = data["food_code"], data["scientific_name"], data["food_group"]
        ing.source_db = "IFCT_2017" if data["source"] == "IFCT_2017" else data["source"]
        db.flush()
        rows = {(n.nutrient_code, n.source): n for n in ing.nutrients}
        for code, amount in data["nutrients"].items():
            placeholder = rows.get((code, "PLACEHOLDER_DEMO"))
            row = rows.get((code, data["source"])) or placeholder
            if row is None:
                row = models.IngredientNutrient(ingredient_id=ing.id, nutrient_code=code)
                db.add(row)
            elif placeholder is not None and row is not placeholder:
                db.delete(placeholder)
            row.amount_per_100g, row.unit = float(amount), UNIT_BY_NUTRIENT[code]
            row.source, row.source_ref = data["source"], data["source_ref"]
    db.commit()


def seed_statistics(db):
    for stat in STATISTICS_SEED:
        if db.execute(select(models.Statistic).where(models.Statistic.metric_name == stat["metric_name"])).scalar_one_or_none():
            continue
        ref_id = None
        if stat.get("citation"):
            ref = models.ReferenceCatalog(citation=stat["citation"], year=2021)
            db.add(ref)
            db.flush()
            ref_id = ref.id
        db.add(models.Statistic(metric_name=stat["metric_name"], value=stat["value"], unit=stat["unit"],
                                population_group=stat["population_group"], survey_name=stat["survey_name"],
                                survey_year=stat["survey_year"], definition=stat["definition"], reference_id=ref_id, status=stat["status"]))
    db.commit()


def seed_education(db):
    for edu in EDUCATION_MODULES_SEED:
        row = db.execute(select(models.EducationalContent).where(models.EducationalContent.slug == edu["slug"])).scalar_one_or_none()
        if row is None:
            db.add(models.EducationalContent(slug=edu["slug"], category=edu["category"], title=edu["title"], body=edu["body"],
                                             status=edu["status"], translation_review_status=edu["translation_review_status"],
                                             references_list=edu["references_list"]))
    db.commit()


def seed_catalog(db):
    """One ready-made catalog product per format, computed by the real optimiser for a typical adult woman."""
    ingredients = load_ingredients_sync(db)
    generic = evaluate(25, "not_pregnant", {})["nutrient_targets"]
    for cat in db.execute(select(models.ProductCategory)).scalars().all():
        current = db.execute(select(models.ProductFormulation).where(models.ProductFormulation.is_catalog.is_(True),
                             models.ProductFormulation.category_id == cat.id)).scalars().all()
        if any((f.constraints_snapshot or {}).get("rule_version") == RULE_VERSION for f in current):
            continue
        result = run_pipeline(ingredients, {"format_template": cat.format_template}, generic, "vegetarian", [], 30.0)
        if not result["options"]:
            print(f"  - no catalog recipe for {cat.slug}: {result['infeasible']}")
            continue
        from app.api.serializers import product_name

        best = result["options"][0]
        f, rows = build_formulation_rows(best, cat, generic, product_name(cat.slug, best), None, True, "vegetarian", [], "CAT")
        f.constraints_snapshot = {**f.constraints_snapshot, "rule_version": RULE_VERSION}
        for old in current:  # computed from superseded data: keep the row for past orders, drop it from the shop
            old.is_catalog = False
        db.add(f)
        db.add_all(rows)
    db.commit()


def seed_demo_users(db):
    if not settings.ENABLE_DEMO_ACCOUNTS or settings.APP_ENV == "production":
        return
    for u in DEMO_USERS:
        user = db.execute(select(models.User).where(models.User.email == u["email"])).scalar_one_or_none()
        if user is not None:
            if not user.password_hash:
                user.password_hash = hash_password(settings.DEMO_PASSWORD)
            continue
        user = models.User(auth_uid=f"local:{u['email']}", auth_provider="local", email=u["email"],
                           password_hash=hash_password(settings.DEMO_PASSWORD), email_verified=True, role=u["role"],
                           preferred_language="en", date_of_birth=u["dob"](), status="active")
        db.add(user)
        db.flush()
        db.add(models.UserProfile(user_id=user.id, full_name=u["full_name"], sex="female", city="Chennai", state="Tamil Nadu",
                                  profile_completion_pct=70))
        for purpose in ("data_processing", "health_data"):
            db.add(models.Consent(user_id=user.id, subject_type="self", purpose=purpose, granted=True))
        if u["guardian"]:
            g = models.Consent(user_id=user.id, subject_type="guardian", guardian_name="Demo Parent", guardian_relation="mother",
                               guardian_contact="9000000000", purpose="data_processing", granted=True)
            db.add(g)
            db.flush()
            user.guardian_consent_id = g.id
        db.add(models.DietaryPreference(user_id=user.id, diet_type=u["diet"], budget_per_serving_inr=30.0))
        for a in u["allergens"]:
            db.add(models.Allergy(user_id=user.id, allergen_code=a))
        db.add(models.HealthInformation(user_id=user.id, pregnancy_status="not_pregnant"))
        bmi = u["weight"] / ((u["height"] / 100) ** 2)
        db.add(models.PhysicalMeasurement(user_id=user.id, measured_on=date.today(), height_cm=u["height"], weight_kg=u["weight"], bmi=round(bmi, 2)))
        db.add(models.Cart(user_id=user.id))
    db.commit()


def load_seed_data():
    db = SyncSessionLocal()
    try:
        for label, fn in (("lab parameters", seed_lab_parameters), ("rule set", seed_rule_set), ("product formats", seed_categories),
                          ("ingredients", seed_ingredients), ("statistics", seed_statistics), ("learning content", seed_education),
                          ("catalog products", seed_catalog), ("demo accounts", seed_demo_users)):
            print(f"Seeding {label}...")
            fn(db)
        print("Seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    load_seed_data()
