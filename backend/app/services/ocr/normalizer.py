import re
from typing import Dict, Optional, Tuple
from rapidfuzz import fuzz, process

# Standard canonical parameters and their known laboratory aliases
PARAMETER_DEFINITIONS: Dict[str, Dict] = {
    "HB": {
        "canonical_unit": "g/dL",
        "allowed_units": {"g/dL": 1.0, "g/L": 0.1, "gm/dL": 1.0, "gm%": 1.0, "g%": 1.0},
        "plausible_min": 3.0,
        "plausible_max": 25.0,
        "aliases": [
            "haemoglobin",
            "hemoglobin",
            "hb",
            "hgb",
            "total hemoglobin",
            "blood haemoglobin",
        ],
    },
    "FERRITIN": {
        "canonical_unit": "ng/mL",
        "allowed_units": {"ng/mL": 1.0, "ug/L": 1.0, "µg/L": 1.0, "mcg/L": 1.0, "pmol/L": 0.449},
        "plausible_min": 1.0,
        "plausible_max": 2000.0,
        "aliases": [
            "serum ferritin",
            "ferritin",
            "s. ferritin",
            "ferritin serum",
        ],
    },
    "SERUM_IRON": {
        "canonical_unit": "ug/dL",
        "allowed_units": {"ug/dL": 1.0, "µg/dL": 1.0, "mcg/dL": 1.0, "umol/L": 5.58},
        "plausible_min": 5.0,
        "plausible_max": 500.0,
        "aliases": [
            "serum iron",
            "iron",
            "s. iron",
            "total iron",
        ],
    },
    "TIBC": {
        "canonical_unit": "ug/dL",
        "allowed_units": {"ug/dL": 1.0, "µg/dL": 1.0, "mcg/dL": 1.0, "umol/L": 5.58},
        "plausible_min": 100.0,
        "plausible_max": 800.0,
        "aliases": [
            "total iron binding capacity",
            "tibc",
            "total iron-binding capacity",
        ],
    },
    "TSAT": {
        "canonical_unit": "%",
        "allowed_units": {"%": 1.0, "percent": 1.0},
        "plausible_min": 1.0,
        "plausible_max": 100.0,
        "aliases": [
            "transferrin saturation",
            "tsat",
            "iron saturation",
            "% transferrin saturation",
        ],
    },
    "MCV": {
        "canonical_unit": "fL",
        "allowed_units": {"fL": 1.0, "fl": 1.0, "cu.um": 1.0},
        "plausible_min": 40.0,
        "plausible_max": 150.0,
        "aliases": [
            "mean corpuscular volume",
            "mcv",
        ],
    },
    "MCH": {
        "canonical_unit": "pg",
        "allowed_units": {"pg": 1.0},
        "plausible_min": 10.0,
        "plausible_max": 60.0,
        "aliases": [
            "mean corpuscular hemoglobin",
            "mean corpuscular haemoglobin",
            "mch",
        ],
    },
    "MCHC": {
        "canonical_unit": "g/dL",
        "allowed_units": {"g/dL": 1.0, "g/L": 0.1, "%": 1.0},
        "plausible_min": 20.0,
        "plausible_max": 45.0,
        "aliases": [
            "mean corpuscular hemoglobin concentration",
            "mean corpuscular haemoglobin concentration",
            "mchc",
        ],
    },
    "RDW": {
        "canonical_unit": "%",
        "allowed_units": {"%": 1.0, "percent": 1.0},
        "plausible_min": 8.0,
        "plausible_max": 35.0,
        "aliases": [
            "red cell distribution width",
            "rdw",
            "rdw-cv",
        ],
    },
    "B12": {
        "canonical_unit": "pg/mL",
        "allowed_units": {"pg/mL": 1.0, "pmol/L": 1.355, "ng/L": 1.0},
        "plausible_min": 20.0,
        "plausible_max": 3000.0,
        "aliases": [
            "vitamin b12",
            "cyanocobalamin",
            "b12",
            "serum vitamin b12",
            "vit b12",
        ],
    },
    "FOLATE": {
        "canonical_unit": "ng/mL",
        "allowed_units": {"ng/mL": 1.0, "nmol/L": 0.441, "ug/L": 1.0},
        "plausible_min": 0.5,
        "plausible_max": 50.0,
        "aliases": [
            "folate",
            "serum folate",
            "folic acid",
            "vitamin b9",
        ],
    },
    "RBC": {
        "canonical_unit": "10^6/uL",
        "allowed_units": {"10^6/uL": 1.0, "10^6/µL": 1.0, "x10^6/uL": 1.0, "million/cmm": 1.0, "mill/cumm": 1.0,
                          "million/µl": 1.0, "million/ul": 1.0, "10^12/L": 1.0, "x10^12/L": 1.0, "mil/µL": 1.0, "m/uL": 1.0},
        "plausible_min": 1.0,
        "plausible_max": 8.5,
        "aliases": [
            "rbc",
            "rbc count",
            "red blood cell count",
            "total rbc count",
            "red cell count",
            "erythrocyte count",
            "rbc (red blood cells)",
        ],
    },
    "CRP": {
        "canonical_unit": "mg/L",
        "allowed_units": {"mg/L": 1.0, "mg/dL": 10.0},
        "plausible_min": 0.0,
        "plausible_max": 500.0,
        "aliases": [
            "crp",
            "c-reactive protein",
            "c reactive protein",
            "hs-crp",
            "hs crp",
            "high sensitivity crp",
        ],
    },
    "VITD": {
        "canonical_unit": "ng/mL",
        "allowed_units": {"ng/mL": 1.0, "ug/L": 1.0, "nmol/L": 0.4006},
        "plausible_min": 2.0,
        "plausible_max": 200.0,
        "aliases": [
            "vitamin d", "vit d", "vitamin d total", "total vitamin d", "vitamin d3", "vit d3", "serum vitamin d",
            "25-oh vitamin d", "vitamin d 25-oh", "25-oh vitamin d total", "vitamin d 25-oh total", "vitamin d total 25-oh",
            "25-hydroxy vitamin d", "vitamin d 25-hydroxy", "25-hydroxyvitamin d", "25-hydroxyvitamin d3",
            "25-hydroxy vitamin d total", "vitamin d 25-hydroxy total", "25-oh d", "25-oh vitamin d3", "25-hydroxycholecalciferol",
        ],
    },
    "CALCIUM": {
        "canonical_unit": "mg/dL",
        "allowed_units": {"mg/dL": 1.0, "mg%": 1.0, "mmol/L": 4.008},
        "plausible_min": 4.0,
        "plausible_max": 20.0,
        "aliases": ["calcium", "serum calcium", "s. calcium", "calcium total", "total calcium", "calcium serum"],
    },
}


