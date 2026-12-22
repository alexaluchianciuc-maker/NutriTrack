# MoldSEF / Infomatrix Scientific Abstract (Anexa 2 — Strict 2-Page Format)

> **Exported Deliverable:** Formatted 2-page A4 PDF (Times New Roman 12 pt, 1.5 line spacing, 2 cm margins) at [`research/MoldSEF_2Page_Abstract.pdf`](MoldSEF_2Page_Abstract.pdf) paired with the 1-page Visual Annex PDF at [`research/MoldSEF_Visual_Annex.pdf`](MoldSEF_Visual_Annex.pdf).

---

**Project Title:** NutriTrack: Budget-Constrained Nutritional Optimization Using Moldovan Supermarket Telemetry and Beam-Search Dynamic Programming  
**Author:** Alexandra Luchianciuc (Grade 12 — Solo Author, Pending Advisor Confirmation for Competition Registration)  
**Institution:** Theoretical Lyceum "Orizont", Chișinău, Republic of Moldova  
**Scientific Advisor:** Azamat Jauysh (`azamatjauysh@orizont.md`)  
**Track:** Software Development (Infomatrix) / Computer Science & Applied Engineering (MoldSEF)

---

### 1. Problem Statement & Motivation
Balanced daily nutrition poses an acute optimization challenge for secondary-school and university students operating on fixed daily food allowances. Existing nutrition trackers suffer from three structural limitations in Moldova: (1) punitive deficit UI nudges that drive user churn; (2) dependence on foreign food catalogs without Moldovan Leu (`MDL/kg` or `MDL/L`) retail unit prices; and (3) passive post-hoc calorie logging instead of constructive meal-basket planning. Without mathematical balancing, lowest-cost grocery shopping defaults heavily to refined grains and fats, severely under-delivering protein. Furthermore, overly coarse `100 g` optimization increments produce culinary unrealistic recommendations (e.g., `100 g` of cooking oil or sunflower seeds daily), while cross-store baskets overlook urban public transit fares (`6 MDL/trip` in Chișinău).

### 2. Engineering Objectives & Hypothesis
**NutriTrack** pairs a privacy-first wellness journal (`localStorage`) with a multi-store grocery index (`product_prices.csv`: **34 Moldovan staples, 77 retail offers** across Kaufland, Linella, Nr.1, and Metro normalized to `MDL/kg` or `MDL/L`) and a realistic culinary optimizer (`optimizer.py`).  
**Research Hypothesis:** Across $N = 120$ deterministic profiles spanning Low (`45–75 MDL`), Medium (`76–115 MDL`), and High (`116–160 MDL`) daily budgets, a Constrained **Beam-Search Dynamic Programming (Beam-DP)** heuristic (`K = 8`) with realistic culinary portioning (`15 g` oils, `25 g` nuts/seeds/butter, `50 g` cheese, `75 g` dry grains, `100 g` proteins/produce) will reduce normalized macronutrient deviation by $\ge 20\%$ compared to a Cheapest-First Greedy baseline while keeping $100\%$ budget compliance. We further hypothesize that a **Single-Store Beam-DP** mode eliminates `6 MDL/hop` urban transit penalties with negligible macro accuracy loss.

### 3. System Architecture & Algorithmic Core
- **Frontend & API (`index.html`, `static/js/script.js`, `static/css/style.css`, `app.py`, `database.py`):** Flask REST API uniting SQLite retail telemetry with USDA FoodData Central queries (Energy and Atwater factors) behind an accessible Blush Wellness UI featuring dual-axis habit charts (`y` meals, `y1` ml water), single-store filtering, and strict server/client input bounds (`15–1000 MDL`, non-negative macros).
- **Beam-Search Dynamic Programming Heuristic (`optimizer.py`):** Models daily planning as a Bounded Multi-Choice Budget Knapsack. Budget is discretized into $B = \lfloor\text{budget}\rceil$ bins of $1.0\text{ MDL}$, processing $M = 34$ items sorted by nutrient-cost density (`(protein + 0.05*kcal) / cost_per_serving`). Rather than retaining exponential Pareto frontiers, each budget bin is pruned to the top $K = 8$ partial states minimizing Normalized Macro Deviation:
  $$\Delta_{\text{macro}}(\mathbf{q}) = \frac{100}{4}\sum_{k \in \{\text{kcal, P, F, C}\}} \frac{|A_k(\mathbf{q}) - T_k|}{T_k}, \quad \text{s.t. } \sum_{i=1}^M c_i q_i \le B_{\text{MDL}}, \; q_i \in \{0,\dots,q_i^{\max}\}.$$
  Because of top-$K$ pruning and greedy item ordering, Beam-DP is a deterministic **polynomial-time heuristic** ($O(M \cdot B \cdot K \cdot q_{\max})$) rather than a globally exact integer solver.

