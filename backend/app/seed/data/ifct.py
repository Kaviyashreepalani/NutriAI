"""Nutrient profiles read from ICMR-NIN's Indian Food Composition Tables (IFCT 2017).

Foods sold as dry powder but listed fresh in IFCT are converted by moisture balance. Minerals are
conserved on drying; heat-sensitive vitamins are reduced by a deliberately low retention factor, so
the app under-promises until the powder has been assayed. Foods missing from IFCT use a named table.
"""
import csv
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

IFCT_CSV = Path(__file__).resolve().parents[3] / "data" / "ifct2017" / "package" / "compositions" / "index.csv"

# our nutrient code -> (IFCT column, multiplier). IFCT columns are grams per 100 g, energy in kJ.
COLUMNS: Dict[str, Tuple[str, float]] = {
    "energy": ("enerc", 1 / 4.184), "protein": ("protcnt", 1), "fat": ("fatce", 1), "sat_fat": ("fasat", 1), "fibre": ("fibtg", 1),
    "calcium": ("ca", 1e3), "iron": ("fe", 1e3), "zinc": ("zn", 1e3), "magnesium": ("mg", 1e3), "sodium": ("na", 1e3),
    "vit_c": ("vitc", 1e3), "folate": ("folsum", 1e6), "vit_d2": ("ergcal", 1e6), "vit_d3": ("chocal", 1e6), "phytate": ("phytac", 1e3),
}
UNITS = {"energy": "kcal", "protein": "g", "fat": "g", "sat_fat": "g", "fibre": "g", "calcium": "mg", "iron": "mg", "zinc": "mg",
         "magnesium": "mg", "sodium": "mg", "vit_c": "mg", "folate": "ug", "vit_d2": "ug", "vit_d3": "ug", "phytate": "mg",
         "b12": "ug", "added_sugar": "g", "phytate_flag": "flag"}
HIGH_PHYTATE_MG = 300.0
POWDER_MOISTURE = 6.0
# Assumed share of the vitamin kept after hot-air drying and milling (conservative; confirm by assay).
RETENTION = {"fruit": {"vit_c": 0.25, "folate": 0.5, "vit_d2": 0.0}, "leaf": {"vit_c": 0.10, "folate": 0.5, "vit_d2": 0.0},
             "root": {"vit_c": 0.10, "folate": 0.5, "vit_d2": 0.0}}

# ingredient name -> (IFCT 2017 food code, None if already dry, else the drying class)
IFCT_MAP: Dict[str, Tuple[str, Optional[str]]] = {
    "Finger Millet (Ragi)": ("A010", None), "Pearl Millet (Bajra)": ("A003", None), "Sorghum (Jowar)": ("A005", None),
    "Roasted Bengal Gram (Chana Dalia)": ("B001", None), "Sprouted Green Moong Flour": ("B011", None),
    "Horse Gram (Kulthi / Kollu)": ("B012", None), "White Sesame Seeds (Til)": ("H011", None), "Black Sesame Seeds": ("H009", None),
    "Flaxseeds (Alsi)": ("H014", None), "Garden Cress Seeds (Halim / Aliv)": ("H008", None), "Roasted Peanuts (Groundnut)": ("H012", None),
    "Almonds": ("H001", None), "Dehydrated Moringa Leaf Powder": ("C019", "leaf"), "Dehydrated Amaranth Leaf Powder": ("C002", "leaf"),
    "Indian Gooseberry Powder (Amla)": ("E021", "fruit"), "Guava Fruit Powder": ("E028", "fruit"), "Orange Fruit Powder": ("E047", "fruit"),
    "Banana Powder": ("E012", "fruit"), "Mango Powder (Ripe)": ("E036", "fruit"), "Dried Dates Paste / Powder (Khajoor)": ("E017", None),
    "Black Raisins (Kishmish)": ("E057", None), "Organic Jaggery Powder (Gud)": ("I001", None), "Cardamom Powder (Elaichi)": ("G020", None),
    "Ginger Powder (Sonth)": ("G014", "root"), "Oyster Mushroom Powder": ("J004", None), "Cow Ghee": ("T013", None),
    "Groundnut Oil": ("T005", None), "Sesame Oil (Gingelly)": ("T004", None),
}

