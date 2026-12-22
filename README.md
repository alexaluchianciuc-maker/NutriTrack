# NutriTrack

**Author:** Alexandra Luchianciuc (Grade 12, Theoretical Lyceum "Orizont", Chișinău)  
**Advisor:** Azamat Jauysh (`azamatjauysh@orizont.md`)

NutriTrack is a local-first nutrition journal and Moldovan grocery budget optimizer. It records food, water, and weight privately in the browser, combines live USDA FoodData Central food lookups with 34 local staple foods across 4 Chișinău supermarket chains (77 price observations in SQLite), and compares three constrained daily meal-basket optimization algorithms.

## Run Locally

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and add your own USDA FoodData Central API key (`USDA_API_KEY=...`). Never commit `.env` or runtime `.db` files.
5. Start the application:
   ```bash
   python app.py
   ```
   Then open `http://127.0.0.1:5000` in your browser.

> Without a `USDA_API_KEY`, the dashboard, personal diary, local 34-product Moldovan food search, supermarket price table, and budget meal optimizer all continue to function normally.

## Research Question, Hypothesis & Measured Findings

- **Question:** Can a constrained Integer Dynamic Programming meal-basket optimizer significantly reduce daily macronutrient deviation compared to a greedy lowest-cost baseline while respecting a strict student budget in Moldovan Lei (MDL)?
- **Hypothesis:** Across $N = 120$ seeded profiles spanning Low (`45–75 MDL`), Medium (`76–115 MDL`), and High (`116–160 MDL`) daily budgets, Integer Dynamic Programming will reduce mean normalized macro deviation by at least $20\%$ versus Cheapest-First Greedy with $100\%$ budget compliance.
- **Measured Results (`python research/benchmark.py`):**
  - **Cheapest-First Greedy:** `42.14% ± 6.87%` mean macro deviation (`39.33 MDL` avg cost, `0.037 ms`)
  - **Nutrient-Aware Greedy:** `9.69% ± 5.28%` mean macro deviation (`48.33 MDL` avg cost, `1.096 ms`)
  - **Constrained Integer DP (Proposed):** **`1.25% ± 1.04%`** mean macro deviation (`55.19 MDL` avg cost, `100.0%` budget compliance, `116.46 ms` mean runtime)
  - **Relative Error Reduction:** **`97.03%`** vs. Cheapest-First Greedy (`t = 65.015`, Cohen's `d = 5.935`) and **`87.10%`** vs. Nutrient-Aware Greedy (`t = 16.991`, Cohen's `d = 1.551`).

## Architecture

```mermaid
flowchart LR
  Browser["HTML / CSS / JavaScript<br/>(Blush Wellness UI + Dual-Axis Charts)"] -->|REST JSON| Flask["Flask Application<br/>(app.py)"]
  Browser -->|localStorage: personal diary| Store["User Browser"]
  Flask -->|"/api/search-food"| USDA["USDA FoodData Central API"]
  Flask <-->|"Local Products & Unit Prices"| SQLite[("SQLite Database")]
  CSV["product_prices.csv (34 foods, 77 offers)"] --> SQLite
  Flask <-->|"3-Method Basket Solver"| Opt["optimizer.py"]
  Bench["research/benchmark.py"] --> Results["research/benchmark_summary.json & SVG"]
```

## Research & Verification Package

- [Two-Page Scientific Abstract (Anexa 2)](research/ABSTRACT.md)
- [1-Page Visual Annex & Benchmark Chart](research/VISUAL_ANNEX.md)
- [Moldovan Economic Benefit Analysis (MDL / EUR)](research/ECONOMIC_ANALYSIS.md)
- [Weekly Engineering & Research Logbook](research/LOGBOOK.md)
- [Scientific Bibliography](research/BIBLIOGRAPHY.md)
- [A0 Poster Layout & 3-Minute Defense Script](research/POSTER_AND_DEFENSE.md)
- [Reproducible Benchmark Runner (N=120)](research/benchmark.py)
- [Automated Backend & Asset Verification Suite](tests/verify_app.py)

## Data Ethics & Responsible AI Disclosure

- **Nutrition Reference:** USDA FoodData Central API (public domain / CC0) with Atwater energy normalization and local Chișinău catalog fallbacks.
- **Retail Price Dataset:** `product_prices.csv` captures point-in-time (`2026-12-19`) retail price snapshots across Kaufland, Linella, Supermarket Nr.1, and Metro Cash & Carry normalized to `MDL/kg` or `MDL/L`; prices are illustrative observations and not live commercial offers.
- **Privacy & Health Disclaimer:** Food, hydration, and weight logs remain solely in browser `localStorage`. NutriTrack is an educational engineering prototype and not medical or clinical dietary advice.
- **Responsible AI Usage:** Generative AI assistance was used solely for debugging review, CSS/JS bug remediation, and structuring research benchmark documentation (`research/benchmark.py`, `optimizer.py`, and Markdown reports). All algorithms, datasets, and test assertions were independently executed, reviewed, and verified locally by the author (`tests/verify_app.py` and `research/benchmark.py`).