def _clean_test_name(name: str) -> str:
    n = name.strip().lower()
    n = re.sub(r"[\*:#]", " ", n)
    n = n.replace("₁₂", "12").replace("–", "-")
    n = re.sub(r"\bb\s*-?\s*12\b", "b12", n)
    n = re.sub(r"\b25\s*[- ]?\s*\(?oh\)?", "25-oh", n)              # 25 OH, 25(OH), 25-OH
    n = re.sub(r"\b25\s*-?\s*hydroxy", "25-hydroxy", n)
    n = n.replace("25-ohd", "25-oh d")
    n = re.sub(r"[,;]", " ", n)
    n = re.sub(r"\s+", " ", n).strip(" -.")
    return n


# Tests NutriAI does not use; never fuzzy-match these onto a target parameter (e.g. "WBC count" -> RBC).
NON_TARGET_KEYWORDS = (
    "wbc", "white", "leukocyte", "leucocyte", "tlc", "platelet", "neutrophil", "lymphocyte", "monocyte",
    "eosinophil", "basophil", "esr", "pcv", "hematocrit", "haematocrit", "glucose", "sugar", "cholesterol",
    "triglyceride", "tsh", "t3", "t4", "creatinine", "urea", "bilirubin", "sgpt", "sgot", "alt", "ast",
    "uric", "sodium", "potassium", "albumin", "ionized", "ionised", "urine", "urinary", "corrected", "globulin", "mpv", "pdw", "reticulocyte",
)


def match_parameter_alias(test_name: str, threshold: float = 85.0) -> Tuple[Optional[str], float]:
    """Matches a raw test name against standardized laboratory parameters (exact, then fuzzy)."""
    # 1,25-dihydroxyvitamin D is a different test (active hormone) and must never be read as 25(OH)D status.
    if re.search(r"1\s*[,.\-]\s*25|di\s*-?\s*hydroxy|calcitriol", test_name, re.IGNORECASE):
        return None, 0.0
    clean = _clean_test_name(test_name)
    tokens = set(re.findall(r"[a-z0-9]+", clean))
    if tokens & set(NON_TARGET_KEYWORDS) or any(k in clean for k in ("white blood", "platelet", "packed cell")):
        return None, 0.0
    no_paren = re.sub(r"\(.*?\)", " ", clean)
    no_paren = re.sub(r"\s+", " ", no_paren).strip()
    in_paren = re.findall(r"\((.*?)\)", clean)
    variants = [v for v in [clean, no_paren, *[p.strip() for p in in_paren]] if v]

    for v in variants:
        for code, meta in PARAMETER_DEFINITIONS.items():
            if v in meta["aliases"]:
                return code, 1.0

    best_code, best_score = None, 0.0
    for v in variants:
        if len(v) < 3:
            continue
        for code, meta in PARAMETER_DEFINITIONS.items():
            m = process.extractOne(v, meta["aliases"], scorer=fuzz.token_sort_ratio)
            if m and m[1] > best_score and m[1] >= threshold:
                best_code, best_score = code, float(m[1])
    if best_code:
        return best_code, round(best_score / 100.0, 4)
    return None, 0.0


def convert_unit(param_code: str, value: float, raw_unit: Optional[str]) -> Tuple[Optional[float], bool]:
    """Converts a value to its canonical unit using verified factor multipliers.

    Returns:
        (canonical_value, is_known_unit)
    """
    if param_code not in PARAMETER_DEFINITIONS or not raw_unit:
        return None, False

    clean_unit = raw_unit.strip().replace("μ", "µ").replace(" ", "")
    allowed = PARAMETER_DEFINITIONS[param_code]["allowed_units"]

    # Match unit case-insensitively
    factor = None
    for k, v in allowed.items():
        if k.lower().replace(" ", "") == clean_unit.lower() or k.lower().replace("µ", "u") == clean_unit.lower().replace("µ", "u"):
            factor = v
            break

    if factor is not None:
        return round(value * factor, 2), True
    return None, False


def is_value_plausible(param_code: str, canonical_value: float) -> bool:
    """Checks whether a canonical value falls within the plausible biological minimum and maximum."""
    if param_code not in PARAMETER_DEFINITIONS:
        return True
    meta = PARAMETER_DEFINITIONS[param_code]
    return meta["plausible_min"] <= canonical_value <= meta["plausible_max"]

