import os
import sys
import json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

from sqlalchemy import text
from app.db.session import sync_engine
from app.services.formulation.optimizer import FormulationOptimizer
from app.services.formulation.candidates import filter_candidate_ingredients

def verify_all():
    print("=" * 70)
    print("NutriAI COMPLETE DATABASE INTEGRITY & DATA VERIFICATION SUITE")
    print("=" * 70)

    with sync_engine.connect() as conn:
        # 1. Table Counts Audit
        print("\n--- 1. Table Row Counts Audit ---")
        target_tables = [
            "ingredients",
            "ingredient_nutrients",
            "indb_recipes",
            "indb_recipe_ingredients",
            "nutrient_retention_factors",
            "household_unit_conversions",
            "nutrient_reference_values",
            "lab_parameters",
            "bioavailability_studies",
            "food_fortification_standards",
            "statistics",
            "product_categories",
            "validation_protocols",
            "reference_catalog"
        ]

        table_counts = {}
        for tbl in target_tables:
            try:
                cnt = conn.execute(text(f"SELECT count(*) FROM {tbl}")).scalar()
                table_counts[tbl] = cnt
                print(f"  {tbl:32s}: {cnt:6d} rows")
            except Exception as e:
                print(f"  {tbl:32s}: ERROR ({e})")

        # 2. Ingredient Provenance & Quality Status Audit
        print("\n--- 2. Ingredient Provenance & Quality Status Distribution ---")
        src_rows = conn.execute(text("""
            SELECT source_db, data_quality_status, count(*)
            FROM ingredients
            GROUP BY source_db, data_quality_status
            ORDER BY count(*) DESC;
        """)).fetchall()
        for sdb, qstat, cnt in src_rows:
            print(f"  Source: {sdb:12s} | Quality Status: {qstat:22s} | Count: {cnt}")

        # 3. Nutrient Records Breakdown
        print("\n--- 3. Nutrient Records by Source ---")
        nut_rows = conn.execute(text("""
            SELECT source, count(*)
            FROM ingredient_nutrients
            GROUP BY source
            ORDER BY count(*) DESC;
        """)).fetchall()
        for src, cnt in nut_rows:
            print(f"  Nutrient Source: {src:20s} | Count: {cnt}")

        # 4. Duplicate Check
        print("\n--- 4. Uniqueness & Duplicate Audit ---")
        dup_codes = conn.execute(text("""
            SELECT food_code, count(*)
            FROM ingredients
            WHERE food_code IS NOT NULL
            GROUP BY food_code
            HAVING count(*) > 1;
        """)).fetchall()
        if dup_codes:
            print(f"  WARNING: Found {len(dup_codes)} duplicate food codes:")
            for code, cnt in dup_codes[:5]:
                print(f"    Code {code}: {cnt} occurrences")
        else:
            print("  PASS: 0 duplicate food codes found in ingredients table.")

        # 5. Missing Data Preservation Audit (Null check vs zero fabrication)
        print("\n--- 5. Missing Data vs Zero Substitution Audit ---")
        key_nutrients = ["iron", "folate", "b12", "vit_c", "calcium", "zinc", "protein", "energy"]
        print("  Checking nutrient completeness across 766 ingredients:")
        for nut in key_nutrients:
            cov_cnt = conn.execute(text("""
                SELECT count(DISTINCT ingredient_id)
                FROM ingredient_nutrients
                WHERE nutrient_code = :n AND amount_per_100g IS NOT NULL;
            """), {"n": nut}).scalar()
            pct = (cov_cnt / table_counts["ingredients"]) * 100.0 if table_counts["ingredients"] else 0
            print(f"    {nut:12s}: {cov_cnt:4d} ingredients with assays ({pct:5.1f}%)")

        # 6. Formulation Optimizer Integration Test
        print("\n--- 6. End-to-End Formulation Optimizer Test ---")
        print("  Retrieving high-iron ingredients for test formulation...")
        
        # Load ingredients with their nutrient profiles
        ing_query = conn.execute(text("""
            SELECT i.id, i.name, i.food_code, i.category, i.diet_class, i.allergens,
                   i.cost_per_kg_inr, i.min_inclusion_pct, i.max_inclusion_pct,
                   n.nutrient_code, n.amount_per_100g
            FROM ingredients i
            LEFT JOIN ingredient_nutrients n ON i.id = n.ingredient_id
            WHERE i.category IN ('cereal_millet', 'pulse_legume', 'oilseed_nut', 'sweetener_spice', 'leafy_green')
              AND i.diet_class IN ('vegan', 'vegetarian')
            ORDER BY i.name;
        """)).fetchall()

        # Build candidate structures
        ing_dict = {}
        for row in ing_query:
            iid = str(row[0])
            if iid not in ing_dict:
                ing_dict[iid] = {
                    "id": iid,
                    "name": row[1],
                    "food_code": row[2],
                    "category": row[3],
                    "diet_class": row[4],
                    "allergens": row[5] or [],
                    "cost_per_kg_inr": float(row[6]),
                    "min_inclusion_pct": float(row[7]),
                    "max_inclusion_pct": float(row[8]),
                    "nutrients": {}
                }
            if row[9] and row[10] is not None:
                ing_dict[iid]["nutrients"][row[9]] = float(row[10])

        all_candidates = list(ing_dict.values())
        print(f"  Loaded {len(all_candidates)} potential candidates from database.")

        # Filter candidate ingredients for adolescent girl bar
        category_template = {
            "serving_size_g": 40.0,
            "allowed_ingredient_categories": ["cereal_millet", "pulse_legume", "oilseed_nut", "sweetener_spice"],
            "binder_min_pct": 15.0
        }

        user_allergens = ["peanut"] # Exclude peanut
        user_diet = "vegetarian"

        filtered = filter_candidate_ingredients(
            all_ingredients=all_candidates,
            user_diet_type=user_diet,
            user_allergens=user_allergens,
            category_template=category_template
        )
        print(f"  Candidates after clinical allergen filtering (excluding peanut) & category check: {len(filtered)}")

        # Pick top iron-dense and ascorbic acid candidates for solver
        # Sort by iron density and take top 15
        top_candidates = sorted(
            filtered,
            key=lambda x: x.get("nutrients", {}).get("iron", 0.0),
            reverse=True
        )[:15]

        # Also add a binder / sweetener and a high vit C item if available
        for cand in filtered:
            if cand.get("category") == "sweetener_spice" and cand not in top_candidates:
                top_candidates.append(cand)
                break

        print(f"  Inputting {len(top_candidates)} curated candidates into Linear Programming Solver:")
        for tc in top_candidates[:5]:
            iron_val = tc.get("nutrients", {}).get("iron", 0.0)
            vitc_val = tc.get("nutrients", {}).get("vit_c", 0.0)
            print(f"    - {tc['name']} ({tc['food_code']}): Iron {iron_val} mg/100g, Vit C {vitc_val} mg/100g, Rs {tc['cost_per_kg_inr']}/kg")

        nutrient_targets = {
            "iron_min_mg": 4.5,
            "iron_max_mg": 8.0,
            "vit_c_min_mg": 15.0,
            "added_sugar_max_g": 6.0,
            "saturated_fat_max_g": 4.0
        }

        optimizer = FormulationOptimizer(category_template=category_template, nutrient_targets=nutrient_targets)
        result = optimizer.solve(candidate_ingredients=top_candidates)

        if result:
            print("\n  >>> OPTIMIZER RESULT: SUCCESS (Optimal formulation found!) <<<")
            print(f"  Solver Status: {result.get('solver_status')}")
            print(f"  Total Serving Size: {result.get('serving_size_g'):.1f} g")
            
            # Compute cost and nutrients from selected mix
            mix = result.get("ingredients", [])
            cost_per_serving = sum(item["grams_per_serving"] * item["cost_per_kg_inr"] / 1000.0 for item in mix)
            print(f"  Cost Per Serving: Rs. {cost_per_serving:.2f}")

            # Calculate total nutrients per serving
            total_nuts = {}
            for item in mix:
                g = item["grams_per_serving"]
                for ncode, nval in item["nutrients"].items():
                    total_nuts[ncode] = total_nuts.get(ncode, 0.0) + (nval * g / 100.0)

            print("  Nutrient Profile Per 40g Serving:")
            for nut in ["iron", "vit_c", "protein", "energy", "fibre", "calcium"]:
                if nut in total_nuts:
                    print(f"    - {nut:12s}: {total_nuts[nut]:.2f}")

            print("  Selected Formulation Breakdown:")
            for item in mix:
                print(f"    - {item['name']:35s} | {item['grams_per_serving']:5.1f} g ({item['pct_of_mix']:4.1f}%) | Purpose: {item['purpose']}")
        else:
            print("\n  >>> OPTIMIZER RESULT: Infeasible or No Solution with selected subset. <<<")

        print("\n" + "=" * 70)
        print("VERIFICATION SUITE COMPLETE")
        print("=" * 70)

if __name__ == "__main__":
    verify_all()
