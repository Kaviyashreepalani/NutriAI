"""Clinical reference data used by the deterministic assessment engine.

Every value carries its source. Values marked verified=False are best-available figures that must be
checked against the source document by the project's nutrition guide before any real-world use.
"""
from typing import Dict, Optional, Tuple

RULE_VERSION = "nutriai-2026.12.2"

# ---------------------------------------------------------------------------------------------
# WHO (2024) Guideline on haemoglobin cutoffs to define anaemia in individuals and populations.
# Values in g/dL. "any" = anaemia threshold; mild/moderate lower bounds; below "moderate" = severe.
# ---------------------------------------------------------------------------------------------
HB_CUTOFFS: Dict[str, Dict[str, float]] = {
    # children 5-11 y: anaemia < 11.5, mild 11.0-11.4, moderate 8.0-10.9, severe < 8.0
    "child_5_11": {"any": 11.5, "mild": 11.0, "moderate": 8.0},
    # adolescents 12-14 y: anaemia < 12.0, mild 11.0-11.9, moderate 8.0-10.9, severe < 8.0
    "adolescent_12_14": {"any": 12.0, "mild": 11.0, "moderate": 8.0},
    # non-pregnant (incl. lactating) women >= 15 y: anaemia < 12.0, mild 11.0-11.9, moderate 8.0-10.9, severe < 8.0
    "woman_non_pregnant": {"any": 12.0, "mild": 11.0, "moderate": 8.0},
    # pregnant, 1st & 3rd trimester / unknown: anaemia < 11.0, mild 10.0-10.9, moderate 7.0-9.9, severe < 7.0
    "pregnant": {"any": 11.0, "mild": 10.0, "moderate": 7.0},
    # pregnant, 2nd trimester: anaemia < 10.5, mild 10.0-10.4, moderate 7.0-9.9, severe < 7.0
    "pregnant_t2": {"any": 10.5, "mild": 10.0, "moderate": 7.0},
}
HB_SOURCE = "WHO 2024, Guideline on haemoglobin cutoffs to define anaemia in individuals and populations"

# Iron status (WHO 2020 guideline on use of ferritin concentrations), µg/L == ng/mL
FERRITIN_DEPLETED = 15.0          # apparently healthy adolescents/adults: < 15 indicates iron deficiency
FERRITIN_DEPLETED_INFLAMMATION = 70.0  # with infection/inflammation: < 70 may indicate iron deficiency
FERRITIN_HIGH = 150.0             # women: > 150 suggests risk of iron overload / inflammation
TSAT_LOW = 16.0                   # % transferrin saturation; < 16 supports iron-deficient erythropoiesis
MCV_MICROCYTIC = 80.0             # fL
MCV_MACROCYTIC = 100.0            # fL
RDW_HIGH = 14.5                   # %
MENTZER_THAL_TRAIT = 13.0         # MCV (fL) / RBC (10^6/µL) < 13 suggests thalassaemia trait
CRP_INFLAMMATION = 5.0            # mg/L
B12_LOW = 200.0                   # pg/mL (deficient < 150; 150-200 low/borderline)
B12_DEFICIENT = 150.0
FOLATE_DEFICIENT = 3.0            # ng/mL serum folate (WHO)
FOLATE_LOW = 6.0                  # ng/mL 3.0-5.9 possible deficiency

