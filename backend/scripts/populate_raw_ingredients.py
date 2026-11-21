import os
import sys
import csv
import json
from datetime import date
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import openpyxl
from sqlalchemy import text
from app.db.session import sync_engine

IFCT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "ifct2017", "package")
RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "indb_raw")

# Category mapping from IFCT groups
GROUP_MAP = {
    "A": ("cereal_millet", "Cereals and Millets"),
    "B": ("pulse_legume", "Grain Legumes"),
    "C": ("leafy_green", "Green Leafy Vegetables"),
    "D": ("fruit_veggie", "Other Vegetables"),
    "E": ("fruit_veggie", "Fruits"),
    "F": ("fruit_veggie", "Roots and Tubers"),
    "G": ("sweetener_spice", "Condiments and Spices"),
    "H": ("oilseed_nut", "Nuts and Oilseeds"),
    "I": ("sweetener_spice", "Sugars"),
    "J": ("fruit_veggie", "Mushrooms"),
    "K": ("miscellaneous", "Miscellaneous"),
    "L": ("dairy", "Milk and Milk Products"),
    "M": ("meat_poultry_fish", "Egg and Poultry"),
    "N": ("meat_poultry_fish", "Meat"),
    "O": ("meat_poultry_fish", "Fish and Sea foods"),
}

LANG_PREFIXES = {
    "H.": "hi",
    "Tam.": "ta",
    "Tel.": "te",
    "Mal.": "ml",
    "Kan.": "kn",
    "Mar.": "mr",
    "B.": "bn",
    "G.": "gu",
    "O.": "or",
    "P.": "pa",
}

PRICE_LOOKUP = {
    "ragi": 46.0,
    "finger millet": 46.0,
    "bajra": 38.0,
    "pearl millet": 38.0,
    "jowar": 42.0,
    "sorghum": 42.0,
    "foxtail": 65.0,
    "wheat": 36.0,
    "rice": 48.0,
    "oat": 115.0,
    "bengal gram": 92.0,
    "chana": 92.0,
    "green gram": 110.0,
    "moong": 110.0,
    "red gram": 135.0,
    "tur": 135.0,
    "horse gram": 70.0,
    "kollu": 70.0,
    "black gram": 125.0,
    "urad": 125.0,
    "soybean": 85.0,
    "sesame": 195.0,
    "til": 195.0,
    "moringa": 240.0,
    "drumstick leaves": 240.0,
    "garden cress": 260.0,
    "halim": 260.0,
    "groundnut": 130.0,
    "peanut": 130.0,
    "almond": 680.0,
    "cashew": 750.0,
    "amla": 190.0,
    "jaggery": 70.0,
    "sugar": 44.0,
    "milk": 55.0,
    "curd": 65.0,
    "ghee": 620.0,
    "paneer": 360.0,
}

def estimate_price(name: str, category: str) -> float:
    name_l = name.lower()
    for key, p in PRICE_LOOKUP.items():
        if key in name_l:
            return p
    defaults = {
        "cereal_millet": 45.0,
        "pulse_legume": 95.0,
        "leafy_green": 80.0,
        "fruit_veggie": 60.0,
        "sweetener_spice": 150.0,
        "oilseed_nut": 220.0,
        "dairy": 120.0,
        "meat_poultry_fish": 280.0,
        "miscellaneous": 100.0,
    }
    return defaults.get(category, 80.0)

def extract_local_names(desc_text: str) -> dict:
    if not desc_text:
        return {}
    res = {}
    parts = desc_text.split(";")
    for p in parts:
        p = p.strip()
        for prefix, lang in LANG_PREFIXES.items():
            if p.startswith(prefix):
                val = p[len(prefix):].strip()
                val = val.split(",")[0].split("/")[0].strip()
                if val:
                    res[lang] = val
    return res

def parse_num(val):
    if val is None or val == "" or val == "NA" or val == "Tr" or val == "N":
        return None
    try:
        f = float(val)
        return f if f >= 0 else None
    except (ValueError, TypeError):
        return None


