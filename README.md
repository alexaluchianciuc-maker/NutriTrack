# NutriTrack

NutriTrack is a local-first nutrition and grocery affordability journal. It records food, water and weight in the browser, obtains food composition from USDA FoodData Central, and compares local grocery prices stored in SQLite.

## Run locally

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment: `python -m venv .venv`.
3. Install dependencies: `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env` and add a USDA FoodData Central API key.
5. Start the app with `python app.py`, then open `http://127.0.0.1:5000`.

Without an API key, the dashboard and locally stored entries work, while USDA search displays a clear configuration error. Set `FLASK_DEBUG=1` only for local development.

## Research question and hypothesis

**Question:** Can an integer nutrient and budget optimizer produce lower nutrient deviation than a greedy lowest-cost baseline while staying within a student's daily food budget?

**Hypothesis:** Across 120 seeded synthetic profiles, the integer optimizer will reduce mean absolute macro deviation by at least 20% versus the greedy price-only baseline while keeping each plan within its budget. This is a hypothesis to test, not a pre-claimed result. Run `python research/benchmark.py` to generate the actual measurements.

The benchmark compares (1) cheapest-first greedy, (2) nutrient-aware greedy, and (3) a deterministic integer dynamic-programming optimizer. It evaluates budget compliance, normalized macro deviation and runtime. The 120 profiles are synthetic, so results demonstrate algorithm behavior and do not establish clinical effectiveness or represent real students.

## Architecture

```mermaid
flowchart LR
  Browser[HTML / CSS / JavaScript] -->|REST JSON| Flask[Flask application]
  Browser -->|localStorage: personal diary| Store[User browser]
  Flask -->|search request| USDA[USDA FoodData Central API]
  Flask --> SQLite[(SQLite product and price data)]
  CSV[product_prices.csv] --> SQLite
  Research[benchmark.py] --> CSVout[benchmark_results.csv and summary]
```

## Data and responsible use

- Nutrition facts: USDA FoodData Central API. FoodData Central data are generally released as public domain / CC0; retain source identifiers and verify the current dataset terms before redistributing data.
- Grocery prices: bundled illustrative local dataset. Prices are sample observations, can become stale, and are not live offers. See `research/ECONOMIC_ANALYSIS.md`.
- Chart rendering: Chart.js, MIT License, loaded from jsDelivr CDN.
- Personal diary entries remain in browser localStorage. Do not use a shared/public device for sensitive personal records.
- This is a record-keeping and research prototype, not medical advice, a diet prescription, or a substitute for a qualified clinician. Nutrition values depend on the selected USDA food record and serving estimate.

## Research package

- [Two-page abstract draft](research/ABSTRACT.md)
- [Economic benefit analysis](research/ECONOMIC_ANALYSIS.md)
- [Five-source bibliography](research/BIBLIOGRAPHY.md)
- [Weekly logbook template](research/LOGBOOK.md)
- [Experiment runner](research/benchmark.py)

Replace every bracketed placeholder in the abstract and logbook with verified project dates, actual team members, and measured outputs before submission. The local Git executable was unavailable during preparation, so commit history and team-attributed commits must be created by the team.

## Team roles

- **Role A — Technical & Algorithm Lead:** owns application logic, benchmark implementation, datasets and reproducibility records.
- **Role B — Research, UI/UX & Economics Lead:** owns research question, literature review, interface review, price evidence and poster/defense narrative.

Enter actual student names and contribution dates in the logbook; do not claim contributions that did not occur.
