from app.services.llm.assistant import triage
from app.services.llm.number_guard import NumberGuard

FACTS = {"iron_mg": 4.6, "vitamin_c_mg": 29.0, "cost_per_serving_inr": 11.5, "avoid_tea_coffee_hours_before_after": 1}


def test_allows_source_numbers():
    ok, _ = NumberGuard.audit_llm_response("It gives 4.6 mg iron and 29 mg vitamin C for about Rs 11.5. Wait 1 hour after tea.", FACTS)
    assert ok


def test_rejects_invented_numbers_including_small_ones():
    ok, bad = NumberGuard.audit_llm_response("Eat 3 bars a day for 8 mg iron.", FACTS)
    assert not ok and "3" in bad and "8" in bad


def test_rejects_word_doses_and_dosing():
    assert not NumberGuard.audit_llm_response("Take two tablets daily.", FACTS)[0]
    assert not NumberGuard.audit_llm_response("You should take iron supplements with it.", FACTS)[0]


def test_list_markers_allowed():
    assert NumberGuard.audit_llm_response("1. Iron 4.6 mg\n2. Vitamin C 29 mg", FACTS)[0]


def test_triage():
    assert triage("I have chest pain and feel faint") == "emergency"
    assert triage("how many tablets of iron should I take") == "dose"
    assert triage("which foods have iron") is None
