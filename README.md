# NutriAI

Personalised, anaemia-focused food formulations for Indian girls and women aged 10–49.
NutriAI reads a blood report, checks it against WHO 2024 haemoglobin cut-offs, sets per-serving
targets from ICMR-NIN 2020 RDAs, and designs a recipe from familiar Indian ingredients with a
linear-programming optimiser. Final-year project, Rajalakshmi Institute of Technology, Chennai.

> Research prototype. NutriAI does not diagnose or treat anaemia and does not replace a doctor.
> Products and checkout are demonstrations only.

## The one rule

**Code computes every number; the AI only explains.** Targets, recipes, nutrient totals and
checks are deterministic Python. Gemini writes plain-language explanations from those facts, and
a Number Guard rejects any AI sentence containing a number that was not computed. With no AI key
the app still works and uses fixed templates in all five languages.

## Run it (Linux / macOS)

```bash
./run.sh
```

First run: checks Python 3.11+ and Node 18+, creates `backend/.env` from `.env.example`, asks for
your Supabase `DATABASE_URL` (and an optional Gemini key), installs everything, migrates and seeds
the database, then starts the API (port 8001) and web app (http://127.0.0.1:5173).
Later runs: `./run.sh --skip-install`. Stop with Ctrl+C.

Demo accounts (password `NutriAI@2026`, change it with `DEMO_PASSWORD`):
`ananya.demo@nutriai.app` (15, vegetarian, peanut allergy), `kavita.demo@nutriai.app` (28, vegan),
`sunita.demo@nutriai.app` (42, eggetarian, sesame allergy), `admin@nutriai.app` (admin).

Free Gemini key: https://aistudio.google.com/apikey. On the free tier Google may use the data
sent to it, so use sample reports (e.g. `backend/tests/fixtures/*.pdf`), not real patients'.

## How it works

1. **Read report** – PDFs are parsed directly using the report's own reference ranges; photos are
   read by Gemini. Values not grounded in the text are flagged, and the user confirms every value.
2. **Safety check** – WHO 2024 Hb cut-offs by age group and pregnancy stage; ferritin (WHO 2020,
   inflammation-adjusted with CRP), Mentzer index for possible thalassaemia trait, B12, folate,
   MCV, RDW. Severe anaemia blocks recipes and refers to a doctor; non-iron patterns lower the
   iron target and ask for medical review.
3. **Targets** – ICMR-NIN 2020 RDA for the life stage. One serving gives 15–30 % of the daily iron
   RDA with vitamin C at ≥ 2:1 molar ratio; HFSS caps on added sugar, saturated fat and sodium.
4. **Optimise** – SciPy HiGHS LP with hard constraints (iron range, vitamin C pairing, HFSS caps,
   energy, budget, allergens, diet, texture) and soft goals (folate, B12, calcium, protein).
   Three strategies: balanced, lowest cost, best absorption. Infeasible requests return a reason
   (e.g. minimum budget needed).
5. **Validate** – totals recomputed from final grams and every rule rechecked; absorbable iron
   estimated from vitamin C ratio and phytate load.
6. **Explain** – English, Tamil, Hindi, Telugu or Malayalam.

## Project layout

```
backend/   FastAPI, SQLAlchemy (async), Alembic, seed data, tests
  app/services/assessment   WHO/ICMR rules and evaluator
  app/services/formulation  candidates, LP optimiser, validator, bioavailability, ranking
  app/services/ocr          report extraction and normalisation
  app/services/llm          Gemini client, Number Guard, explanations, assistant
frontend/  React 18, Vite, TypeScript, Tailwind, TanStack Query, i18next
  src/locales               generated from scripts/i18n/*.py (npm run i18n:build)
run.sh     one-command setup and start
```

## Checks

```bash
cd backend && .venv/bin/pytest -q        # needs a database with migrations + seed applied
cd frontend && npm run check             # translations, types, tests
```

## Data and limits

Ingredient profiles are drafts based on IFCT 2017 and need verification. Adult-woman RDAs are
verified against ICMR-NIN 2020; adolescent, pregnancy and lactation values are marked
"pending verification" in the app until the project guide confirms them. Translations are drafts
for native-speaker review. Recipes have not been lab-tested or tested in people.

Team: Kaviyashree P, Kaviya P, Jagathrakshakan V E · Guide: Prof. Malathi M, ECE.