### 4. Empirical Evaluation, Ablation & Statistical Validation ($N = 120$)
Executed via `python research/benchmark.py` (seed `42`) on **Windows 10 AMD64, 4 CPU cores, Python 3.12.10** (`research/benchmark_summary.json`):

| Method | Macro Dev. Mean ± SD (%) | 95% CI (%) | Mean Cost / Transit (MDL) | Multi-Store (%) | Compliance | Runtime Mean / Max (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Cheapest-First Greedy** | $43.20 \pm 6.21$ | $[42.08, 44.32]$ | $40.06$ / $0.00$ | $0.0\%$ | $100.0\%$ | $0.044 / 0.145$ |
| **Nutrient-Aware Greedy** | $6.38 \pm 2.44$ | $[5.94, 6.82]$ | $46.63$ / $+6.00$ | $100.0\%$ | $100.0\%$ | $1.835 / 3.714$ |
| **Single-Store Beam-DP ($K=8$)** | **$0.77 \pm 0.32$** | **$[0.72, 0.83]$** | **$55.96$ / $0.00$** | **$0.0\%$** | **$100.0\%$** | $278.960 / 982.831$ |
| **Multi-Store Beam-DP ($K=8$)** | **$0.77 \pm 0.41$** | **$[0.70, 0.85]$** | $56.71$ / $+5.40$ | $90.0\%$ | $100.0\%$ | $147.044 / 314.137$ |

- **Hypothesis & Significance Testing:** Multi-Store Beam-DP reduced macro deviation by **98.22%** vs. Cheapest-First Greedy (paired diff $42.427\%$, 95% CI $[41.339, 43.515]$, $t = 77.209$, $p < 1\times 10^{-12}$, Cohen's $d = 7.048$) and by **87.93%** vs. Nutrient-Aware Greedy (diff $5.606\%$, $t = 26.675$, $p < 1\times 10^{-12}$, $d = 2.435$). Single-Store Beam-DP achieved identical **98.22%** reduction ($t = 76.718$, $p < 1\times 10^{-12}$, $d = 7.003$). Comparing Multi-Store vs. Single-Store showed **no statistically significant accuracy gap** (diff $0.001\%$, 95% CI $[-0.046, 0.048]$, $t = 0.045$, $p = 0.9639$), while Single-Store saves **$5.40\text{ MDL/day}$** in Chișinău transit.
- **Beam-Width Ablation ($K \in \{2,4,8,16\}$):** Mean macro deviation improves monotonically from $1.41\%$ ($34.81\text{ ms}$) at $K=2$, $1.01\%$ ($79.43\text{ ms}$) at $K=4$, **$0.77\%$ ($188.36\text{ ms}$)** at $K=8$, to $0.63\%$ ($330.92\text{ ms}$) at $K=16$. Runtime scales linearly across Low ($118.62\text{ ms}$), Medium ($185.75\text{ ms}$), and High ($260.70\text{ ms}$) budgets at $K=8$, establishing $K=8$ as the optimal speed–accuracy knee.

### 5. Limitations & Conclusion
The `N = 120` evaluation relies on synthetic profiles and static retail snapshots (`2026-12-19`), requiring ongoing price-receipt updates and a live classmate usability pilot (`research/PILOT_PROTOCOL.md`). Empirically, realistic culinary portioning paired with Single-Store Beam-Search DP achieves sub-1% macro accuracy within Moldovan student budgets while eliminating multi-store travel overhead.
