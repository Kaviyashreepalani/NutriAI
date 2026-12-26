"""Loads ingredients from the database and persists pipeline output (shared by API and seed)."""
import uuid
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.orm import selectinload

import app.db.models as models

PURPOSES = {"iron_source", "absorption_enhancer", "folate_source", "b12_source", "protein", "binder", "flavour", "bulk"}


SOURCE_PRIORITY = {"PLACEHOLDER_DEMO": 0, "USDA": 2, "label": 3, "ICMR_NIN": 4, "IFCT_2017": 5}


def ingredient_dict(ing: models.Ingredient) -> Dict[str, Any]:
    nutrients: Dict[str, Any] = {}
    # When a nutrient has several sources, the last one written wins, so ICMR-NIN's IFCT 2017 goes last.
    ranked = sorted(ing.nutrients, key=lambda n: SOURCE_PRIORITY.get(n.source, 1))
    for n in ranked:
        code = n.nutrient_code
        if code == "phytate_flag":
            nutrients[code] = float(n.amount_per_100g) > 0
        else:
            nutrients[code] = float(n.amount_per_100g)
    return {
        "id": str(ing.id), "name": ing.name, "local_names": ing.local_names or {}, "category": ing.category,
        "diet_class": ing.diet_class, "allergens": list(ing.allergens or []), "cost_per_kg_inr": float(ing.cost_per_kg_inr),
        "availability": ing.availability, "min_inclusion_pct": float(ing.min_inclusion_pct), "max_inclusion_pct": float(ing.max_inclusion_pct),
        "nutrients": nutrients, "data_status": ing.data_status,
        "source_ref": ranked[-1].source_ref if ranked else None,
    }


def load_ingredients_sync(db) -> List[Dict[str, Any]]:
    rows = db.execute(select(models.Ingredient).options(selectinload(models.Ingredient.nutrients))).scalars().all()
    return [ingredient_dict(i) for i in rows]


async def load_ingredients(db) -> List[Dict[str, Any]]:
    rows = (await db.execute(select(models.Ingredient).options(selectinload(models.Ingredient.nutrients)))).scalars().all()
    return [ingredient_dict(i) for i in rows]


def build_formulation_rows(option: Dict[str, Any], category: models.ProductCategory, targets: Dict[str, Any], name: Dict[str, str],
                           owner_id, is_catalog: bool, diet_type: str, allergens: List[str], code_prefix: str):
    """Returns (formulation, [formulation_ingredients]) ORM objects, not yet added to a session."""
    serving = option["serving_size_g"]
    cost = option["validation"]["cost_per_serving_inr"]
    template = category.format_template or {}
    pack = int(template.get("pack_size_servings", 14))
    f = models.ProductFormulation(
        id=uuid.uuid4(),
        formulation_code=f"{code_prefix}-{category.slug.upper()[:4]}-{uuid.uuid4().hex[:6].upper()}",
        version=1,
        category_id=category.id,
        serving_size_g=serving,
        nutrient_results_per_serving=option["validation"]["totals"],
        cost_per_serving_inr=cost,
        cost_per_pack_inr=round(cost * pack, 2),
        pack_size_servings=pack,
        solver_status="optimal",
        constraints_snapshot={
            "targets": {k: v for k, v in targets.items() if k != "_meta"},
            "strategy": option["strategy"],
            "diet_type": diet_type,
            "allergens": allergens,
            "soft_shortfall_pct": option.get("soft_shortfall_pct", {}),
            "score": option.get("score"),
            "score_components": option.get("score_components"),
            "ingredient_nutrients": {i["ingredient_id"]: i["nutrients"] for i in option["ingredients"]},
        },
        validation_status="computed_only",
        preparation_instructions={"en": template.get("preparation_instructions", "")},
        storage_instructions={"en": template.get("storage_instructions", "")},
        owner_user_id=owner_id,
        is_catalog=is_catalog,
        product_name=name,
        strategy=option["strategy"],
        bioavailability=option["bioavailability"],
        validation_report={"passed": option["validation"]["passed"], "checks": option["validation"]["checks"]},
    )
    rows = []
    for i in option["ingredients"]:
        purpose = i.get("purpose") if i.get("purpose") in PURPOSES else "bulk"
        rows.append(models.FormulationIngredient(
            formulation_id=f.id, ingredient_id=uuid.UUID(i["ingredient_id"]), grams_per_serving=i["grams_per_serving"],
            pct_of_mix=i["pct_of_mix"], purpose=purpose, rationale_code=f"LP_{option['strategy'].upper()}",
        ))
    return f, rows
