# MoldSEF / Infomatrix Scientific Abstract (Anexa 2 — Strict 2-Page Format)

> **Formatting Specification (Anexa 2):** 2 pages A4 maximum (plus 1-page Visual Annex in `research/VISUAL_ANNEX.md`), Times New Roman 12 pt, 1.5 line spacing, 2 cm margins when exported to `.docx`/`.pdf`.

---

**Project Title:** NutriTrack: Budget-Constrained Nutritional Optimization Using Moldovan Supermarket Telemetry and Integer Dynamic Programming  
**Student Author:** Alexandra Luchianciuc (Grade 12)  
**Institution:** Theoretical Lyceum "Orizont", Chișinău, Republic of Moldova  
**Scientific Supervisor:** Azamat Jauysh (`azamatjauysh@orizont.md`)  
**Competition Track:** Software Development (Infomatrix) / Computer Science & Applied Engineering (MoldSEF)

---

### 1. Problem Statement & Motivation
Balanced daily nutrition is particularly difficult for high-school and university students managing fixed household allowances. Commercial nutrition trackers suffer from three structural limitations in Eastern European contexts: (1) they expose aggressive deficit warnings that discourage consistent logging; (2) they depend exclusively on foreign branded food catalogs while ignoring local retail pricing; and (3) they monitor intake retrospectively instead of computing actionable daily food baskets within a strict Moldovan Leu (MDL) budget. In practice, students optimizing purely for lowest price default to calorie-dense refined starches and fats, creating significant protein and micronutrient deficits despite spending money daily.

### 2. Engineering Objectives & Hypothesis
The engineering objective of **NutriTrack** is to combine a privacy-preserving, non-judgmental wellness journal with an algorithmic meal-basket optimizer grounded in local Chișinău supermarket pricing (`product_prices.csv`).  
**Research Hypothesis:** Across $N = 120$ deterministically seeded synthetic user profiles covering low (45–75 MDL), medium (76–115 MDL), and high (116–160 MDL) daily budgets, a Constrained Integer Dynamic Programming (Multi-Choice Budget Knapsack) optimizer will reduce mean normalized macronutrient deviation by $\ge 20\%$ compared to a naive Cheapest-First Greedy baseline, while maintaining $100\%$ daily budget compliance and sub-second execution latency.

### 3. System Architecture & Algorithmic Core
NutriTrack uses a modular full-stack architecture:
- **Client Layer (`index.html`, `static/js/script.js`, `static/css/style.css`):** Single-page web interface storing personal food, hydration, and weight logs exclusively in browser `localStorage` for user privacy. Interactive dual-axis habit charts (`Chart.js`) separate discrete meal entry counts (`1–5/day`) from hydration volume (`0–3000 ml/day`).
- **API & Data Layer (`app.py`, `database.py`):** Flask REST backend combining live USDA FoodData Central queries (`/api/search-food`) with normalized nutrient contracts (supporting standard Energy and Atwater factors) alongside a SQLite database storing **34 Moldovan staple foods** and **77 retail offer rows** from Kaufland, Linella, Supermarket Nr.1, and Metro Cash & Carry, each normalized to `MDL/kg` or `MDL/L`.
- **Optimization Engine (`optimizer.py`):** Formulates daily basket selection as a Multi-Choice Bounded Knapsack problem. Given $M = 34$ items partitioned into standardized 100 g servings ($q_i \in \{0, \dots, q_i^{\max}\}$), cost $c_i$ (`MDL/100g`), daily budget $B$, and target vector $\mathbf{T} = (T_{\text{kcal}}, T_{\text{P}}, T_{\text{F}}, T_{\text{C}})$, the solver minimizes Normalized Macro Deviation:
  $$\Delta_{\text{macro}}(\mathbf{q}) = \frac{100}{4} \sum_{k \in \{\text{kcal, P, F, C}\}} \frac{|A_k(\mathbf{q}) - T_k|}{T_k} \quad \text{subject to} \quad \sum_{i=1}^{M} c_i q_i \le B.$$
  Three algorithms are implemented and exposed in `POST /api/optimize-plan`:
  1. **Cheapest-First Greedy Baseline:** Iteratively adds the lowest `cost_per_100g` item up to its serving cap until budget or energy saturation.
  2. **Nutrient-Aware Greedy Heuristic:** Greedily selects the serving maximizing $\Delta_{\text{err}} / \max(0.25, c_i)$ at each step.
  3. **Constrained Integer Dynamic Programming:** Discretizes budget into $1.0\text{ MDL}$ integer bins and evaluates items sequentially while preserving the top-$K$ ($K=8$) Pareto macro-balance states per budget bin.

### 4. Empirical Evaluation ($N = 120$ Profiles)
Executing `python research/benchmark.py` (seed `42`, evaluating all 34 priced staples across balanced, high-protein, and active-carb macro profiles) yielded the following verified empirical metrics:

| Algorithm | Macro Deviation Mean $\pm$ SD (%) | Median / Min–Max (%) | Mean Cost (MDL) | Budget Compliance (%) | Mean / Max Runtime (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Cheapest-First Greedy** | $42.14 \pm 6.87$ | $42.05$ ($28.40$–$54.82$) | $39.33$ | $100.0\%$ | $0.037 / 0.074$ |
| **Nutrient-Aware Greedy** | $9.69 \pm 5.28$ | $8.18$ ($2.88$–$23.81$) | $48.33$ | $100.0\%$ | $1.096 / 1.760$ |
| **Integer DP (Proposed)** | **$1.25 \pm 1.04$** | **$0.87$ ($0.39$–$5.91$)** | **$55.19$** | **$100.0\%$** | $116.460 / 446.119$ |

Across all $N = 120$ profiles, Constrained Integer DP achieved a **97.03% relative reduction** in macro deviation versus Cheapest-First Greedy (paired $t = 65.015$, Cohen's $d = 5.935$) and an **87.10% reduction** versus Nutrient-Aware Greedy (paired $t = 16.991$, Cohen's $d = 1.551$). Disaggregated by budget tier, Integer DP lowered deviation from $39.89\%$ to **$1.95\%$** on tight low budgets ($45$–$75\text{ MDL}$), from $42.48\%$ to **$1.05\%$** on medium budgets ($76$–$115\text{ MDL}$), and from $44.04\%$ to **$0.75\%$** on high budgets ($116$–$160\text{ MDL}$). Worst-case latency remained $446.12\text{ ms}$, well within real-time interactive thresholds.

### 5. Limitations, Ethical Considerations & Conclusion
The benchmark utilizes synthetic user profiles and bundled local retail observations (`2026-12-19` snapshot); it does not replace clinical dietary counseling or automated live supermarket scraping. Personal entries stay locally in the user's browser, and API credentials remain strictly isolated in untracked `.env` configuration. Overall, NutriTrack confirms the research hypothesis by a wide margin ($97.03\%$ vs. the $20\%$ threshold), demonstrating how domain-specific integer optimization turns local Moldovan supermarket price data into balanced, affordable meal plans.
