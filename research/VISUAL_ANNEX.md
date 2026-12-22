# NutriTrack — 1-Page Visual Annex (Anexa 2 Companion)

> **Usage:** Attach as the single permitted Visual Annex page following the 2-page `ABSTRACT.md`.

---

## 1. Empirical Algorithm Benchmark (`N = 120` Profiles)

![NutriTrack Empirical Benchmark Chart](benchmark_chart.svg)

### Budget-Tier Macro Deviation Breakdown (Measured via `research/benchmark.py`)

| Daily Budget Tier | Cheapest-First Greedy | Nutrient-Aware Greedy | Integer DP (Proposed) | Relative Gain vs. Baseline |
| :--- | :---: | :---: | :---: | :---: |
| **Low (`45–75 MDL`)** | 39.89% | 8.30% | **1.95%** | **95.11% reduction** |
| **Medium (`76–115 MDL`)** | 42.48% | 8.24% | **1.05%** | **97.53% reduction** |
| **High (`116–160 MDL`)** | 44.04% | 12.51% | **0.75%** | **98.30% reduction** |

---

## 2. Full-Stack System & Optimization Pipeline

```mermaid
flowchart LR
    U["User Browser<br/>(Blush UI + localStorage Diary)"]
    API["Flask REST API<br/>(app.py)"]
    USDA["USDA FoodData Central<br/>(/api/search-food)"]
    DB[("SQLite DB<br/>34 Products · 77 Retail Offers")]
    DP["Integer DP Solver<br/>(optimizer.py · ~116 ms)"]

    U -->|"Search query / log grams"| API
    U -->|"Budget (MDL) + Macro targets"| API
    API -->|"Normalized kcal / P / F / C"| U
    API <-->|"Live API (env-secured key)"| USDA
    API <-->|"Best MDL/kg & Store Queries"| DB
    DB -->|"Normalized 100g servings"| DP
    DP -->|"3-Method Basket Comparison"| API
```

---

## 3. Reproducibility & Automated Test Summary
- **Benchmark Dataset:** `research/benchmark_results.csv` (120 rows) and `research/benchmark_summary.json`
- **Verified Smoke Suite (`tests/verify_app.py`):** Confirms Flask HTTP 200 routing, 34 priced products across 4 retail chains, normalized `/api/search-food` output (`Chicken` lookup), 3-method `POST /api/optimize-plan` response (`100%` budget compliance), single top-line CSS `@import`, zero blocking `alert()`/`confirm()` calls, and dual-axis `weekly-chart` (`y` + `y1`).
