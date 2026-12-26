import pytest

from app.seed.data.ingredients import INGREDIENTS_SEED
from app.services.assessment import reference as ref
from app.services.assessment.evaluator import classify_vitamin_d, evaluate
from app.services.vitamin_d import safety
from app.services.vitamin_d.engine import FORMATS, design, premix


@pytest.mark.parametrize("value,expected", [(11.9, "deficient"), (12.0, "insufficient"), (19.9, "insufficient"), (20.0, "sufficient"),
                                            (50.0, "sufficient"), (50.1, "high"), (100.1, "toxic")])
def test_cutoffs_at_the_boundaries(value, expected):
    assert classify_vitamin_d(value) == expected


@pytest.mark.parametrize("age,sex,status,group", [(1, "male", "", "child_1_3"), (4, "female", "", "child_4_6"), (9, "male", "", "child_7_9"),
                                                  (10, "male", "", "boy_10_12"), (16, "female", "", "girl_16_18"), (18, "male", "", "boy_16_18"),
                                                  (19, "male", "", "man"), (75, "female", "", "woman"), (30, "female", "pregnant", "pregnant"),
                                                  (30, "male", "pregnant", "man"), (0, "male", "", None)])
def test_age_groups(age, sex, status, group):
    assert ref.group_for(age, sex, status) == group


def test_icmr_values():
    assert all(r["vit_d"] == 600 for r in ref.RDA.values())
    assert [ref.TUL[g]["vit_d"] for g in ("child_1_3", "child_4_6", "girl_10_12", "man")] == [2500, 3000, 4000, 4000]
    assert [ref.RDA[g]["vit_c"] for g in ("girl_10_12", "girl_13_15", "girl_16_18", "woman")] == [50, 65, 70, 65]


def test_premix_arithmetic():
    p = premix(600, 100_000, 20, 100)
    assert (p["label_ug"], p["added_iu"], p["mg_per_serving"], p["g_per_batch"]) == (15.0, 720.0, 7.2, 0.72)


@pytest.mark.parametrize("fmt", list(FORMATS))
@pytest.mark.parametrize("age,sex", [(2, "male"), (6, "female"), (15, "female"), (30, "male"), (72, "female")])
@pytest.mark.parametrize("diet,allergens", [("vegetarian", []), ("vegan", []), ("jain", ["peanut", "sesame"]), ("vegetarian", ["dairy", "gluten"])])
def test_every_recipe_is_safe(fmt, age, sex, diet, allergens):
    group = ref.group_for(age, sex)
    r = design(INGREDIENTS_SEED, group=group, age=age, format_name=fmt, diet=diet, allergens=allergens, budget_inr=30,
               dose_iu=safety.default_dose(age))
    if age < FORMATS[fmt]["min_age"]:
        assert r["infeasible"]["code"] == "FORMAT_AGE"
        return
    assert r["options"], r["infeasible"]
    for o in r["options"]:
        assert o["passed"] and abs(sum(i["grams_per_serving"] for i in o["ingredients"]) - r["serving_g"]) < 0.11
        assert min(i["grams_per_serving"] for i in o["ingredients"]) >= 0.3
        assert not {a for i in o["ingredients"] for a in i["allergens"]} & set(allergens)
        assert o["vitamin_d"]["worst_case_iu"] <= ref.TUL[group]["vit_d"] / 2
        if diet == "jain":
            assert not any("Mushroom" in i["name"] or "Ginger" in i["name"] for i in o["ingredients"])


def test_mushroom_does_not_count_towards_the_dose():
    r = design(INGREDIENTS_SEED, group="man", age=30, format_name="milkshake", diet="vegan", allergens=[], budget_inr=40, dose_iu=600, mushroom=True)
    for o in r["options"]:
        assert any("Mushroom" in i["name"] for i in o["ingredients"]) and o["vitamin_d"]["label_iu"] == 600


def test_low_budget_names_the_price():
    r = design(INGREDIENTS_SEED, group="man", age=30, format_name="milkshake", diet="vegetarian", allergens=[], budget_inr=5, dose_iu=600)
    assert r["infeasible"]["code"] == "BUDGET" and r["infeasible"]["min_budget_inr"] > 5


def test_safety_gate():
    ok = lambda **k: safety.assess(**{**dict(age=30, sex="female", status="", vitd_ng_ml=None, calcium_mg_dl=None, conditions=[]), **k})  # noqa: E731
    assert ok()["allowed"] and ok(vitd_ng_ml=8)["allowed"] and ok(vitd_ng_ml=8)["status"] == "deficient"
    assert not ok(vitd_ng_ml=60)["allowed"] and not ok(calcium_mg_dl=11)["allowed"] and not ok(conditions=["kidney_stones"])["allowed"]
    assert safety.default_dose(5) == 400 and safety.default_dose(30) == 600
    assert 800 not in [d["iu"] for d in safety.dose_options(70)] and 800 in [d["iu"] for d in safety.dose_options(71)]


def test_evaluator_reports_vitamin_d_without_touching_anaemia_logic():
    r = evaluate(28, "not_pregnant", {"HB": 13.0, "VITD": 9.0})
    assert "vitamin_d_deficiency" in r["patterns"] and r["safety_status"] == "refer_to_doctor"
    assert evaluate(28, "not_pregnant", {"HB": 13.0, "VITD": 30.0})["safety_status"] == "ok"