# ---------------------------------------------------------------------------------------------
# ICMR-NIN 2020 daily values, from "Summary of RDA for Indians", "Summary of EAR for Indians" and
# "Tolerable Upper Limit (TUL) for nutrients" in the ICMR-NIN 2020 short report. Energy and protein
# are cross-checked against NIN's "Brief Note" (Tables 1b, 2a). Energy is for moderate activity.
# Units: energy kcal, protein g, calcium/magnesium/iron/zinc/vit_c mg, folate/b12 ug, vit_d IU.
# ---------------------------------------------------------------------------------------------
_RDA_COLS = ("energy", "protein", "calcium", "magnesium", "iron", "zinc", "folate", "b12", "vit_c", "vit_d")
_RDA_ROWS = {
    "child_1_3":   (1110, 12.5, 500, 90, 8, 3.3, 120, 1.2, 30, 600),
    "child_4_6":   (1360, 15.9, 550, 125, 11, 4.5, 135, 2.2, 35, 600),
    "child_7_9":   (1700, 23.3, 650, 175, 15, 5.9, 170, 2.2, 45, 600),
    "boy_10_12":   (2220, 31.8, 850, 240, 16, 8.5, 220, 2.2, 55, 600),
    "girl_10_12":  (2060, 32.8, 850, 250, 28, 8.5, 225, 2.2, 50, 600),
    "boy_13_15":   (2860, 44.9, 1000, 345, 22, 14.3, 285, 2.2, 70, 600),
    "girl_13_15":  (2400, 43.2, 1000, 340, 30, 12.8, 245, 2.2, 65, 600),
    "boy_16_18":   (3320, 55.4, 1050, 440, 26, 17.6, 340, 2.2, 85, 600),
    "girl_16_18":  (2500, 46.2, 1050, 380, 32, 14.2, 270, 2.2, 70, 600),
    "man":         (2710, 54.0, 1000, 440, 19, 17.0, 300, 2.2, 80, 600),
    "woman":       (2130, 45.7, 1000, 370, 29, 13.2, 220, 2.2, 65, 600),
    "pregnant":    (2480, 55.2, 1000, 440, 27, 14.5, 570, 2.45, 80, 600),   # protein: 2nd trimester
    "lactating":   (2730, 62.6, 1200, 400, 23, 14.1, 330, 3.2, 115, 600),   # 0-6 months
}
RDA: Dict[str, Dict[str, float]] = {k: dict(zip(_RDA_COLS, map(float, v))) for k, v in _RDA_ROWS.items()}
RDA["woman_19_35"] = dict(RDA["woman"])
RDA["woman_36_49"] = dict(RDA["woman"])
PREGNANCY_PROTEIN_EXTRA = {"pregnant_trimester_1": 0.0, "pregnant_trimester_2": 9.5, "pregnant_trimester_3": 22.0}

# Estimated Average Requirement for vitamin D is 400 IU/day in every group from 1 year (ICMR-NIN 2020).
EAR_VIT_D_IU = 400.0
IU_PER_UG_VIT_D = 40.0

_TUL_COLS = ("calcium", "iron", "zinc", "vit_c", "vit_d")
_TUL_ROWS = {
    "child_1_3": (1500, 40, 7, 350, 2500), "child_4_6": (2500, 40, 12, 550, 3000), "child_7_9": (2500, 40, 12, 800, 3000),
    "boy_10_12": (3000, 40, 23, 1050, 4000), "girl_10_12": (3000, 40, 23, 1300, 4000),
    "boy_13_15": (3000, 45, 34, 1550, 4000), "girl_13_15": (3000, 45, 34, 1800, 4000),
    "boy_16_18": (3000, 45, 34, 1950, 4000), "girl_16_18": (3000, 45, 34, 2000, 4000),
    "man": (2500, 45, 40, 2000, 4000), "woman": (2500, 45, 40, 2000, 4000),
    "pregnant": (2500, 45, 40, 2000, 4000), "lactating": (2500, 45, 40, 2000, 4000),
}
TUL: Dict[str, Dict[str, float]] = {k: dict(zip(_TUL_COLS, map(float, v))) for k, v in _TUL_ROWS.items()}

RDA_VERIFIED = set(RDA)
RDA_SOURCE = "ICMR-NIN 2020, Recommended Dietary Allowances and Estimated Average Requirements"

# Serum 25(OH)D, ng/mL. The Indian Academy of Pediatrics (2021) and the US National Academies (2011) agree on 12 and 20.
VITD_DEFICIENT = 12.0
VITD_SUFFICIENT = 20.0
VITD_HIGH = 50.0        # above this, potential adverse effects (NASEM 2011): do not add more vitamin D
VITD_TOXIC = 100.0      # above this, vitamin D excess (IAP 2021)
VITD_SOURCE = "Indian Academy of Pediatrics 2021; National Academies (IOM) 2011"
CALCIUM_HIGH = 10.5     # mg/dL total serum calcium