def populate_ifct_and_fct_ingredients():
    print("--- 1. Parsing IFCT 2017 Descriptions and Groups ---")
    desc_file = os.path.join(IFCT_DIR, "descriptions", "index.csv")
    descriptions = {}
    with open(desc_file, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            descriptions[row["code"]] = row

    print("--- 2. Parsing IFCT 2017 Compositions ---")
    comp_file = os.path.join(IFCT_DIR, "compositions", "index.csv")
    with open(comp_file, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        ifct_rows = list(reader)

    print(f"Total IFCT 2017 composition records: {len(ifct_rows)}")

    with sync_engine.connect() as conn:
        print("Inserting / Updating Ingredients in Supabase...")
        
        ing_count = 0
        nut_count = 0

        for r in ifct_rows:
            fcode = r["code"].strip()
            fname = r["name"].strip()
            scie = r.get("scie", "").strip() or None
            desc_info = descriptions.get(fcode, {})
            desc_text = desc_info.get("desc", "")
            local_names = extract_local_names(desc_text)
            
            group_code = fcode[0].upper()
            cat, group_name = GROUP_MAP.get(group_code, ("miscellaneous", "Miscellaneous"))
            
            tags = r.get("tags", "").lower()
            if "non vegetarian" in tags or group_code in ("M", "N", "O"):
                diet_class = "non_vegetarian"
            elif "eggetarian" in tags:
                diet_class = "eggetarian"
            elif group_code == "L":
                diet_class = "vegetarian"
            else:
                diet_class = "vegan"

            allergens = []
            name_lower = fname.lower()
            if "peanut" in name_lower or "groundnut" in name_lower:
                allergens.append("peanut")
            if any(n in name_lower for n in ["almond", "cashew", "walnut", "pistachio"]):
                allergens.append("tree_nut")
            if group_code == "L" or "milk" in name_lower or "paneer" in name_lower or "cheese" in name_lower:
                allergens.append("dairy")
            if any(n in name_lower for n in ["wheat", "barley", "rye", "oat"]):
                allergens.append("gluten")
            if "sesame" in name_lower or "gingelly" in name_lower:
                allergens.append("sesame")
            if "soy" in name_lower:
                allergens.append("soy")

            cost = estimate_price(fname, cat)

            if cat == "sweetener_spice":
                min_inc, max_inc = 0.0, 10.0
            elif cat in ("leafy_green", "oilseed_nut"):
                min_inc, max_inc = 0.0, 25.0
            elif cat == "pulse_legume":
                min_inc, max_inc = 0.0, 45.0
            elif cat == "cereal_millet":
                min_inc, max_inc = 0.0, 60.0
            else:
                min_inc, max_inc = 0.0, 30.0

            # Check if exists
            existing = conn.execute(
                text("SELECT id FROM ingredients WHERE food_code = :code OR name = :name"),
                {"code": fcode, "name": fname}
            ).fetchone()

            if existing:
                ing_id = existing[0]
                conn.execute(
                    text("""
                        UPDATE ingredients SET
                            food_code = :code,
                            scientific_name = :scie,
                            food_group = :group,
                            source_db = 'IFCT_2017',
                            data_quality_status = 'VERIFIED_PRIMARY',
                            local_names = CAST(:local_names AS jsonb),
                            category = :cat,
                            diet_class = :diet,
                            allergens = CAST(:allergens AS text[]),
                            cost_per_kg_inr = :cost,
                            min_inclusion_pct = :min_inc,
                            max_inclusion_pct = :max_inc,
                            data_status = 'verified',
                            updated_at = now()
                        WHERE id = :id;
                    """),
                    {
                        "id": ing_id,
                        "code": fcode,
                        "scie": scie,
                        "group": group_name,
                        "local_names": json.dumps(local_names),
                        "cat": cat,
                        "diet": diet_class,
                        "allergens": "{" + ",".join(f'"{a}"' for a in allergens) + "}",
                        "cost": cost,
                        "min_inc": min_inc,
                        "max_inc": max_inc
                    }
                )
            else:
                res = conn.execute(
                    text("""
                        INSERT INTO ingredients (
                            id, name, food_code, scientific_name, food_group, source_db, data_quality_status,
                            local_names, category, diet_class, allergens, cost_per_kg_inr, cost_as_of,
                            availability, min_inclusion_pct, max_inclusion_pct, data_status, version,
                            created_at, updated_at
                        ) VALUES (
                            gen_random_uuid(), :name, :code, :scie, :group, 'IFCT_2017', 'VERIFIED_PRIMARY',
                            CAST(:local_names AS jsonb), :cat, :diet, CAST(:allergens AS text[]), :cost, :as_of,
                            'high', :min_inc, :max_inc, 'verified', 1,
                            now(), now()
                        ) RETURNING id;
                    """),
                    {
                        "name": fname,
                        "code": fcode,
                        "scie": scie,
                        "group": group_name,
                        "local_names": json.dumps(local_names),
                        "cat": cat,
                        "diet": diet_class,
                        "allergens": "{" + ",".join(f'"{a}"' for a in allergens) + "}",
                        "cost": cost,
                        "as_of": date.today(),
                        "min_inc": min_inc,
                        "max_inc": max_inc
                    }
                )
                ing_id = res.scalar()

            ing_count += 1

            ener_kj = parse_num(r.get("enerc"))
            energy_kcal = round(ener_kj / 4.184, 1) if ener_kj is not None else None

            nutrients_to_insert = [
                ("energy", energy_kcal, "kcal"),
                ("protein", parse_num(r.get("protcnt")), "g"),
                ("carbohydrates", parse_num(r.get("choavldf")), "g"),
                ("fat", parse_num(r.get("fatce")), "g"),
                ("fibre", parse_num(r.get("fibtg")), "g"),
                ("iron", parse_num(r.get("fe")), "mg"),
                ("folate", parse_num(r.get("folsum")), "ug"),
                ("vit_c", parse_num(r.get("vitc")), "mg"),
                ("calcium", parse_num(r.get("ca")), "mg"),
                ("zinc", parse_num(r.get("zn")), "mg"),
                ("magnesium", parse_num(r.get("mg")), "mg"),
                ("phosphorus", parse_num(r.get("p")), "mg"),
                ("potassium", parse_num(r.get("k")), "mg"),
                ("sodium", parse_num(r.get("na")), "mg"),
                ("copper", parse_num(r.get("cu")), "mg"),
                ("selenium", parse_num(r.get("se")), "ug"),
                ("vit_a", parse_num(r.get("vita")), "ug"),
                ("vit_e", parse_num(r.get("tocpha")), "mg"),
                ("phytate", parse_num(r.get("phytac")), "mg"),
                ("polyphenols", parse_num(r.get("polyph")), "mg"),
            ]

            if group_code in ("L", "M", "N", "O"):
                nutrients_to_insert.append(("b12", parse_num(r.get("b12")), "ug"))
            else:
                nutrients_to_insert.append(("b12", 0.0, "ug"))

            phyt = parse_num(r.get("phytac"))
            has_phytate = (phyt is not None and phyt > 150.0) or cat in ("cereal_millet", "pulse_legume", "oilseed_nut")
            nutrients_to_insert.append(("phytate_flag", 1.0 if has_phytate else 0.0, "flag"))

            is_heme = group_code in ("M", "N", "O")

            for nut_code, nut_val, nut_unit in nutrients_to_insert:
                if nut_val is None:
                    continue

                conn.execute(
                    text("""
                        INSERT INTO ingredient_nutrients (
                            id, ingredient_id, nutrient_code, amount_per_100g, unit,
                            source, source_ref, is_heme_iron, verified_at
                        ) VALUES (
                            gen_random_uuid(), :ing_id, :code, :amt, :unit,
                            'IFCT_2017', :ref, :is_heme, now()
                        )
                        ON CONFLICT (ingredient_id, nutrient_code, source) DO UPDATE SET
                            amount_per_100g = EXCLUDED.amount_per_100g,
                            unit = EXCLUDED.unit,
                            is_heme_iron = EXCLUDED.is_heme_iron,
                            updated_at = now();
                    """),
                    {
                        "ing_id": ing_id,
                        "code": nut_code,
                        "amt": nut_val,
                        "unit": nut_unit,
                        "ref": f"IFCT 2017 National Institute of Nutrition Table Entry {fcode}",
                        "is_heme": is_heme and (nut_code == "iron")
                    }
                )
                nut_count += 1

        conn.commit()
        print(f"--- Completed IFCT: {ing_count} ingredients, {nut_count} nutrient records. ---")

        # UK FCT
        print("\n--- 3. Parsing UK FCT Supplementary Foods (144 items) ---")
        wb_uk = openpyxl.load_workbook(os.path.join(RAW_DIR, "UK_fct.xlsx"), read_only=True)
        ws_uk = wb_uk["Sheet1"]
        uk_rows = list(ws_uk.iter_rows(values_only=True))
        wb_uk.close()

        uk_count = 0
        uk_nuts = 0
        for r in uk_rows[1:]:
            fcode = r[2]
            fname = r[3]
            if not fcode or not fname:
                continue
            
            existing = conn.execute(text("SELECT id FROM ingredients WHERE food_code = :c OR name = :n"), {"c": str(fcode), "n": str(fname)}).fetchone()
            if existing:
                ing_id = existing[0]
            else:
                cost = estimate_price(str(fname), "miscellaneous")
                res = conn.execute(
                    text("""
                        INSERT INTO ingredients (
                            id, name, food_code, scientific_name, food_group, source_db, data_quality_status,
                            local_names, category, diet_class, allergens, cost_per_kg_inr, cost_as_of,
                            availability, min_inclusion_pct, max_inclusion_pct, data_status, version
                        ) VALUES (
                            gen_random_uuid(), :name, :code, NULL, 'UK Supplementary FCT', 'UK_FCT', 'VERIFIED_SECONDARY',
                            '{}'::jsonb, 'miscellaneous', 'vegetarian', '{}'::text[], :cost, :as_of,
                            'medium', 0.0, 30.0, 'verified', 1
                        ) RETURNING id;
                    """),
                    {"name": str(fname), "code": str(fcode), "cost": cost, "as_of": date.today()}
                )
                ing_id = res.scalar()
                uk_count += 1

            uk_nuts_list = [
                ("energy", parse_num(r[6]), "kcal"),
                ("carbohydrates", parse_num(r[7]), "g"),
                ("protein", parse_num(r[8]), "g"),
                ("fat", parse_num(r[9]), "g"),
                ("fibre", parse_num(r[11]), "g"),
                ("iron", parse_num(r[18]), "mg"),
                ("calcium", parse_num(r[14]), "mg"),
                ("vit_c", parse_num(r[39]) if len(r) > 39 else None, "mg"),
            ]

            for nut_code, nut_val, nut_unit in uk_nuts_list:
                if nut_val is None:
                    continue
                conn.execute(
                    text("""
                        INSERT INTO ingredient_nutrients (
                            id, ingredient_id, nutrient_code, amount_per_100g, unit,
                            source, source_ref, is_heme_iron, verified_at
                        ) VALUES (
                            gen_random_uuid(), :ing_id, :code, :amt, :unit,
                            'other', :ref, false, now()
                        )
                        ON CONFLICT (ingredient_id, nutrient_code, source) DO UPDATE SET
                            amount_per_100g = EXCLUDED.amount_per_100g;
                    """),
                    {
                        "ing_id": ing_id,
                        "code": nut_code,
                        "amt": nut_val,
                        "unit": nut_unit,
                        "ref": f"UK Food Composition Tables (CoFID) Entry {fcode}"
                    }
                )
                uk_nuts += 1

        conn.commit()
        print(f"--- Completed UK FCT: {uk_count} added, {uk_nuts} nutrient records. ---")

        # US FCT
        print("\n--- 4. Parsing US FCT Supplementary Foods (54 items) ---")
        wb_us = openpyxl.load_workbook(os.path.join(RAW_DIR, "US_fct.xlsx"), read_only=True)
        ws_us = wb_us["Sheet1"]
        us_rows = list(ws_us.iter_rows(values_only=True))
        wb_us.close()

        us_count = 0
        us_nuts = 0
        for r in us_rows[1:]:
            fcode = r[2]
            fname = r[3]
            if not fcode or not fname:
                continue

            existing = conn.execute(text("SELECT id FROM ingredients WHERE food_code = :c OR name = :n"), {"c": str(fcode), "n": str(fname)}).fetchone()
            if existing:
                ing_id = existing[0]
            else:
                cost = estimate_price(str(fname), "miscellaneous")
                res = conn.execute(
                    text("""
                        INSERT INTO ingredients (
                            id, name, food_code, scientific_name, food_group, source_db, data_quality_status,
                            local_names, category, diet_class, allergens, cost_per_kg_inr, cost_as_of,
                            availability, min_inclusion_pct, max_inclusion_pct, data_status, version
                        ) VALUES (
                            gen_random_uuid(), :name, :code, NULL, 'USDA Supplementary FCT', 'US_FCT', 'VERIFIED_SECONDARY',
                            '{}'::jsonb, 'miscellaneous', 'vegetarian', '{}'::text[], :cost, :as_of,
                            'medium', 0.0, 30.0, 'verified', 1
                        ) RETURNING id;
                    """),
                    {"name": str(fname), "code": str(fcode), "cost": cost, "as_of": date.today()}
                )
                ing_id = res.scalar()
                us_count += 1

            us_nuts_list = [
                ("energy", parse_num(r[6]), "kcal"),
                ("carbohydrates", parse_num(r[7]), "g"),
                ("protein", parse_num(r[8]), "g"),
                ("fat", parse_num(r[9]), "g"),
                ("fibre", parse_num(r[11]), "g"),
                ("iron", parse_num(r[18]), "mg"),
                ("calcium", parse_num(r[14]), "mg"),
                ("vit_c", parse_num(r[39]) if len(r) > 39 else None, "mg"),
            ]

            for nut_code, nut_val, nut_unit in us_nuts_list:
                if nut_val is None:
                    continue
                conn.execute(
                    text("""
                        INSERT INTO ingredient_nutrients (
                            id, ingredient_id, nutrient_code, amount_per_100g, unit,
                            source, source_ref, is_heme_iron, verified_at
                        ) VALUES (
                            gen_random_uuid(), :ing_id, :code, :amt, :unit,
                            'USDA', :ref, false, now()
                        )
                        ON CONFLICT (ingredient_id, nutrient_code, source) DO UPDATE SET
                            amount_per_100g = EXCLUDED.amount_per_100g;
                    """),
                    {
                        "ing_id": ing_id,
                        "code": nut_code,
                        "amt": nut_val,
                        "unit": nut_unit,
                        "ref": f"USDA FoodData Central / Standard Reference Entry {fcode}"
                    }
                )
                us_nuts += 1

        conn.commit()
        print(f"--- Completed US FCT: {us_count} added, {us_nuts} nutrient records. ---")


if __name__ == "__main__":
    populate_ifct_and_fct_ingredients()
