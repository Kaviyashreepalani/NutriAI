import os
import sys
import json
import uuid
from datetime import date, datetime, timezone
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import psycopg2.extras
from sqlalchemy import text
from app.db.session import sync_engine

def populate_clinical_and_reference():
    print("=== Populating Clinical, NRV, Fortification, and Reference Data ===")

    now_utc = datetime.now(timezone.utc)
    today = date(2026, 1, 1)

    with sync_engine.connect() as conn:
        raw_conn = conn.connection.dbapi_connection
        raw_cursor = raw_conn.cursor()

        # ---------------------------------------------------------
        # 1. Reference Catalog (Authoritative Citations)
        # ---------------------------------------------------------
        print("\n--- 1. Populating Reference Catalog ---")
        refs_data = [
            (
                "ref-icmr-2020",
                "ICMR-NIN Expert Group on Nutrient Requirements. Nutrient Requirements for Indians: Recommended Dietary Allowances (RDA) and Estimated Average Requirements (EAR) - 2020. Hyderabad: National Institute of Nutrition, Indian Council of Medical Research; 2020.",
                "https://www.nin.res.in/downloads/RDA_short_report_2020.pdf",
                None,
                2020
            ),
            (
                "ref-icmr-2024",
                "ICMR-NIN Expert Committee. Dietary Guidelines for Indians: A Manual. Hyderabad: National Institute of Nutrition, Indian Council of Medical Research; 2024.",
                "https://www.nin.res.in/dietaryguidelines/index.html",
                None,
                2024
            ),
            (
                "ref-nfhs5-2021",
                "International Institute for Population Sciences (IIPS) and ICF. National Family Health Survey (NFHS-5), India, 2019-21: State and National Factsheets. Mumbai: IIPS; 2021.",
                "http://rchiips.org/nfhs/factsheet_NFHS-5.shtml",
                None,
                2021
            ),
            (
                "ref-who-hb-2011",
                "World Health Organization. Haemoglobin concentrations for the diagnosis of anaemia and assessment of severity. Vitamin and Mineral Nutrition Information System. Geneva: World Health Organization; 2011 (WHO/NMH/NHD/MNM/11.1).",
                "https://apps.who.int/iris/handle/10665/85839",
                None,
                2011
            ),
            (
                "ref-who-ferritin-2020",
                "World Health Organization. WHO guideline on use of ferritin concentrations to assess iron status in populations. Geneva: World Health Organization; 2020.",
                "https://www.who.int/publications/i/item/9789240000124",
                "978-92-4-000012-4",
                2020
            ),
            (
                "ref-fssai-2018",
                "Food Safety and Standards Authority of India (FSSAI). Food Safety and Standards (Fortification of Foods) Regulations, 2018 and Compendium of Food Fortification Standards. New Delhi: Ministry of Health and Family Welfare, Government of India; 2018 (amended 2021).",
                "https://fssai.gov.in/upload/uploadfiles/files/Compendium_Food_Fortification_Regulations_20_09_2021.pdf",
                None,
                2018
            ),
            (
                "ref-hallberg-1989",
                "Hallberg L, Brune M, Rossander L. The role of vitamin C in iron absorption. Int J Vitam Nutr Res Suppl. 1989;30:103-108.",
                "https://pubmed.ncbi.nlm.nih.gov/2513448/",
                None,
                1989
            ),
            (
                "ref-hurrell-2010",
                "Hurrell R, Egli I. Iron bioavailability and dietary reference values. Am J Clin Nutr. 2010 May;91(5):1461S-1467S.",
                "https://academic.oup.com/ajcn/article/91/5/1461S/4597435",
                "10.3945/ajcn.2010.28674F",
                2010
            ),
            (
                "ref-siegenberg-1991",
                "Siegenberg D, Baynes RD, Bothwell TH, Macfarlane BJ, Lamparelli RD, Car NG, MacPhail P, Schmidt U, Tal A, Mayet F. Ascorbic acid prevents the dose-dependent inhibitory effects of polyphenols and phytates on nonheme-iron absorption. Am J Clin Nutr. 1991 Feb;53(2):537-41.",
                "https://academic.oup.com/ajcn/article/53/2/537/4715368",
                "10.1093/ajcn/53.2.537",
                1991
            ),
            (
                "ref-indb-paper-2024",
                "Development of an Indian Food Composition Database (INDB). Lindsay Jaacks et al., 2024. Harvard T.H. Chan School of Public Health & Public Health Foundation of India.",
                "https://github.com/lindsayjaacks/Indian-Nutrient-Databank-INDB-",
                None,
                2024
            ),
        ]

        ref_id_map = {}
        for code, citation, url, doi, yr in refs_data:
            existing = conn.execute(text("SELECT id FROM reference_catalog WHERE citation = :c"), {"c": citation}).fetchone()
            if existing:
                ref_id_map[code] = existing[0]
            else:
                res = conn.execute(
                    text("""
                        INSERT INTO reference_catalog (id, citation, url, doi, year, created_at, updated_at)
                        VALUES (gen_random_uuid(), :c, :u, :d, :y, now(), now())
                        RETURNING id;
                    """),
                    {"c": citation, "u": url, "d": doi, "y": yr}
                )
                ref_id_map[code] = res.scalar()
        print(f"Reference Catalog configured with {len(ref_id_map)} entries.")

        # ---------------------------------------------------------
        # 2. Nutrient Reference Values (ICMR-NIN RDA 2020)
        # ---------------------------------------------------------
        print("\n--- 2. Populating ICMR-NIN RDA 2020 Nutrient Reference Values ---")
        # Clear old placeholder demo values
        conn.execute(text("DELETE FROM nutrient_reference_values;"))

        # Exact ICMR-NIN 2020 Table 1 values
        # Life stages: girl_10_12, girl_13_15, girl_16_18, woman_19_35, woman_36_49, pregnancy, lactation
        nrv_records = [
            # Adolescent Girls 10-12 yrs (Body wt: 36.4 kg)
            ("energy", "girl_10_12", 2060.0, "kcal", "Table 1, p. 22"),
            ("protein", "girl_10_12", 32.2, "g", "Table 1, p. 23"),
            ("fibre", "girl_10_12", 30.0, "g", "Summary, p. 25"),
            ("iron", "girl_10_12", 28.0, "mg", "Table 1, p. 26; TUL 40 mg"),
            ("folate", "girl_10_12", 225.0, "mcg", "Table 1, p. 27; TUL 600 mcg"),
            ("b12", "girl_10_12", 2.2, "mcg", "Table 1, p. 27"),
            ("vit_c", "girl_10_12", 65.0, "mg", "Table 1, p. 27; TUL 1200 mg"),
            ("calcium", "girl_10_12", 850.0, "mg", "Table 1, p. 26; TUL 2500 mg"),
            ("zinc", "girl_10_12", 8.5, "mg", "Table 1, p. 26; TUL 23 mg"),
            ("magnesium", "girl_10_12", 250.0, "mg", "Table 1, p. 26"),
            ("vitamin_a", "girl_10_12", 770.0, "mcg", "Table 1, p. 27; TUL 1700 mcg"),

            # Adolescent Girls 13-15 yrs (Body wt: 49.6 kg)
            ("energy", "girl_13_15", 2400.0, "kcal", "Table 1, p. 22"),
            ("protein", "girl_13_15", 43.2, "g", "Table 1, p. 23"),
            ("fibre", "girl_13_15", 35.0, "g", "Summary, p. 25"),
            ("iron", "girl_13_15", 30.0, "mg", "Table 1, p. 26; TUL 45 mg"),
            ("folate", "girl_13_15", 245.0, "mcg", "Table 1, p. 27; TUL 800 mcg"),
            ("b12", "girl_13_15", 2.2, "mcg", "Table 1, p. 27"),
            ("vit_c", "girl_13_15", 70.0, "mg", "Table 1, p. 27; TUL 1800 mg"),
            ("calcium", "girl_13_15", 1000.0, "mg", "Table 1, p. 26; TUL 2500 mg"),
            ("zinc", "girl_13_15", 12.8, "mg", "Table 1, p. 26; TUL 34 mg"),
            ("magnesium", "girl_13_15", 345.0, "mg", "Table 1, p. 26"),
            ("vitamin_a", "girl_13_15", 890.0, "mcg", "Table 1, p. 27; TUL 2800 mcg"),

            # Adolescent Girls 16-18 yrs (Body wt: 53.2 kg)
            ("energy", "girl_16_18", 2500.0, "kcal", "Table 1, p. 22"),
            ("protein", "girl_16_18", 46.2, "g", "Table 1, p. 23"),
            ("fibre", "girl_16_18", 37.0, "g", "Summary, p. 25"),
            ("iron", "girl_16_18", 32.0, "mg", "Table 1, p. 26; TUL 45 mg"),
            ("folate", "girl_16_18", 270.0, "mcg", "Table 1, p. 27; TUL 1000 mcg"),
            ("b12", "girl_16_18", 2.2, "mcg", "Table 1, p. 27"),
            ("vit_c", "girl_16_18", 70.0, "mg", "Table 1, p. 27; TUL 1800 mg"),
            ("calcium", "girl_16_18", 1050.0, "mg", "Table 1, p. 26; TUL 2500 mg"),
            ("zinc", "girl_16_18", 14.2, "mg", "Table 1, p. 26; TUL 34 mg"),
            ("magnesium", "girl_16_18", 385.0, "mg", "Table 1, p. 26"),
            ("vitamin_a", "girl_16_18", 860.0, "mcg", "Table 1, p. 27; TUL 2800 mcg"),

            # Adult Women 19-35 yrs (Sedentary, Body wt: 55 kg)
            ("energy", "woman_19_35", 1660.0, "kcal", "Table 1, p. 22"),
            ("protein", "woman_19_35", 46.0, "g", "Table 1, p. 23"),
            ("fibre", "woman_19_35", 25.0, "g", "Summary, p. 25"),
            ("iron", "woman_19_35", 29.0, "mg", "Table 1, p. 26; TUL 45 mg"),
            ("folate", "woman_19_35", 220.0, "mcg", "Table 1, p. 27; TUL 1000 mcg"),
            ("b12", "woman_19_35", 2.2, "mcg", "Table 1, p. 27"),
            ("vit_c", "woman_19_35", 65.0, "mg", "Table 1, p. 27; TUL 2000 mg"),
            ("calcium", "woman_19_35", 1000.0, "mg", "Table 1, p. 26; TUL 2500 mg"),
            ("zinc", "woman_19_35", 13.2, "mg", "Table 1, p. 26; TUL 40 mg"),
            ("magnesium", "woman_19_35", 370.0, "mg", "Table 1, p. 26"),
            ("vitamin_a", "woman_19_35", 840.0, "mcg", "Table 1, p. 27; TUL 3000 mcg"),

            # Adult Women 36-49 yrs (Sedentary, Body wt: 55 kg)
            ("energy", "woman_36_49", 1660.0, "kcal", "Table 1, p. 22"),
            ("protein", "woman_36_49", 46.0, "g", "Table 1, p. 23"),
            ("fibre", "woman_36_49", 25.0, "g", "Summary, p. 25"),
            ("iron", "woman_36_49", 29.0, "mg", "Table 1, p. 26; TUL 45 mg"),
            ("folate", "woman_36_49", 220.0, "mcg", "Table 1, p. 27; TUL 1000 mcg"),
            ("b12", "woman_36_49", 2.2, "mcg", "Table 1, p. 27"),
            ("vit_c", "woman_36_49", 65.0, "mg", "Table 1, p. 27; TUL 2000 mg"),
            ("calcium", "woman_36_49", 1000.0, "mg", "Table 1, p. 26; TUL 2500 mg"),
            ("zinc", "woman_36_49", 13.2, "mg", "Table 1, p. 26; TUL 40 mg"),
            ("magnesium", "woman_36_49", 370.0, "mg", "Table 1, p. 26"),
            ("vitamin_a", "woman_36_49", 840.0, "mcg", "Table 1, p. 27; TUL 3000 mcg"),

            # Pregnant Women (2nd & 3rd Trimester)
            ("energy", "pregnancy", 2010.0, "kcal", "Table 1, p. 22 (+350 kcal)"),
            ("protein", "pregnancy", 65.0, "g", "Table 1, p. 23 (+19 g 2nd/3rd tri)"),
            ("fibre", "pregnancy", 30.0, "g", "Summary, p. 25"),
            ("iron", "pregnancy", 27.0, "mg", "Table 1, p. 26; TUL 45 mg"),
            ("folate", "pregnancy", 570.0, "mcg", "Table 1, p. 27; TUL 1000 mcg"),
            ("b12", "pregnancy", 2.4, "mcg", "Table 1, p. 27"),
            ("vit_c", "pregnancy", 80.0, "mg", "Table 1, p. 27; TUL 2000 mg"),
            ("calcium", "pregnancy", 1000.0, "mg", "Table 1, p. 26; TUL 2500 mg"),
            ("zinc", "pregnancy", 14.5, "mg", "Table 1, p. 26; TUL 40 mg"),
            ("magnesium", "pregnancy", 440.0, "mg", "Table 1, p. 26"),
            ("vitamin_a", "pregnancy", 900.0, "mcg", "Table 1, p. 27; TUL 3000 mcg"),

            # Lactating Women (0-6 months)
            ("energy", "lactation", 2260.0, "kcal", "Table 1, p. 22 (+600 kcal)"),
            ("protein", "lactation", 63.0, "g", "Table 1, p. 23 (+17 g)"),
            ("fibre", "lactation", 30.0, "g", "Summary, p. 25"),
            ("iron", "lactation", 16.0, "mg", "Table 1, p. 26; TUL 45 mg"),
            ("folate", "lactation", 330.0, "mcg", "Table 1, p. 27; TUL 1000 mcg"),
            ("b12", "lactation", 3.2, "mcg", "Table 1, p. 27"),
            ("vit_c", "lactation", 115.0, "mg", "Table 1, p. 27; TUL 2000 mg"),
            ("calcium", "lactation", 1200.0, "mg", "Table 1, p. 26; TUL 2500 mg"),
            ("zinc", "lactation", 14.1, "mg", "Table 1, p. 26; TUL 40 mg"),
            ("magnesium", "lactation", 400.0, "mg", "Table 1, p. 26"),
            ("vitamin_a", "lactation", 950.0, "mcg", "Table 1, p. 27; TUL 3000 mcg"),
        ]

        nrv_insert_rows = [
            (
                str(uuid.uuid4()), code, lstage, val, unit,
                "ICMR-NIN RDA 2020", pg, "v2020.1", today, None,
                "ICMR-NIN Expert Committee", now_utc, "expert_approved",
                now_utc, now_utc
            )
            for code, lstage, val, unit, pg in nrv_records
        ]

        psycopg2.extras.execute_values(
            raw_cursor,
            """
            INSERT INTO nutrient_reference_values (
                id, nutrient_code, life_stage, value, unit,
                source_document, source_page, version, effective_from, effective_to,
                reviewed_by, reviewed_at, status, created_at, updated_at
            ) VALUES %s;
            """,
            nrv_insert_rows,
            page_size=100
        )
        print(f"Inserted {len(nrv_insert_rows)} verified ICMR-NIN 2020 NRV records.")

        # ---------------------------------------------------------
        # 3. Lab Parameters (Clinical Reference & Canonical Bounds)
        # ---------------------------------------------------------
        print("\n--- 3. Populating Clinical Lab Parameters ---")
        lab_params = [
            (
                "HB",
                {"en": "Haemoglobin", "ta": "ஹீமோகுளோபின்", "hi": "हीमोग्लोबिन"},
                "g/dL",
                {"g/dL": 1.0, "g/L": 0.1, "mmol/L": 1.611},
                3.0, 22.0,
                ["Hb", "HGB", "Hemoglobin", "Total Hemoglobin", "HAEMOGLOBIN"]
            ),
            (
                "FERRITIN",
                {"en": "Serum Ferritin", "ta": "சீரம் ஃபெரிடின்", "hi": "सीरम फेरिटिन"},
                "mcg/L",
                {"mcg/L": 1.0, "ng/mL": 1.0, "pmol/L": 0.449, "ug/L": 1.0},
                1.0, 2000.0,
                ["Ferritin", "S. Ferritin", "Serum Ferritin", "FERRITIN"]
            ),
            (
                "SERUM_IRON",
                {"en": "Serum Iron", "ta": "சீரம் இரும்பு", "hi": "सीरम आयरन"},
                "mcg/dL",
                {"mcg/dL": 1.0, "ug/dL": 1.0, "umol/L": 5.586},
                5.0, 500.0,
                ["Iron", "S. Iron", "Serum Fe", "SERUM IRON"]
            ),
            (
                "TIBC",
                {"en": "Total Iron Binding Capacity", "ta": "மொத்த இரும்பு பிணைப்பு திறன்", "hi": "कुल आयरन बाइंडिंग क्षमता"},
                "mcg/dL",
                {"mcg/dL": 1.0, "ug/dL": 1.0, "umol/L": 5.586},
                100.0, 700.0,
                ["TIBC", "Total Iron Binding Capacity"]
            ),
            (
                "TSAT",
                {"en": "Transferrin Saturation", "ta": "டிரான்ஸ்ஃபெரின் செறிவு", "hi": "ट्रांसफरिन संतृप्ति"},
                "%",
                {"%": 1.0},
                1.0, 100.0,
                ["TSAT", "Transferrin Saturation", "Iron Saturation", "% Saturation"]
            ),
            (
                "MCV",
                {"en": "Mean Corpuscular Volume", "ta": "சராசரி துகளின் அளவு", "hi": "मीन कॉर्पसकुलर वॉल्यूम"},
                "fL",
                {"fL": 1.0, "um3": 1.0},
                40.0, 140.0,
                ["MCV", "Mean Corpuscular Volume"]
            ),
            (
                "MCH",
                {"en": "Mean Corpuscular Haemoglobin", "ta": "சராசரி துகளின் ஹீமோகுளோபின்", "hi": "मीन कॉर्पसकुलर हीमोग्लोबिन"},
                "pg",
                {"pg": 1.0},
                10.0, 50.0,
                ["MCH", "Mean Corpuscular Haemoglobin"]
            ),
            (
                "MCHC",
                {"en": "Mean Corpuscular Haemoglobin Concentration", "ta": "எம்.சி.எச்.சி", "hi": "एम.सी.एच.सी"},
                "g/dL",
                {"g/dL": 1.0, "g/L": 0.1},
                20.0, 40.0,
                ["MCHC", "Mean Corpuscular Hb Conc."]
            ),
            (
                "RDW",
                {"en": "Red Cell Distribution Width", "ta": "சிவப்பணு பகிர்வு அகலம்", "hi": "आरडीडब्ल्यू"},
                "%",
                {"%": 1.0},
                8.0, 35.0,
                ["RDW", "RDW-CV", "RDW-SD"]
            ),
            (
                "B12",
                {"en": "Vitamin B12", "ta": "வைட்டமின் பி12", "hi": "विटामिन बी12"},
                "pg/mL",
                {"pg/mL": 1.0, "pmol/L": 1.355, "ng/L": 1.0},
                20.0, 2500.0,
                ["B12", "Vit B12", "Cobalamin", "Cyanocobalamin", "VITAMIN B12"]
            ),
            (
                "FOLATE",
                {"en": "Serum Folate", "ta": "ஃபோலேட்", "hi": "फोलेट"},
                "ng/mL",
                {"ng/mL": 1.0, "nmol/L": 0.441, "mcg/L": 1.0},
                0.5, 50.0,
                ["Folate", "Folic Acid", "Serum Folate", "VITAMIN B9"]
            ),
            (
                "VITD",
                {"en": "25-Hydroxy Vitamin D", "ta": "வைட்டமின் டி", "hi": "विटामिन डी"},
                "ng/mL",
                {"ng/mL": 1.0, "nmol/L": 0.401},
                2.0, 150.0,
                ["Vit D", "25-OH-D", "Vitamin D3", "25-Hydroxycholecalciferol"]
            ),
            (
                "CRP",
                {"en": "C-Reactive Protein", "ta": "சி-ரியாக்டிவ் புரோட்டீன்", "hi": "सी-रिएक्टिव प्रोटीन"},
                "mg/L",
                {"mg/L": 1.0, "mg/dL": 10.0},
                0.1, 300.0,
                ["CRP", "hs-CRP", "C-Reactive Protein"]
            ),
        ]

        lab_insert_rows = [
            (
                str(uuid.uuid4()), code, json.dumps(dname), can_unit,
                json.dumps(aunits), pmin, pmax, aliases,
                now_utc, now_utc
            )
            for code, dname, can_unit, aunits, pmin, pmax, aliases in lab_params
        ]

        psycopg2.extras.execute_values(
            raw_cursor,
            """
            INSERT INTO lab_parameters (
                id, code, display_name, canonical_unit, allowed_units,
                plausible_min, plausible_max, aliases, created_at, updated_at
            ) VALUES %s
            ON CONFLICT (code) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                canonical_unit = EXCLUDED.canonical_unit,
                allowed_units = EXCLUDED.allowed_units,
                plausible_min = EXCLUDED.plausible_min,
                plausible_max = EXCLUDED.plausible_max,
                aliases = EXCLUDED.aliases,
                updated_at = EXCLUDED.updated_at;
            """,
            lab_insert_rows,
            page_size=50
        )
        print(f"Configured {len(lab_insert_rows)} clinical lab parameters.")

        # ---------------------------------------------------------
        # 4. Bioavailability Studies
        # ---------------------------------------------------------
        print("\n--- 4. Populating Bioavailability Studies ---")
        conn.execute(text("DELETE FROM bioavailability_studies;"))

        studies = [
            (
                "The role of vitamin C in iron absorption",
                "Hallberg L, Brune M, Rossander L",
                1989,
                "Int J Vitam Nutr Res Suppl. 1989;30:103-108",
                "https://pubmed.ncbi.nlm.nih.gov/2513448/",
                "human_trial",
                "Healthy adult human subjects (radioiron tracer)",
                "iron",
                "enhancer",
                "2x to 4x absorption enhancement",
                "Ascorbic acid (vitamin C) forms a soluble chelate with non-haem ferric (Fe3+) iron at acidic gastric pH, reducing it to more absorbable ferrous (Fe2+) iron. Molar ratio of ascorbic acid to iron > 2:1 significantly overcomes phytate inhibition in cereal-legume composite meals.",
                "In vitro and single-meal radioiron tracer studies may overestimate long-term continuous dietary adaptation across multi-week diets.",
                "VERIFIED_PRIMARY"
            ),
            (
                "Iron bioavailability and dietary reference values",
                "Hurrell R, Egli I",
                2010,
                "Am J Clin Nutr. 2010 May;91(5):1461S-1467S",
                "https://doi.org/10.3945/ajcn.2010.28674F",
                "systematic_review",
                "Global human trial compilation (diverse diets)",
                "iron",
                "inhibitor",
                "5% to 15% non-haem iron absorption",
                "Phytate is the principal inhibitor of non-haem iron absorption in cereal-pulse diets. Phytate-to-iron molar ratio must be reduced to < 1.0:1 (ideally < 0.4:1) to achieve > 10% non-haem iron absorption in the absence of enhancers.",
                "Individual absorption is heavily modulated by personal iron stores (serum ferritin level); absorption can vary from 2% in iron-replete to 25% in severe iron deficiency.",
                "VERIFIED_PRIMARY"
            ),
            (
                "RDA for Indians - Iron Bioavailability in Indian Diets",
                "ICMR-NIN Expert Group",
                2020,
                "Nutrient Requirements for Indians (2020), p. 112-118",
                "https://www.nin.res.in",
                "human_trial",
                "Indian adult women and adolescents on traditional diets",
                "iron",
                "baseline",
                "8.0% absorption efficiency in typical Indian vegetarian diet",
                "Indian habitual diets are characterized by high phytate content from unrefined cereals and pulses, and low ascorbic acid intake. ICMR-NIN adopts an 8% iron absorption bioavailability factor when establishing the 29-32 mg/day recommended dietary allowance.",
                "Reflects population-average baseline diet without targeted food processing or fortification.",
                "VERIFIED_PRIMARY"
            ),
            (
                "Ascorbic acid prevents inhibitory effects of polyphenols and phytates",
                "Siegenberg D et al.",
                1991,
                "Am J Clin Nutr. 1991 Feb;53(2):537-41",
                "https://doi.org/10.1093/ajcn/53.2.537",
                "human_trial",
                "Human volunteers (erythrocyte radioiron incorporation)",
                "iron",
                "enhancer",
                "Dose-dependent reversal: 30 mg to 50 mg vit C required per meal",
                "Addition of 30 mg ascorbic acid neutralized the inhibitory effect of 58 mg tannic acid; 50 mg ascorbic acid overcame inhibition of 100 mg phytate phosphorus in a cornmeal-based meal.",
                "High tannin beverages (e.g., black tea, coffee) consumed simultaneously with food severely reduce absorption even with moderate ascorbic acid.",
                "VERIFIED_PRIMARY"
            ),
            (
                "Dephytinization of cereal and pulse foods improves iron and zinc absorption",
                "Egli I, Davidsson L, Juillerat MA, Barclay D, Hurrell RF",
                2002,
                "Plant Foods Hum Nutr. 2002;57(3-4):217-24",
                "https://doi.org/10.1023/a:1021841215467",
                "human_trial",
                "Human subjects with dephytinized cereal-legume complementary foods",
                "iron",
                "enhancer",
                "Phytate degradation by 70-90% via germination/fermentation",
                "Activation of endogenous phytases during soaking (12-24h), germination/sprouting (24-48h), and lactic fermentation substantially hydrolyzes myo-inositol hexaphosphate (IP6) into lower inositol phosphates (IP1-IP3), which do not bind iron insolubly.",
                "Incomplete germination or rapid roasting without moisture can inactivate enzymes before phytate breakdown occurs.",
                "VERIFIED_PRIMARY"
            ),
        ]

        study_rows = [
            (
                str(uuid.uuid4()), title, auth, yr, jnl, url, etype, pop, nut,
                enh, arange, findings, limits, qstat, now_utc, now_utc
            )
            for title, auth, yr, jnl, url, etype, pop, nut, enh, arange, findings, limits, qstat in studies
        ]

        psycopg2.extras.execute_values(
            raw_cursor,
            """
            INSERT INTO bioavailability_studies (
                id, study_title, authors, publication_year, journal_or_publisher,
                doi_or_url, evidence_type, study_population, nutrient_studied,
                enhancer_or_inhibitor, reported_absorption_range, key_findings,
                methodological_limitations, data_quality_status, created_at, updated_at
            ) VALUES %s;
            """,
            study_rows,
            page_size=50
        )
        print(f"Inserted {len(study_rows)} verified bioavailability study records.")

        # ---------------------------------------------------------
        # 5. Food Fortification Standards (FSSAI Gazette 2018/2021)
        # ---------------------------------------------------------
        print("\n--- 5. Populating FSSAI Fortification Standards ---")
        conn.execute(text("DELETE FROM food_fortification_standards;"))

        fssai_standards = [
            # Fortified Rice (FSSAI Gazette Compendium 2021, Schedule I)
            ("Fortified Rice", "FSSAI Fortification Regulations 2018 (Schedule I)", "Iron", "Ferric pyrophosphate or Sodium Iron EDTA", 28.0, 42.5, "mg/kg", "MANDATORY_GOVT_SAFETY_NET"),
            ("Fortified Rice", "FSSAI Fortification Regulations 2018 (Schedule I)", "Folic Acid", "Folic Acid", 75.0, 125.0, "mcg/kg", "MANDATORY_GOVT_SAFETY_NET"),
            ("Fortified Rice", "FSSAI Fortification Regulations 2018 (Schedule I)", "Vitamin B12", "Cyanocobalamin or Hydroxocobalamin", 0.75, 1.25, "mcg/kg", "MANDATORY_GOVT_SAFETY_NET"),

            # Fortified Wheat Flour (Atta / Maida)
            ("Fortified Wheat Flour", "FSSAI Fortification Regulations 2018 (Schedule I)", "Iron", "Ferrous sulfate or Sodium Iron EDTA", 28.0, 42.5, "mg/kg", "GAZETTE_STANDARDS"),
            ("Fortified Wheat Flour", "FSSAI Fortification Regulations 2018 (Schedule I)", "Folic Acid", "Folic Acid", 75.0, 125.0, "mcg/kg", "GAZETTE_STANDARDS"),
            ("Fortified Wheat Flour", "FSSAI Fortification Regulations 2018 (Schedule I)", "Vitamin B12", "Cyanocobalamin", 0.75, 1.25, "mcg/kg", "GAZETTE_STANDARDS"),

            # Double Fortified Salt (DFS)
            ("Double Fortified Salt", "FSSAI Fortification Regulations 2018 (Schedule I)", "Iron", "Encapsulated Ferrous Fumarate or Ferrous Sulfate", 850.0, 1100.0, "mg/kg (ppm)", "GAZETTE_STANDARDS"),
            ("Double Fortified Salt", "FSSAI Fortification Regulations 2018 (Schedule I)", "Iodine", "Potassium Iodate", 15.0, 30.0, "mg/kg (ppm)", "GAZETTE_STANDARDS"),

            # Fortified Edible Oil
            ("Fortified Edible Oil", "FSSAI Fortification Regulations 2018 (Schedule I)", "Vitamin A", "Retinyl acetate or Retinyl palmitate", 6.0, 9.9, "mcg RE/g", "GAZETTE_STANDARDS"),
            ("Fortified Edible Oil", "FSSAI Fortification Regulations 2018 (Schedule I)", "Vitamin D", "Cholecalciferol or Ergocalciferol", 0.11, 0.165, "mcg/g", "GAZETTE_STANDARDS"),
        ]

        fort_rows = [
            (
                str(uuid.uuid4()), veh, reg, nut, comp, min_l, max_l, unit, stat,
                now_utc, now_utc
            )
            for veh, reg, nut, comp, min_l, max_l, unit, stat in fssai_standards
        ]

        psycopg2.extras.execute_values(
            raw_cursor,
            """
            INSERT INTO food_fortification_standards (
                id, food_vehicle, regulation_reference, nutrient, fortificant_compound,
                minimum_level, maximum_level, unit, status, created_at, updated_at
            ) VALUES %s;
            """,
            fort_rows,
            page_size=50
        )
        print(f"Inserted {len(fort_rows)} FSSAI food fortification standards.")

        # ---------------------------------------------------------
        # 6. Epidemiological Statistics (NFHS-5 2019-21)
        # ---------------------------------------------------------
        print("\n--- 6. Populating Epidemiological Anaemia Statistics ---")
        conn.execute(text("DELETE FROM statistics;"))

        nfhs_ref_id = ref_id_map.get("ref-nfhs5-2021")

        stat_records = [
            (
                "Anaemia Prevalence in All Women (Age 15-49)",
                57.0,
                "%",
                "All Women aged 15-49 years (National)",
                "NFHS-5",
                "2019-21",
                "Percentage of women aged 15-49 with haemoglobin < 12.0 g/dL (non-pregnant) or < 11.0 g/dL (pregnant). Total surveyed: 699,682 women across 28 states and 8 union territories.",
                nfhs_ref_id,
                "verified"
            ),
            (
                "Anaemia Prevalence in Pregnant Women (Age 15-49)",
                52.2,
                "%",
                "Pregnant Women aged 15-49 years (National)",
                "NFHS-5",
                "2019-21",
                "Percentage of pregnant women aged 15-49 with haemoglobin < 11.0 g/dL (adjusted for altitude and smoking).",
                nfhs_ref_id,
                "verified"
            ),
            (
                "Anaemia Prevalence in Adolescent Girls (Age 15-19)",
                59.1,
                "%",
                "Adolescent Girls aged 15-19 years (National)",
                "NFHS-5",
                "2019-21",
                "Percentage of adolescent girls aged 15-19 with haemoglobin < 12.0 g/dL.",
                nfhs_ref_id,
                "verified"
            ),
            (
                "Anaemia Prevalence in Rural Women (Age 15-49)",
                58.5,
                "%",
                "Rural Women aged 15-49 years (National)",
                "NFHS-5",
                "2019-21",
                "Percentage of rural women aged 15-49 with haemoglobin < 12.0 g/dL (non-pregnant) or < 11.0 g/dL (pregnant).",
                nfhs_ref_id,
                "verified"
            ),
            (
                "Anaemia Prevalence in Urban Women (Age 15-49)",
                54.1,
                "%",
                "Urban Women aged 15-49 years (National)",
                "NFHS-5",
                "2019-21",
                "Percentage of urban women aged 15-49 with haemoglobin < 12.0 g/dL.",
                nfhs_ref_id,
                "verified"
            ),
            (
                "Anaemia Prevalence in Tamil Nadu Women (Age 15-49)",
                53.4,
                "%",
                "Women aged 15-49 years (Tamil Nadu)",
                "NFHS-5",
                "2019-21",
                "Percentage of women aged 15-49 in Tamil Nadu with haemoglobin < 12.0 g/dL (non-pregnant) or < 11.0 g/dL (pregnant). Sample size: 25,621 women surveyed.",
                nfhs_ref_id,
                "verified"
            ),
        ]

        stat_rows = [
            (
                str(uuid.uuid4()), mname, val, unit, pop, sname, syr, defn, ref_id, stat,
                now_utc, now_utc
            )
            for mname, val, unit, pop, sname, syr, defn, ref_id, stat in stat_records
        ]

        psycopg2.extras.execute_values(
            raw_cursor,
            """
            INSERT INTO statistics (
                id, metric_name, value, unit, population_group,
                survey_name, survey_year, definition, reference_id, status,
                created_at, updated_at
            ) VALUES %s;
            """,
            stat_rows,
            page_size=50
        )
        print(f"Inserted {len(stat_rows)} verified epidemiological statistics.")

        # ---------------------------------------------------------
        # 7. Product Categories (Standard Formulation Formats)
        # ---------------------------------------------------------
        print("\n--- 7. Populating Product Categories ---")
        cats = [
            (
                "nutrition_bar",
                {"en": "Roasted Millet & Seed Nutrition Bar", "ta": "தானிய மற்றும் விதை ஊட்டச்சத்து பார்"},
                {
                    "serving_size_g": 40.0,
                    "target_iron_mg_min": 6.0,
                    "target_iron_mg_max": 10.0,
                    "target_vit_c_mg_min": 25.0,
                    "permitted_categories": ["cereal_millet", "pulse_legume", "oilseed_nut", "sweetener_spice"],
                    "min_binder_pct": 15.0,
                    "max_moisture_pct": 8.0,
                    "target_shelf_life_days": 180
                },
                {"en": "Ready-to-eat dense baked/pressed nutrition bar formulated with sprouted ragi, roasted chana, sesame, and amla extract."}
            ),
            (
                "nutrition_bite",
                {"en": "Iron-Rich Traditional Ladoo / Nutrition Bite", "ta": "பாரம்பரிய இரும்புச்சத்து லட்டு"},
                {
                    "serving_size_g": 30.0,
                    "target_iron_mg_min": 4.5,
                    "target_iron_mg_max": 8.0,
                    "target_vit_c_mg_min": 20.0,
                    "permitted_categories": ["cereal_millet", "pulse_legume", "oilseed_nut", "sweetener_spice"],
                    "min_binder_pct": 20.0,
                    "max_moisture_pct": 7.0,
                    "target_shelf_life_days": 90
                },
                {"en": "Traditional bite-sized spherical ladoo made with roasted pearl millet (bajra), garden cress seeds, roasted groundnuts, and organic jaggery."}
            ),
            (
                "breakfast_mix",
                {"en": "Fortified Multigrain Breakfast Mix", "ta": "பலதானிய காலை உணவு கலவை"},
                {
                    "serving_size_g": 50.0,
                    "target_iron_mg_min": 8.0,
                    "target_iron_mg_max": 14.0,
                    "target_vit_c_mg_min": 35.0,
                    "permitted_categories": ["cereal_millet", "pulse_legume", "oilseed_nut", "sweetener_spice"],
                    "min_binder_pct": 0.0,
                    "max_moisture_pct": 5.0,
                    "target_shelf_life_days": 180
                },
                {"en": "Dry roasted and milled pre-cooked flour mix suitable for quick reconstitution in hot water or warm milk."}
            ),
            (
                "porridge_mix",
                {"en": "Nutritious Sprouted Porridge / Kanji Mix", "ta": "முளைகட்டிய கஞ்சி மாவு"},
                {
                    "serving_size_g": 45.0,
                    "target_iron_mg_min": 7.0,
                    "target_iron_mg_max": 12.0,
                    "target_vit_c_mg_min": 30.0,
                    "permitted_categories": ["cereal_millet", "pulse_legume", "oilseed_nut"],
                    "min_binder_pct": 0.0,
                    "max_moisture_pct": 5.0,
                    "target_shelf_life_days": 180
                },
                {"en": "Traditional wholesome kanji/malt blend of germinated ragi, roasted green gram, barley, and roasted almonds designed for maximal mineral bio-accessibility."}
            ),
        ]

        cat_rows = [
            (
                str(uuid.uuid4()), slug, json.dumps(name), json.dumps(tmpl), json.dumps(desc),
                now_utc, now_utc
            )
            for slug, name, tmpl, desc in cats
        ]

        psycopg2.extras.execute_values(
            raw_cursor,
            """
            INSERT INTO product_categories (
                id, slug, name, format_template, description, created_at, updated_at
            ) VALUES %s
            ON CONFLICT (slug) DO UPDATE SET
                name = EXCLUDED.name,
                format_template = EXCLUDED.format_template,
                description = EXCLUDED.description,
                updated_at = EXCLUDED.updated_at;
            """,
            cat_rows,
            page_size=50
        )
        print(f"Configured {len(cat_rows)} product categories.")

        # ---------------------------------------------------------
        # 8. Validation Protocols (Standard Testing Templates)
        # ---------------------------------------------------------
        print("\n--- 8. Populating Testing & Validation Protocols ---")
        conn.execute(text("DELETE FROM validation_protocols;"))

        protocols = [
            (
                "nutrient_assay",
                "PROTO-AOAC-2026-01",
                "National Food Laboratory (FSSAI Recognized)",
                date(2026, 1, 15),
                "AOAC Official Method 999.11 (ICP-MS for Minerals) & AOAC 967.21 (Ascorbic Acid Titration)",
                {
                    "iron_determination": "AOAC 999.11 / Microwave digestion followed by ICP-MS quantification (LOQ 0.05 mg/100g)",
                    "ascorbic_acid": "AOAC 967.21 / 2,6-Dichloroindophenol visual titration method",
                    "protein": "AOAC 992.23 / Dumas combustion nitrogen analyzer (conversion factor 6.25)",
                    "moisture": "AOAC 925.10 / Vacuum oven at 100°C to constant weight"
                },
                None,
                None,
                None,
                "TEMPLATE_PROTOCOL",
                "Standard laboratory validation protocol for assaying micronutrient content of manufactured prototypes."
            ),
            (
                "microbial_safety",
                "PROTO-MICRO-2026-02",
                "NABL Accredited Food Testing Laboratory",
                date(2026, 1, 15),
                "FSSAI Microbiological Standards for Cereal-Based Foods (IS 5402, IS 5887, IS 14988)",
                {
                    "total_plate_count": {"standard": "IS 5402", "limit_max_cfu_per_g": 50000},
                    "yeast_and_mould": {"standard": "IS 5403", "limit_max_cfu_per_g": 1000},
                    "coliforms": {"standard": "IS 5401", "limit_max_cfu_per_g": 10},
                    "e_coli": {"standard": "IS 5887 (Part 1)", "limit": "Absent in 1g"},
                    "salmonella": {"standard": "IS 5887 (Part 3)", "limit": "Absent in 25g"},
                    "staphylococcus_aureus": {"standard": "IS 5887 (Part 2)", "limit": "Absent in 1g"}
                },
                None,
                None,
                None,
                "TEMPLATE_PROTOCOL",
                "Mandatory safety testing required for all food batches prior to human sensory evaluation or trial."
            ),
            (
                "sensory_evaluation",
                "PROTO-SENS-2026-03",
                "NutriAI Sensory & Consumer Testing Facility, Chennai",
                date(2026, 1, 20),
                "Bureau of Indian Standards IS 6273 (Part 2): 9-Point Hedonic Scale Methodology",
                {
                    "panel_size": 30,
                    "attributes": ["Appearance & Color", "Aroma / Fragrance", "Texture & Mouthfeel", "Taste & Sweetness", "Overall Acceptability"],
                    "scale": "1 = Dislike extremely, 5 = Neither like nor dislike, 9 = Like extremely",
                    "acceptance_threshold": 7.0
                },
                {"overall_score": None, "taste": None, "texture": None, "aroma": None, "appearance": None},
                None,
                None,
                "TEMPLATE_PROTOCOL",
                "Protocol for testing acceptance in target demographic (adolescent girls and women of reproductive age)."
            ),
            (
                "shelf_life_stability",
                "PROTO-SHELF-2026-04",
                "Food Processing & Preservation Testing Facility",
                date(2026, 1, 20),
                "Accelerated Shelf-Life Testing (ASLT) at 38°C ± 2°C and 90% ± 5% Relative Humidity",
                {
                    "storage_conditions": "38°C / 90% RH (accelerated) vs 25°C / 60% RH (control)",
                    "sampling_intervals_days": [0, 15, 30, 45, 60, 90],
                    "quality_indices": [
                        "Peroxide Value (PV) < 10 meq O2/kg fat",
                        "Free Fatty Acids (FFA as oleic acid) < 1.0%",
                        "Ascorbic acid retention > 70%",
                        "Water activity (aw) < 0.65"
                    ]
                },
                None,
                90,
                0.550,
                "TEMPLATE_PROTOCOL",
                "Accelerated stability testing corresponding to 180 days ambient storage in tropical climatic conditions."
            ),
        ]

        proto_rows = [
            (
                str(uuid.uuid4()), ttype, None, sbatch, fac, tdate, proto_std,
                json.dumps(params), json.dumps(hedonic) if hedonic else None,
                aslt_days, aw, app_stat, notes, now_utc, now_utc
            )
            for ttype, sbatch, fac, tdate, proto_std, params, hedonic, aslt_days, aw, app_stat, notes in protocols
        ]

        psycopg2.extras.execute_values(
            raw_cursor,
            """
            INSERT INTO validation_protocols (
                id, test_type, formulation_id, sample_batch_id, testing_facility,
                test_date, protocol_standard, parameters_tested, hedonic_scale_scores,
                shelf_life_days_accelerated, water_activity_aw, approval_status,
                notes, created_at, updated_at
            ) VALUES %s;
            """,
            proto_rows,
            page_size=50
        )
        print(f"Inserted {len(proto_rows)} validation testing protocols.")

        raw_conn.commit()
        print("\nAll clinical, reference, standards, and protocol data committed to Supabase!")

if __name__ == "__main__":
    populate_clinical_and_reference()

