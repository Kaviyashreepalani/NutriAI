import os
import sys
import json
import uuid
from datetime import datetime, timezone
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import openpyxl
import psycopg2.extras
from sqlalchemy import text
from app.db.session import sync_engine

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "indb_raw")

def parse_float(val):
    if val is None:
        return None
    s = str(val).strip().replace(",", "")
    if not s or s.lower() in ("na", "n/a", "-", "--", "nil", "none", "tr", "trace"):
        return None
    try:
        f = float(s)
        return round(f, 4)
    except ValueError:
        return None

def populate_indb_recipes_and_ingredients():
    print("=== Populating INDB Recipes and Recipe Ingredients ===")

    # 1. Load recipe links
    links_path = os.path.join(RAW_DIR, "recipe_links.xlsx")
    links_map = {}
    if os.path.exists(links_path):
        wb_links = openpyxl.load_workbook(links_path, read_only=True)
        for r in list(wb_links.active.iter_rows(values_only=True))[1:]:
            fcode = str(r[1]).strip() if r[1] else None
            link = str(r[2]).strip() if r[2] else None
            if fcode and link:
                links_map[fcode] = link
        wb_links.close()
    print(f"Loaded {len(links_map)} recipe links.")

    # 2. Load serving size information
    serv_path = os.path.join(RAW_DIR, "recipes_servingsize.xlsx")
    serv_map = {}
    wb_serv = openpyxl.load_workbook(serv_path, read_only=True)
    for r in list(wb_serv.active.iter_rows(values_only=True))[1:]:
        rcode = str(r[1]).strip() if r[1] else None
        if not rcode:
            continue
        no_srv = parse_float(r[6])
        sz_srv = parse_float(r[8])
        unit_srv = str(r[10]).strip() if r[10] else (str(r[9]).strip() if r[9] else "g")
        serv_map[rcode] = {
            "no_of_servings": no_srv,
            "serving_size": sz_srv,
            "serving_unit": unit_srv
        }
    wb_serv.close()
    print(f"Loaded {len(serv_map)} serving size records.")

    # 3. Load names and local names
    names_path = os.path.join(RAW_DIR, "recipes_names.xlsx")
    names_map = {}
    wb_names = openpyxl.load_workbook(names_path, read_only=True)
    for r in list(wb_names.active.iter_rows(values_only=True))[1:]:
        rcode = str(r[1]).strip() if r[1] else None
        if not rcode:
            continue
        rname_org = str(r[2]).strip() if r[2] else None
        rname = str(r[3]).strip() if r[3] else rname_org
        source = str(r[4]).strip() if r[4] else "indb"
        names_map[rcode] = {
            "recipe_name": rname,
            "local_name": rname_org if rname_org != rname else None,
            "primary_source": source
        }
    wb_names.close()
    print(f"Loaded {len(names_map)} recipe name records.")

    # 4. Load INDB.xlsx for nutrients per 100g
    indb_path = os.path.join(RAW_DIR, "INDB.xlsx")
    wb_indb = openpyxl.load_workbook(indb_path, read_only=True)
    ws_indb = wb_indb.active
    rows_indb = list(ws_indb.iter_rows(values_only=True))
    headers_indb = [str(c).strip() for c in rows_indb[0]]
    wb_indb.close()

    nut_cols = headers_indb[3:] # nutrients start from index 3
    print(f"INDB.xlsx has {len(nut_cols)} nutrient columns.")

    recipe_records = []
    recipe_code_to_id = {}
    now_utc = datetime.now(timezone.utc)

    for r in rows_indb[1:]:
        rcode = str(r[0]).strip() if r[0] else None
        if not rcode:
            continue
        
        name_info = names_map.get(rcode, {})
        serv_info = serv_map.get(rcode, {})
        
        rname = name_info.get("recipe_name") or str(r[1]).strip()
        local_name = name_info.get("local_name")
        primary_source = name_info.get("primary_source") or str(r[2]).strip()
        
        no_srv = serv_info.get("no_of_servings")
        sz_srv = serv_info.get("serving_size")
        unit_srv = serv_info.get("serving_unit", "g")
        link = links_map.get(rcode)

        # Build nutrients_per_100g dictionary
        nuts_100g = {}
        nuts_serving = {}
        for col_name, val in zip(nut_cols, r[3:]):
            fval = parse_float(val)
            if fval is not None:
                nuts_100g[col_name] = fval
                if sz_srv is not None and sz_srv > 0:
                    nuts_serving[col_name] = round(fval * (sz_srv / 100.0), 4)

        rec_id = str(uuid.uuid4())
        recipe_code_to_id[rcode] = rec_id

        source_ref = f"Indian Nutrient Databank (INDB) 2024 / {primary_source}"

        recipe_records.append((
            rec_id,
            rcode,
            rname,
            local_name,
            primary_source,
            sz_srv,
            unit_srv,
            no_srv,
            None, # total_weight_g
            None, # cooking_method
            link,
            json.dumps(nuts_100g),
            json.dumps(nuts_serving),
            source_ref,
            "CALCULATED",
            now_utc,
            now_utc
        ))

    print(f"Prepared {len(recipe_records)} INDB recipe records.")

    # 5. Load recipes.xlsx for recipe ingredients
    rec_path = os.path.join(RAW_DIR, "recipes.xlsx")
    wb_rec = openpyxl.load_workbook(rec_path, read_only=True)
    rows_rec = list(wb_rec.active.iter_rows(values_only=True))[1:]
    wb_rec.close()

    recipe_ingredient_records = []
    for r in rows_rec:
        rcode = str(r[1]).strip() if r[1] else None
        if not rcode or rcode not in recipe_code_to_id:
            continue
        
        rec_id = recipe_code_to_id[rcode]
        ing_name_org = str(r[4]).strip() if r[4] else None
        amt_org = str(r[5]).strip() if r[5] else None
        unit_org = str(r[6]).strip() if r[6] else None
        fcode_org = str(r[7]).strip() if r[7] else None
        fcode = str(r[9]).strip() if r[9] else fcode_org
        fname = str(r[10]).strip() if r[10] else ing_name_org
        amt = parse_float(r[11])
        unit = str(r[12]).strip() if r[12] else "g"

        recipe_ingredient_records.append((
            str(uuid.uuid4()),
            rec_id,
            rcode,
            fcode or "UNKNOWN",
            fname or "Unknown Ingredient",
            amt,
            unit,
            amt_org,
            unit_org,
            ing_name_org,
            fcode_org,
            now_utc,
            now_utc
        ))

    print(f"Prepared {len(recipe_ingredient_records)} recipe ingredient lines.")

    # 6. Database insertion
    with sync_engine.connect() as conn:
        raw_conn = conn.connection.dbapi_connection
        raw_cursor = raw_conn.cursor()

        print("Inserting INDB recipes into database...")
        psycopg2.extras.execute_values(
            raw_cursor,
            """
            INSERT INTO indb_recipes (
                id, recipe_code, recipe_name, local_name, primary_source,
                serving_size, serving_unit, no_of_servings, total_weight_g,
                cooking_method, recipe_link, nutrients_per_100g, nutrients_per_serving,
                source_reference, data_quality_status, created_at, updated_at
            ) VALUES %s
            ON CONFLICT (recipe_code) DO UPDATE SET
                recipe_name = EXCLUDED.recipe_name,
                local_name = EXCLUDED.local_name,
                primary_source = EXCLUDED.primary_source,
                serving_size = EXCLUDED.serving_size,
                serving_unit = EXCLUDED.serving_unit,
                no_of_servings = EXCLUDED.no_of_servings,
                recipe_link = EXCLUDED.recipe_link,
                nutrients_per_100g = EXCLUDED.nutrients_per_100g,
                nutrients_per_serving = EXCLUDED.nutrients_per_serving,
                source_reference = EXCLUDED.source_reference,
                data_quality_status = EXCLUDED.data_quality_status,
                updated_at = EXCLUDED.updated_at;
            """,
            recipe_records,
            page_size=500
        )
        print("INDB recipes inserted successfully.")

        # Refresh recipe_code_to_id with existing IDs from database if any conflicted
        conn_rec = conn.execute(text("SELECT recipe_code, id FROM indb_recipes")).fetchall()
        db_code_to_id = {row[0]: str(row[1]) for row in conn_rec}

        # Update recipe_id in ingredient records to match DB IDs
        adjusted_ing_records = [
            (
                rec[0],
                db_code_to_id.get(rec[2], rec[1]),
                rec[2], rec[3], rec[4], rec[5], rec[6], rec[7], rec[8], rec[9], rec[10], rec[11], rec[12]
            )
            for rec in recipe_ingredient_records
        ]

        print("Clearing and inserting recipe ingredients...")
        conn.execute(text("DELETE FROM indb_recipe_ingredients;"))

        psycopg2.extras.execute_values(
            raw_cursor,
            """
            INSERT INTO indb_recipe_ingredients (
                id, recipe_id, recipe_code, food_code, food_name,
                amount, unit, amount_org, unit_org, ingredient_name_org,
                source_food_code, created_at, updated_at
            ) VALUES %s;
            """,
            adjusted_ing_records,
            page_size=1000
        )
        print("Recipe ingredients inserted successfully.")

        raw_conn.commit()
        print("\nAll INDB recipes and recipe ingredients committed to Supabase!")

if __name__ == "__main__":
    populate_indb_recipes_and_ingredients()

