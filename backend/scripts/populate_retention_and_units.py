import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import openpyxl
from sqlalchemy import text
from app.db.session import sync_engine

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "indb_raw")


def populate_nutrient_retention_factors():
    fpath = os.path.join(RAW_DIR, "USDA_nrf.xlsx")
    wb = openpyxl.load_workbook(fpath, read_only=True)
    ws = wb["Sheet1"]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    header = rows[0]
    print(f"Populating Nutrient Retention Factors from {fpath} ({len(rows)-1} rows)...")
    
    # Columns in USDA_nrf.xlsx:
    # 0: retention_factor
    # 1: Retention Description
    # 2..: usda_rf_...
    nutrient_cols = header[2:]

    with sync_engine.connect() as conn:
        # Clear existing retention factors
        conn.execute(text("TRUNCATE TABLE nutrient_retention_factors RESTART IDENTITY CASCADE;"))
        
        inserted = 0
        for r in rows[1:]:
            retention_code = r[0]
            if retention_code is None:
                continue
            desc = str(r[1]).strip() if r[1] else "Unknown"
            
            # Extract food group and cooking method from description if formatted as GROUP,METHOD
            parts = desc.split(",")
            food_group = parts[0].strip() if len(parts) > 1 else None
            cooking_method = parts[1].strip() if len(parts) > 1 else parts[0].strip()

            factors = {}
            for col_idx, col_name in enumerate(nutrient_cols, start=2):
                val = r[col_idx]
                if val is not None:
                    try:
                        factors[col_name.replace("usda_rf_", "")] = float(val)
                    except (ValueError, TypeError):
                        pass

            import json
            conn.execute(
                text("""
                    INSERT INTO nutrient_retention_factors 
                        (retention_code, description, food_group, cooking_method, factors, source)
                    VALUES 
                        (:code, :desc, :group, :method, CAST(:factors AS jsonb), :source)
                    ON CONFLICT (retention_code) DO UPDATE SET
                        description = EXCLUDED.description,
                        factors = EXCLUDED.factors,
                        updated_at = now();
                """),
                {
                    "code": int(retention_code),
                    "desc": desc,
                    "group": food_group,
                    "method": cooking_method,
                    "factors": json.dumps(factors),
                    "source": "USDA Table of Nutrient Retention Factors Release 6 / INDB 2024"
                }
            )
            inserted += 1
        
        conn.commit()
        print(f"  Successfully inserted {inserted} nutrient retention factor records.")


def populate_household_units():
    fpath = os.path.join(RAW_DIR, "Units.xlsx")
    wb = openpyxl.load_workbook(fpath, read_only=True)
    ws = wb["Sheet1"]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    print(f"\nPopulating Household Unit Conversions from {fpath} ({len(rows)-1} rows)...")

    with sync_engine.connect() as conn:
        conn.execute(text("TRUNCATE TABLE household_unit_conversions RESTART IDENTITY CASCADE;"))
        
        inserted = 0
        last_item = "General Measure"
        for r in rows[1:]:
            item = r[0]
            unit1 = r[1]
            unit2 = r[2]
            remarks = str(r[3]).strip() if len(r) > 3 and r[3] else None
            source = str(r[4]).strip() if len(r) > 4 and r[4] else "INDB Units.xlsx"

            if item:
                last_item = str(item).strip()
            
            if not unit1 and not unit2:
                continue

            standard_unit = str(unit1).strip() if unit1 else str(unit2).strip()
            
            # Parse volume in ml and weight in g if present
            vol_ml = None
            wt_g = None
            
            for u in [unit1, unit2]:
                if not u:
                    continue
                u_str = str(u).lower().strip()
                if "ml" in u_str:
                    num = "".join(ch for ch in u_str if ch.isdigit() or ch == '.')
                    if num:
                        try:
                            vol_ml = float(num)
                        except ValueError:
                            pass
                elif "g" in u_str or "gm" in u_str:
                    num = "".join(ch for ch in u_str if ch.isdigit() or ch == '.')
                    if num:
                        try:
                            wt_g = float(num)
                        except ValueError:
                            pass

            conn.execute(
                text("""
                    INSERT INTO household_unit_conversions 
                        (food_item_or_measure, standard_unit, volume_ml, weight_g, remarks, source)
                    VALUES 
                        (:item, :unit, :vol, :wt, :remarks, :source);
                """),
                {
                    "item": last_item,
                    "unit": standard_unit,
                    "vol": vol_ml,
                    "wt": wt_g,
                    "remarks": remarks,
                    "source": source
                }
            )
            inserted += 1

        conn.commit()
        print(f"  Successfully inserted {inserted} household unit conversion records.")


if __name__ == "__main__":
    populate_nutrient_retention_factors()
    populate_household_units()
