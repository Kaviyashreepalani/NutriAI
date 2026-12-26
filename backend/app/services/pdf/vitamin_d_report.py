"""Batch sheet for one vitamin D recipe (English; every number comes from the engine)."""
import io
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.services.pdf.report_generator import BRAND, MUTED, NUTRIENT_LABELS, _table

FORMAT_NAMES = {"milkshake": "Nutri-D shake powder", "laddoo": "Nutri-D laddoo", "juice": "Nutri-D fruit drink powder"}
CHECKS = {"DOSE": "Labelled dose within ICMR-NIN RDA", "VITD_CEILING": "Worst-case vitamin D below half the upper limit",
          "SERVING": "Serving weight", "ENERGY": "Energy", "ADDED_SUGAR": "Added sugar", "SAT_FAT": "Saturated fat",
          "SODIUM": "Sodium", "FAT_CARRIER": "Fat to carry vitamin D", "BUDGET": "Cost per serving", "ALLERGENS": "Listed allergens present"}
STEPS = {
    "milkshake": ["Mill and sieve the dry ingredients.", "Blend the vitamin D premix into about 20 times its weight of milk or gram powder first, then into the full batch.",
                  "Pack in opaque, airtight, moisture-proof pouches.", "To serve, whisk one serving into the stated amount of milk, or fortified plant drink."],
    "laddoo": ["Roast grains and seeds, cool below 40 C, and mill.", "Disperse the vitamin D premix in the cooled oil or ghee, then mix it evenly through the powder.",
               "Mix in the powdered jaggery or dates, and shape equal-weight laddoos.", "Pack airtight, away from light."],
    "juice": ["Use a water-dispersible (cold-water-soluble) vitamin D premix.", "Pre-blend the premix with about 20 times its weight of fruit powder, then with the full batch.",
              "Pack in opaque, moisture-proof sachets.", "To serve, stir one serving into the stated amount of water and drink with a meal that contains some fat."],
}


def generate_vitamin_d_pdf(d: Dict[str, Any], o: Dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                            title="NutriAI vitamin D batch sheet")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=17, textColor=BRAND, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=ss["Heading3"], fontSize=11, spaceBefore=9, spaceAfter=4)
    body = ParagraphStyle("b", parent=ss["Normal"], fontSize=9, leading=12.5)
    small = ParagraphStyle("s", parent=body, fontSize=7.5, textColor=MUTED, leading=10)
    warn = ParagraphStyle("w", parent=body, fontSize=8.5, textColor=colors.HexColor("#92400E"), backColor=colors.HexColor("#FEF3C7"),
                          borderPadding=6, spaceBefore=4, spaceAfter=8)
    v, r = o["vitamin_d"], d["request"]
    liquid = f" in {d['liquid_ml']} ml liquid" if d["liquid_ml"] else ""
    story = [
        Paragraph(FORMAT_NAMES[d["format"]], h1),
        Paragraph(f"Batch sheet &middot; {o['strategy']} recipe &middot; {d['created_at'][:10]} &middot; for age {r['age']}, {r['sex']} &middot; rules {d['rule_version']}", small),
        Spacer(1, 5),
        Paragraph("Prototype research output, not a medicine and not a treatment for deficiency. Nutrients are calculated, not laboratory "
                  "measured. Assay vitamin D in every batch before anyone eats it. One serving a day.", warn),
        Paragraph("Vitamin D", h2),
        _table([["Per serving (label)", f"{v['label_iu']} IU = {v['label_ug']:g} µg", "Share of ICMR-NIN RDA", f"{v['pct_rda']}%"],
                ["Overage for storage loss", f"{v['overage_pct']:g}%", "Added at manufacture", f"{v['added_iu']:g} IU"],
                ["Premix potency", f"{v['potency_iu_per_g']:,.0f} IU/g", "Premix per serving", f"{v['mg_per_serving']:g} mg"],
                [f"Premix per {v['batch_servings']} servings", f"{v['g_per_batch']:g} g", "Worst case / upper limit", f"{v['worst_case_iu']} / {v['tul_iu']:.0f} IU"]],
               [44 * mm, 44 * mm, 46 * mm, 42 * mm], header=False),
        Paragraph(f"Ingredients ({d['serving_g']:g} g per serving{liquid})", h2),
        _table([["Ingredient", "g / serving", "%", f"g / {v['batch_servings']} servings"]] +
               [[i["name"], f"{i['grams_per_serving']:g}", f"{i['pct_of_mix']:g}", f"{i['g_per_batch']:g}"] for i in o["ingredients"]],
               [82 * mm, 28 * mm, 22 * mm, 44 * mm]),
        Paragraph("Method", h2),
        *[Paragraph(f"{n}. {s}", body) for n, s in enumerate(STEPS[d["format"]], 1)],
        Paragraph("Nutrition per serving (powder only)", h2),
        _table([["Nutrient", "Amount", "% of daily RDA"]] +
               [[NUTRIENT_LABELS.get(n["key"], n["key"].title()), f"{n['per_serving']:g} {n['unit']}", f"{n['pct_rda']}%" if n["pct_rda"] is not None else "-"]
                for n in o["nutrients"]], [70 * mm, 50 * mm, 50 * mm]),
        Paragraph("Checks", h2),
        _table([["Check", "Result", "Observed", "Limit"]] +
               [[CHECKS[c["code"]], "PASS" if c["passed"] else "FAIL", f"{c['observed']:g} {c['unit']}", f"{c['limit']:g} {c['unit']}"] for c in o["checks"]],
               [82 * mm, 22 * mm, 36 * mm, 36 * mm]),
        Spacer(1, 6),
        Paragraph("Sources: ICMR-NIN 2020 (RDA, EAR and upper limits); Indian Food Composition Tables 2017, ICMR-NIN, with USDA values for foods IFCT "
                  "does not list; FSSAI fortification rules (plant-source D2 or D3). Natural vitamin D2 in ingredients is counted only in the worst case, "
                  "never towards the label. Ingredient prices are estimates.", small),
    ]
    doc.build(story)
    return buf.getvalue()