# Foods IFCT 2017 does not list. Keys as in COLUMNS.
_K = ("energy", "protein", "fat", "sat_fat", "fibre", "calcium", "iron", "zinc", "magnesium", "sodium", "vit_c", "folate", "b12")
FALLBACK: Dict[str, Tuple[str, str, bool, Tuple[float, ...]]] = {
    # name: (source, reference, high phytate, values)
    "Foxtail Millet (Kangni / Tenai)": ("ICMR_NIN", "ICMR-NIN Nutritive Value of Indian Foods, Italian millet", True,
                                        (331, 12.3, 4.3, 0.75, 8.0, 31, 2.8, 2.4, 81, 4.6, 0, 15, 0)),
    "Rolled Oats": ("USDA", "USDA SR Legacy, oats", True, (389, 16.9, 6.9, 1.22, 10.6, 54, 4.7, 3.97, 177, 2, 0, 56, 0)),
    "Soybean Flour (Defatted)": ("USDA", "USDA SR Legacy, soy flour, defatted", True,
                                 (327, 51.5, 1.2, 0.14, 17.5, 241, 9.2, 2.46, 290, 20, 0, 305, 0)),
    "Pumpkin Seeds": ("USDA", "USDA SR Legacy, pumpkin seed kernels, dried", True,
                      (559, 30.2, 49.0, 8.66, 6.0, 46, 8.8, 7.81, 592, 7, 1.9, 58, 0)),
    "Skimmed Milk Powder": ("USDA", "USDA SR Legacy, milk, dry, nonfat, without added vitamin D", False,
                            (362, 36.2, 0.8, 0.50, 0, 1257, 0.3, 4.08, 110, 535, 6.8, 50, 4.03)),
    "Whole Milk Powder": ("USDA", "USDA SR Legacy, milk, dry, whole, without added vitamin D", False,
                          (496, 26.3, 26.7, 16.74, 0, 912, 0.5, 3.34, 85, 371, 8.6, 37, 3.25)),
    "Cinnamon Powder (Dalchini)": ("USDA", "USDA SR Legacy, cinnamon, ground", False,
                                   (247, 4.0, 1.2, 0.35, 53.1, 1002, 8.3, 1.83, 60, 10, 3.8, 6, 0)),
    "Cocoa Powder (Unsweetened)": ("USDA", "USDA SR Legacy, cocoa, dry powder, unsweetened", True,
                                   (228, 19.6, 13.7, 8.07, 37.0, 128, 13.9, 6.81, 499, 21, 0, 32, 0)),
}
# Jaggery counts fully as added sugar (its available carbohydrate).
ADDED_SUGAR = {"Organic Jaggery Powder (Gud)": 85.0}


@lru_cache(maxsize=1)
def _table() -> Dict[str, Dict[str, str]]:
    with open(IFCT_CSV, encoding="utf-8", newline="") as fh:
        return {row["code"]: row for row in csv.DictReader(fh)}


def ifct_profile(code: str, drying: Optional[str] = None) -> Dict[str, float]:
    row = _table()[code]
    out = {k: float(row[col] or 0.0) * mult for k, (col, mult) in COLUMNS.items()}
    if out["energy"] == 0 and out["fat"] > 99:  # IFCT lists oils and ghee without an energy value
        out["energy"] = out["fat"] * 9.0
    if drying:
        factor = (100.0 - POWDER_MOISTURE) / (100.0 - float(row["water"]))
        keep = RETENTION[drying]
        out = {k: v * factor * keep.get(k, 1.0) for k, v in out.items()}
    return {k: round(v, 3) for k, v in out.items()}


def apply_sourced_nutrients(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    for item in items:
        name = item["name"]
        if name in IFCT_MAP:
            code, drying = IFCT_MAP[name]
            row = _table()[code]
            n = ifct_profile(code, drying)
            n["b12"] = 0.0
            n["phytate_flag"] = n["phytate"] >= HIGH_PHYTATE_MG
            ref = f"IFCT 2017 {code} {row['name']}" + (f", dried to {POWDER_MOISTURE:g}% moisture (calculated)" if drying else "")
            item.update(source="IFCT_2017", source_ref=ref, food_code=code, scientific_name=row["scie"], food_group=row["grup"],
                        data_status="draft" if drying else "verified")
        else:
            source, ref, phytate, values = FALLBACK[name]  # KeyError here means an ingredient has no source: fail loudly
            n = dict(zip(_K, map(float, values)))
            n.update(vit_d2=0.0, vit_d3=0.0, phytate_flag=phytate)
            item.update(source=source, source_ref=ref, food_code=None, scientific_name=None, food_group=None, data_status="draft")
        n["added_sugar"] = ADDED_SUGAR.get(name, 0.0)
        item["nutrients"] = n
    return items