def rda_for(life_stage: str, pregnancy_status: str = "") -> Dict[str, float]:
    """RDA row, with pregnancy protein adjusted to the trimester when it is known."""
    row = dict(RDA[life_stage])
    if life_stage == "pregnant" and pregnancy_status in PREGNANCY_PROTEIN_EXTRA:
        row["protein"] = round(RDA["woman"]["protein"] + PREGNANCY_PROTEIN_EXTRA[pregnancy_status], 1)
    return row


def group_for(age: int, sex: str, status: str = "not_pregnant") -> Optional[str]:
    """ICMR-NIN group for anyone aged 1 year or more. ICMR-NIN 2020 has no separate row for older adults."""
    if age < 1 or age > 120:
        return None
    if sex == "female" and 10 <= age <= 55:
        if (status or "").startswith("pregnant"):
            return "pregnant"
        if status == "lactating":
            return "lactating"
    if age <= 3:
        return "child_1_3"
    if age <= 6:
        return "child_4_6"
    if age <= 9:
        return "child_7_9"
    if age <= 18:
        band = "10_12" if age <= 12 else "13_15" if age <= 15 else "16_18"
        return f"{'girl' if sex == 'female' else 'boy'}_{band}"
    return "woman" if sex == "female" else "man"


# Share of the daily RDA one serving should supply. A food product complements the daily diet;
# it is not a supplement or treatment.
IRON_GOAL_SHARES = (0.15, 0.13, 0.12, 0.11, 0.10, 0.09)
SERVING_SHARE = {
    # 8 % is the highest floor every format, age group and allergy profile can reach with IFCT 2017 iron
    # values. The pipeline then raises it as far as each case allows (IRON_GOAL_SHARES).
    "iron_min": 0.08, "iron_max": 0.30,
    "iron_min_dampened": 0.02, "iron_max_dampened": 0.07,  # possible non-iron anaemia: do not push iron
    "folate_min": 0.15, "folate_min_low": 0.25,
    "b12_min": 0.10, "b12_min_low": 0.20,
    "calcium_min": 0.08,
    "protein_min": 0.10,
    "energy_min": 0.05, "energy_max": 0.10,
}

# FSSAI / WHO-SEARO aligned "HFSS" caps per serving used as hard limits for a daily snack product.
HFSS_CAPS = {"added_sugar_max_g": 6.0, "saturated_fat_max_g": 3.0, "sodium_max_mg": 150.0}

# Vitamin C : iron molar ratio. 2:1 is the minimum effective ratio for low-phytate foods and
# 4:1 is recommended for high-phytate cereal/millet matrices (Hurrell & Egli 2010; Teucher et al. 2004).
VIT_C_MOLAR_MASS = 176.12
IRON_MOLAR_MASS = 55.845
TARGET_VITC_IRON_MOLAR_RATIO = 2.0


def vit_c_mg_for_molar_ratio(iron_mg: float, ratio: float = TARGET_VITC_IRON_MOLAR_RATIO) -> float:
    return iron_mg * ratio * VIT_C_MOLAR_MASS / IRON_MOLAR_MASS


def molar_ratio(vit_c_mg: float, iron_mg: float) -> float:
    if iron_mg <= 0:
        return 0.0
    return (vit_c_mg / VIT_C_MOLAR_MASS) / (iron_mg / IRON_MOLAR_MASS)


def life_stage_for(age: int, pregnancy_status: str) -> Optional[str]:
    """RDA life stage. None means outside the 10-49 year scope NutriAI is designed for."""
    if age < 10 or age > 49:
        return None
    status = (pregnancy_status or "not_pregnant").lower()
    if status.startswith("pregnant"):
        return "pregnant"
    if status == "lactating":
        return "lactating"
    if age <= 12:
        return "girl_10_12"
    if age <= 15:
        return "girl_13_15"
    if age <= 18:
        return "girl_16_18"
    if age <= 35:
        return "woman_19_35"
    return "woman_36_49"


def hb_cutoff_group(age: int, pregnancy_status: str) -> Tuple[str, Dict[str, float]]:
    status = (pregnancy_status or "not_pregnant").lower()
    if status.startswith("pregnant"):
        key = "pregnant_t2" if status.endswith("trimester_2") else "pregnant"
    elif age <= 11:
        key = "child_5_11"
    elif age <= 14:
        key = "adolescent_12_14"
    else:
        key = "woman_non_pregnant"
    return key, HB_CUTOFFS[key]
