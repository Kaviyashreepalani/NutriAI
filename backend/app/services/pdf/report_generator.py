"""Printable specification of one recommended formulation (English; numbers straight from the pipeline)."""
import io
from datetime import date
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BRAND = colors.HexColor("#0F766E")
MUTED = colors.HexColor("#64748B")
NUTRIENT_LABELS = {
    "energy": "Energy", "protein": "Protein", "iron": "Iron", "vit_c": "Vitamin C", "folate": "Folate", "b12": "Vitamin B12",
    "calcium": "Calcium", "fat": "Total fat", "sat_fat": "Saturated fat", "added_sugar": "Added sugar", "sodium": "Sodium",
}
CHECK_LABELS = {
    "SERVING_SIZE": "Serving size", "IRON_RANGE": "Iron within target range", "VIT_C_MIN": "Vitamin C pairing (2:1 molar)",
    "ADDED_SUGAR_CAP": "Added sugar cap", "SAT_FAT_CAP": "Saturated fat cap", "SODIUM_CAP": "Sodium cap", "ENERGY_MAX": "Energy cap",
    "BUDGET": "Within budget", "ALLERGEN_FREE": "Free of your allergens", "DIET_COMPLIANT": "Matches your diet",
    "FOLATE_GOAL": "Folate goal", "B12_GOAL": "Vitamin B12 goal", "CALCIUM_GOAL": "Calcium goal", "PROTEIN_GOAL": "Protein goal",
    "ENERGY_MIN_GOAL": "Minimum energy goal",
}


def _table(data, widths, header=True):
    t = Table(data, colWidths=widths, hAlign="LEFT")
    style = [("FONTSIZE", (0, 0), (-1, -1), 8.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4),
             ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#E2E8F0")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F0FDFA")), ("TEXTCOLOR", (0, 0), (-1, 0), BRAND),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(style))
    return t


def generate_nutritional_pdf_report(rec: Dict[str, Any], assessment: Dict[str, Any]) -> bytes:
    f = rec["formulation"]
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"NutriAI {f['code']}")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=17, textColor=BRAND, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=ss["Heading3"], fontSize=11, textColor=colors.HexColor("#0F172A"), spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("b", parent=ss["Normal"], fontSize=9, leading=12.5)
    small = ParagraphStyle("s", parent=body, fontSize=7.5, textColor=MUTED, leading=10)
    warn = ParagraphStyle("w", parent=body, fontSize=8.5, textColor=colors.HexColor("#92400E"), backColor=colors.HexColor("#FEF3C7"),
                          borderPadding=6, spaceBefore=4, spaceAfter=6)

    story = [
        Paragraph(f["name"].get("en", f["code"]), h1),
        Paragraph(f"NutriAI formulation specification &middot; {f['code']} &middot; generated {date.today().isoformat()}", small),
        Spacer(1, 4),
        Paragraph("Prototype research output. Nutrient values are calculated estimates from food-composition data, not laboratory "
                  "analysis. This is a food concept, not a medicine; it does not diagnose or treat anaemia.", warn),
    ]
    bio = f.get("bioavailability", {})
    story += [
        Paragraph("Summary", h2),
        _table([
            ["Format", f["format"]["name"].get("en", f["format"]["slug"]), "Serving size", f"{f['serving_size_g']:g} g"],
            ["Strategy", (f.get("strategy") or "").title(), "Cost / serving", f"Rs {f['cost_per_serving_inr']:.2f}"],
            ["Iron", f"{f['iron_mg']} mg", "Vitamin C", f"{f['vit_c_mg']} mg"],
            ["Vit C : iron (molar)", f"{bio.get('vit_c_iron_molar_ratio', '-')}", "Est. absorbable iron",
             f"{bio.get('absorbable_iron_mg', '-')} mg ({bio.get('estimated_absorption_pct', '-')}%)"],
        ], [32 * mm, 52 * mm, 36 * mm, 52 * mm], header=False),
        Paragraph("Ingredients (per serving)", h2),
        _table([["Ingredient", "Grams", "% of mix", "Iron (mg)", "Vit C (mg)", "Role"]] + [
            [i["name"], f"{i['grams_per_serving']:g}", f"{i['pct_of_mix']:g}", f"{i['iron_mg']:g}", f"{i['vit_c_mg']:g}",
             i["purpose"].replace("_", " ")] for i in f["ingredients"]],
            [62 * mm, 16 * mm, 18 * mm, 20 * mm, 20 * mm, 36 * mm]),
        Paragraph("Nutrition (per serving)", h2),
        _table([["Nutrient", "Per serving", "Per 100 g", "% of daily RDA"]] + [
            [NUTRIENT_LABELS.get(n["key"], n["key"]), f"{n['per_serving']:g} {n['unit']}", f"{n['per_100g']:g} {n['unit']}",
             f"{n['pct_rda']}%" if n["pct_rda"] is not None else "-"] for n in f["nutrients"]],
            [50 * mm, 40 * mm, 40 * mm, 40 * mm]),
        Paragraph("Safety and quality checks", h2),
        _table([["Check", "Result", "Observed", "Limit"]] + [
            [CHECK_LABELS.get(c["code"], c["code"]), ("PASS" if c["passed"] else ("SHORT" if not c["hard"] else "FAIL")),
             str(c["observed"]), str(c["limit"])] for c in f.get("validation", {}).get("checks", [])],
            [62 * mm, 22 * mm, 44 * mm, 44 * mm]),
        Paragraph("Assessment basis", h2),
        Paragraph(f"Life stage: {assessment.get('life_stage')} &middot; Anaemia severity (WHO 2024): {assessment.get('anaemia_severity')} "
                  f"&middot; Safety status: {assessment.get('safety_status')} &middot; Rules: {assessment.get('rule_version')}", body),
        Spacer(1, 8),
        Paragraph("Sources: ICMR-NIN 2020 Recommended Dietary Allowances; WHO 2024 Guideline on haemoglobin cutoffs; Indian Food "
                  "Composition Tables 2017 (ICMR-NIN), with USDA values for foods it does not list; Hurrell &amp; Egli 2010 (vitamin C : iron molar ratio). "
                  "Bioavailability is a rule-based estimate and must be confirmed by in-vitro or clinical study.", small),
    ]
    doc.build(story)
    return buf.getvalue()
