import glob
import os

import pytest

from app.services.ocr.normalizer import match_parameter_alias
from app.services.ocr.parser import extract_text_from_pdf, parse_lab_lines

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def _parse(name):
    _, lines = extract_text_from_pdf(open(os.path.join(FIX, name), "rb").read())
    return {r["parameter_code"]: r for r in parse_lab_lines(lines)}


def test_fixture_reports_use_real_reference_ranges():
    r = _parse("sample_report_non_iron.pdf")
    assert r["HB"]["canonical_value"] == 10.2 and r["HB"]["flag"] == "LOW"
    assert r["FERRITIN"]["canonical_value"] == 195.0 and r["FERRITIN"]["flag"] == "HIGH"
    assert r["MCV"]["ref_low"] == 80.0
    assert r["RDW"]["ref_high"] == 14.5  # not the hard-coded 15-150 range of the old parser


def test_all_fixtures_parse():
    for f in glob.glob(os.path.join(FIX, "*.pdf")):
        assert "HB" in _parse(os.path.basename(f))


def test_single_line_layout_and_unit_conversion():
    rows = {r["parameter_code"]: r for r in parse_lab_lines([
        "Haemoglobin (Hb)    112   g/L    120 - 150",
        "Total WBC Count   7800  /cumm  4000-11000",
        "Serum Ferritin : 9.2 ng/mL (13 - 150)",
        "CRP 1.2 mg/dL <0.6",
    ])}
    assert rows["HB"]["canonical_value"] == 11.2 and rows["HB"]["ref_low"] == 12.0 and rows["HB"]["flag"] == "LOW"
    assert rows["CRP"]["canonical_value"] == 12.0
    assert "RBC" not in rows  # WBC must never be mistaken for RBC


def test_non_target_tests_are_ignored():
    for name in ["WBC count", "Platelet Count", "Hemoglobin A1c", "Packed Cell Volume"]:
        assert match_parameter_alias(name)[0] is None


@pytest.mark.parametrize("line,code,value", [
    ("Vitamin D 25-OH 14.2 ng/mL", "VITD", 14.2), ("25-Hydroxy Vitamin D 14.2 ng/mL 30-100", "VITD", 14.2),
    ("25 (OH) Vitamin D   35.5   nmol/L", "VITD", 14.22), ("Vitamin B 12 180 pg/mL", "B12", 180), ("Vitamin B12 1,250 pg/mL 211-911", "B12", 1250),
    ("Serum Calcium 9.4 mg/dL", "CALCIUM", 9.4), ("Haemoglobin 10,8 g/dL", "HB", 10.8), ("RBC Count 4.52 10^6/uL", "RBC", 4.52)])
def test_tricky_lines(line, code, value):
    rows = parse_lab_lines([line])
    assert [(r["parameter_code"], r["canonical_value"]) for r in rows] == [(code, pytest.approx(value, abs=0.01))]
    assert not rows[0]["needs_review"]


@pytest.mark.parametrize("line", ["1,25-Dihydroxy Vitamin D 45 pg/mL", "Ionized Calcium 4.8 mg/dL", "Urine Calcium 9 mg/dL"])
def test_lookalike_tests_are_ignored(line):
    assert parse_lab_lines([line]) == []


def test_below_detection_limit_needs_review():
    assert parse_lab_lines(["Ferritin <3.0 ng/mL"])[0]["needs_review"]


def test_inconsistent_red_cell_values_are_flagged():
    from app.services.ocr.consistency import apply_consistency_checks
    good = parse_lab_lines(["Haemoglobin 10.8 g/dL", "RBC Count 4.52 10^6/uL", "MCH 23.9 pg"])
    assert all(c["ok"] for c in apply_consistency_checks(good)) and not any(r["needs_review"] for r in good)
    bad = parse_lab_lines(["Haemoglobin 16.8 g/dL", "RBC Count 4.52 10^6/uL", "MCH 23.9 pg"])
    apply_consistency_checks(bad)
    assert all(r["needs_review"] for r in bad)
