"""WHO 2024 haemoglobin cutoffs, pattern recognition and ICMR-based targets."""
import pytest

from app.services.assessment.evaluator import classify_hb, evaluate, generation_allowed


@pytest.mark.parametrize("hb,expected", [(12.0, "none"), (11.9, "mild"), (11.0, "mild"), (10.9, "moderate"), (8.0, "moderate"), (7.9, "severe")])
def test_who_cutoffs_non_pregnant_woman(hb, expected):
    assert classify_hb(hb, 28, "not_pregnant")["severity"] == expected


@pytest.mark.parametrize("hb,expected", [(11.0, "none"), (10.9, "mild"), (10.0, "mild"), (9.9, "moderate"), (7.0, "moderate"), (6.9, "severe")])
def test_who_cutoffs_pregnant(hb, expected):
    assert classify_hb(hb, 27, "pregnant_trimester_3")["severity"] == expected


def test_second_trimester_threshold_is_10_5():
    assert classify_hb(10.6, 27, "pregnant_trimester_2")["severity"] == "none"
    assert classify_hb(10.4, 27, "pregnant_trimester_2")["severity"] == "mild"


def test_child_11_threshold_is_11_5():
    assert classify_hb(11.4, 11, "not_pregnant")["severity"] == "mild"
    assert classify_hb(11.6, 11, "not_pregnant")["severity"] == "none"


def test_severe_is_blocked_and_never_generated():
    r = evaluate(25, "not_pregnant", {"HB": 7.5})
    assert r["anaemia_severity"] == "severe"
    assert r["safety_status"] == "blocked"
    assert not generation_allowed("blocked", allow_with_referral=True)


def test_moderate_refers_to_doctor():
    r = evaluate(25, "not_pregnant", {"HB": 10.5})
    assert r["safety_status"] == "refer_to_doctor"
    assert generation_allowed("refer_to_doctor", True) and not generation_allowed("refer_to_doctor", False)


def test_out_of_age_scope_blocked():
    assert evaluate(55, "not_pregnant", {})["safety_status"] == "blocked"
    assert evaluate(8, "not_pregnant", {})["safety_status"] == "blocked"


def test_thalassaemia_trait_pattern_dampens_iron():
    r = evaluate(24, "not_pregnant", {"HB": 11.2, "MCV": 66, "RBC": 5.6, "FERRITIN": 60})
    assert "thalassaemia_trait_possible" in r["patterns"]
    assert r["safety_status"] == "refer_to_doctor"
    normal = evaluate(24, "not_pregnant", {"HB": 11.2})
    assert r["nutrient_targets"]["iron_max_mg"] < normal["nutrient_targets"]["iron_min_mg"]


def test_normal_ferritin_with_microcytosis_is_not_treated_as_iron_deficiency():
    r = evaluate(30, "not_pregnant", {"HB": 11.5, "MCV": 70, "FERRITIN": 80})
    assert "iron_deficiency" not in r["patterns"]
    assert r["nutrient_targets"]["iron_dampened"] is True


def test_iron_deficiency_detected():
    r = evaluate(20, "not_pregnant", {"HB": 11.5, "FERRITIN": 8})
    assert "iron_deficiency" in r["patterns"]


def test_inflammation_raises_ferritin_cutoff():
    r = evaluate(30, "not_pregnant", {"FERRITIN": 40, "CRP": 12})
    assert "iron_deficiency" in r["patterns"] and "inflammation_possible" in r["patterns"]


def test_b12_and_macrocytosis():
    r = evaluate(30, "not_pregnant", {"B12": 120, "MCV": 105})
    assert "b12_deficiency" in r["patterns"] and "macrocytosis" in r["patterns"]
    assert r["safety_status"] == "refer_to_doctor"


def test_targets_follow_icmr_adult_rda():
    t = evaluate(30, "not_pregnant", {})["nutrient_targets"]
    assert t["rda_daily"]["iron"] == 29.0 and t["rda_daily"]["folate"] == 220.0
    assert t["iron_min_mg"] == pytest.approx(29 * 0.08, abs=0.01)
    assert t["vit_c_min_mg"] >= 25.0
    assert t["rda_verified"] is True


def test_pregnancy_targets_differ():
    assert evaluate(27, "pregnant_trimester_2", {})["nutrient_targets"]["rda_daily"]["folate"] == 570.0
