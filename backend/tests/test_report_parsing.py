import glob
import os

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
