"""Clinical reference data used by the deterministic assessment engine.

Every value carries its source. Values marked verified=False are best-available figures that must be
checked against the source document by the project's nutrition guide before any real-world use.
"""
from typing import Dict, Optional, Tuple

RULE_VERSION = "nutriai-2026.12"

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
# ICMR-NIN 2020 Recommended Dietary Allowances (females). Daily values.
# Adult woman row verified against "A Brief Note on Nutrient Requirements for Indians, ICMR-NIN 2020"
# (Table 4). Other rows are draft values pending verification against the full RDA 2020 report.
# ---------------------------------------------------------------------------------------------
RDA: Dict[str, Dict[str, float]] = {
    "girl_10_12": {"iron": 28.0, "folate": 225.0, "b12": 2.2, "vit_c": 66.0, "calcium": 850.0, "protein": 32.8, "energy": 2060.0},
    "girl_13_15": {"iron": 30.0, "folate": 245.0, "b12": 2.2, "vit_c": 79.0, "calcium": 1000.0, "protein": 43.2, "energy": 2400.0},
    "girl_16_18": {"iron": 32.0, "folate": 270.0, "b12": 2.2, "vit_c": 92.0, "calcium": 1050.0, "protein": 46.2, "energy": 2500.0},
    "woman_19_35": {"iron": 29.0, "folate": 220.0, "b12": 2.2, "vit_c": 65.0, "calcium": 1000.0, "protein": 45.7, "energy": 2130.0},
    "woman_36_49": {"iron": 29.0, "folate": 220.0, "b12": 2.2, "vit_c": 65.0, "calcium": 1000.0, "protein": 45.7, "energy": 2130.0},
    "pregnant": {"iron": 27.0, "folate": 570.0, "b12": 2.45, "vit_c": 80.0, "calcium": 1000.0, "protein": 55.2, "energy": 2480.0},
    "lactating": {"iron": 23.0, "folate": 330.0, "b12": 3.2, "vit_c": 115.0, "calcium": 1200.0, "protein": 62.6, "energy": 2730.0},
}
RDA_VERIFIED = {"woman_19_35", "woman_36_49"}
RDA_SOURCE = "ICMR-NIN 2020, Recommended Dietary Allowances and Estimated Average Requirements"

# Share of the daily RDA one serving should supply. A food product complements the daily diet;
# it is not a supplement or treatment.
SERVING_SHARE = {
    "iron_min": 0.15, "iron_max": 0.30,
    "iron_min_dampened": 0.05, "iron_max_dampened": 0.10,  # possible non-iron anaemia: do not push iron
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
