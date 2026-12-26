"""The LP pipeline must always satisfy hard safety rules, or explain why it cannot."""
import uuid

import pytest

from app.seed.data.ingredients import INGREDIENTS_SEED
from app.seed.data.rules import PRODUCT_CATEGORIES_SEED
from app.services.assessment.evaluator import evaluate
from app.services.assessment.reference import molar_ratio
from app.services.formulation.candidates import normalize_allergens
from app.services.formulation.pipeline import run_pipeline

INGREDIENTS = [{**i, "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, i["name"]))} for i in INGREDIENTS_SEED]
CATS = {c["slug"]: c for c in PRODUCT_CATEGORIES_SEED}
TARGETS = evaluate(28, "not_pregnant", {"HB": 11.4})["nutrient_targets"]


@pytest.mark.parametrize("slug", list(CATS))
def test_every_option_passes_hard_checks(slug):
    r = run_pipeline(INGREDIENTS, CATS[slug], TARGETS, "vegetarian", [], 30)
    assert r["options"], r["infeasible"]
    for o in r["options"]:
        assert o["validation"]["passed"]
        t = o["validation"]["totals"]
        assert TARGETS["iron_min_mg"] * 0.98 <= t["iron"] <= TARGETS["iron_max_mg"] * 1.02
        assert t["added_sugar"] <= TARGETS["added_sugar_max_g"] * 1.02
        assert sum(i["grams_per_serving"] for i in o["ingredients"]) == pytest.approx(o["serving_size_g"], abs=0.2)
        assert o["validation"]["cost_per_serving_inr"] <= 30 * 1.02


def test_vitamin_c_molar_ratio_at_least_2_to_1():
    r = run_pipeline(INGREDIENTS, CATS["bars"], TARGETS, "vegetarian", [], 30)
    for o in r["options"]:
        t = o["validation"]["totals"]
        assert t["vit_c"] >= TARGETS["vit_c_min_mg"] * 0.98
        assert molar_ratio(t["vit_c"], TARGETS["iron_min_mg"]) >= 1.95


@pytest.mark.parametrize("allergens", [["sesame"], ["peanuts", "tree_nuts"], ["dairy", "soy", "gluten"]])
def test_allergens_never_appear(allergens):
    codes = set(normalize_allergens(allergens))
    r = run_pipeline(INGREDIENTS, CATS["laddoos"], TARGETS, "vegetarian", allergens, 35)
    for o in r["options"]:
        for ing in o["ingredients"]:
            assert not (set(normalize_allergens(ing["allergens"])) & codes), ing["name"]


def test_vegan_excludes_dairy():
    r = run_pipeline(INGREDIENTS, CATS["bars"], TARGETS, "vegan", [], 35)
    for o in r["options"]:
        assert all(i["diet_class"] == "vegan" for i in o["ingredients"])


def test_jain_excludes_roots():
    r = run_pipeline(INGREDIENTS, CATS["bars"], TARGETS, "jain", [], 35)
    for o in r["options"]:
        assert not any("ginger" in i["name"].lower() for i in o["ingredients"])


def test_options_are_distinct_and_ranked():
    r = run_pipeline(INGREDIENTS, CATS["bars"], TARGETS, "vegetarian", [], 30)
    assert [o["rank"] for o in r["options"]] == list(range(1, len(r["options"]) + 1))
    assert len({o["strategy"] for o in r["options"]}) == len(r["options"])


def test_low_budget_is_explained():
    r = run_pipeline(INGREDIENTS, CATS["bars"], TARGETS, "vegetarian", [], 6)
    assert not r["options"]
    assert r["infeasible"]["code"] == "BUDGET_TOO_LOW"
    assert r["infeasible"]["min_feasible_budget_inr"] > 6


def test_allergen_aliases():
    assert normalize_allergens(["Peanuts", "groundnut", "tree nuts", "Milk", "soya"]) == ["peanut", "tree_nut", "dairy", "soy"]


@pytest.mark.parametrize("slug", list(CATS))
def test_labels_match_the_final_numbers(slug):
    by = {o["strategy"]: o for o in run_pipeline(INGREDIENTS, CATS[slug], TARGETS, "vegetarian", [], 30)["options"]}
    assert min(by.values(), key=lambda o: o["validation"]["cost_per_serving_inr"]) is by["budget"]
    if "absorption" in by:
        assert by["absorption"]["bioavailability"]["absorbable_iron_mg"] == max(o["bioavailability"]["absorbable_iron_mg"] for o in by.values())


def test_iron_is_raised_as_far_as_the_format_allows():
    r = run_pipeline(INGREDIENTS, CATS["laddoos"], TARGETS, "vegetarian", [], 30)
    assert r["targets"]["iron_min_mg"] > TARGETS["iron_min_mg"]
    low = {**TARGETS, "iron_dampened": True}
    assert run_pipeline(INGREDIENTS, CATS["laddoos"], low, "vegetarian", [], 30)["targets"] == low
