# NutriTrack: Budget-Constrained Nutritional Optimization Using Moldovan Supermarket Telemetry and Beam-Search Dynamic Programming

**Author:** Alexandra Luchianciuc (Grade 12)  
**Institution:** Theoretical Lyceum "Orizont", Chișinău, Republic of Moldova  
**Advisor:** Azamat Jauysh (`azamatjauysh@orizont.md`)  
**Full Research Paper PDF:** [`research/NutriTrack_Research_Paper.pdf`](NutriTrack_Research_Paper.pdf)

---

## Abstract
Students and budget-constrained households in the Republic of Moldova rarely have decision-support tools that optimize daily macronutrient balance directly against local supermarket pricing. We present **NutriTrack**, a full-stack web application combining privacy-preserving personal diary persistence (`localStorage`), USDA FoodData Central search with Atwater energy normalization, and a 34-staple, 77-offer Chișinău grocery price index (`product_prices.csv`). Framing daily food selection as a Bounded Multi-Choice Budget Knapsack problem with realistic culinary portioning (`15 g` oils, `25 g` nuts/seeds/butter, `50 g` dairy fats, `75 g` dry grains, `100 g` protein/produce), we benchmark four planning strategies across $N = 120$ deterministic profiles: Cheapest-First Greedy, Nutrient-Aware Greedy, Single-Store Beam-Search Dynamic Programming (`K = 8`), and Multi-Store Beam-Search DP (`K = 8`). On Windows 10 AMD64 (4 cores, Python 3.12.10), Single-Store Beam-DP reduces mean normalized macronutrient deviation from `43.20% ± 6.21%` to **`0.77% ± 0.32%`** (**98.22% reduction**, paired $t = 76.718$, $p < 10^{-12}$, Cohen's $d = 7.003$) at `100.0%` budget compliance, while matching Multi-Store Beam-DP (`0.77% ± 0.41%`, $p = 0.9639$) and eliminating `5.40 MDL/day` (`~162 MDL/month`) in urban transit overhead.

---

## 1. Introduction & Problem Context
Commercial dietary tools (MyFitnessPal Premium `~1,440 MDL/year`, Cronometer Gold `~990 MDL/year`, Yazio Pro `~675–869 MDL/year`) evaluate intake retrospectively and assume foreign retail ecosystems. When a student with a daily budget $B \in [45, 160]\text{ MDL}$ tries to cut costs manually, minimizing price per 100 g over-selects cheap refined carbohydrates and starves daily protein. Moreover, unit-price opacity across varying package sizes (`180 g`, `400 g`, `900 ml`, `1 kg`) masks an observed **`8.51%`** mean price spread across Kaufland, Linella, Nr.1, and Metro Cash & Carry.

## 2. System Design & Data Pipeline
1. **Unit-Normalized Supermarket Telemetry (`database.py`):** SQLite `products` and `price_records` normalize `kg`, `g`, `L`, and `ml` into comparable `MDL/kg` or `MDL/L` offers (`NULL`-safe sorting).
2. **Unified Food Lookup (`app.py`, `static/js/script.js`):** `/api/search-food` returns local catalog foods alongside live USDA FoodData Central results supporting `"Energy"`, `"Energy (Atwater General Factors)"`, and `"Energy (Atwater Specific Factors)"`.
3. **Resilient UI/UX (`index.html`, `static/css/style.css`):** Line-1 font `@import`, dual-axis (`y` entries vs. `y1` ml water) weekly charts, per-date macro empty-state logic, non-blocking inline status alerts, quota-safe `saveData()` `try/catch`, and an interactive **Grocery & Optimizer** tab supporting Single-Store vs. Multi-Store comparison.

## 3. Optimization Formulation & Beam-Search DP Heuristic
Given $M = 34$ items with realistic serving mass $w_i \in \{15, 25, 50, 60, 75, 100\}\text{ g}$, cost $c_i$ (`MDL/serving`), maximum servings $q_i^{\max}$, daily budget $B_{\text{MDL}}$, and target vector $\mathbf{T} = (T_{\text{kcal}}, T_{\text{P}}, T_{\text{F}}, T_{\text{C}})$, we minimize Normalized Macro Deviation:
$$\Delta_{\text{macro}}(\mathbf{q}) = \frac{100}{4} \sum_{k \in \{\text{kcal, P, F, C}\}} \frac{|A_k(\mathbf{q}) - T_k|}{T_k} \quad \text{subject to} \quad \sum_{i=1}^{M} c_i q_i \le B_{\text{MDL}}.$$
In `beam_search_dp()`, items are ordered by `(protein + 0.05*kcal) / max(0.25, cost_per_serving)`. Across $B$ integer `1.0 MDL` buckets, transitions $q \in \{0, \dots, q_i^{\max}\}$ are expanded and pruned per bin to the top $K = 8$ partial states sorted by partial loss. Because pruning keeps $K$ states per bin and depends on item traversal order, `beam_search_dp()` is a **polynomial-time heuristic** ($O(M \cdot B \cdot K \cdot q_{\max})$) rather than an exact exponential solver.

## 4. Empirical Results & Ablation Study (`N = 120`)
- **Primary Comparison:**
  - Cheapest-First Greedy: `43.20% ± 6.21%` (`95% CI [42.08, 44.32]`), `40.06 MDL`, `0.044 ms`
  - Nutrient-Aware Greedy: `6.38% ± 2.44%` (`95% CI [5.94, 6.82]`), `46.63 MDL + 6.00 MDL` transit, `1.835 ms`
  - Single-Store Beam-DP (`K=8`): **`0.77% ± 0.32%`** (`95% CI [0.72, 0.83]`), `55.96 MDL` (`0.00 MDL` transit), `278.960 ms` (`4` chain passes)
  - Multi-Store Beam-DP (`K=8`): **`0.77% ± 0.41%`** (`95% CI [0.70, 0.85]`), `56.71 MDL + 5.40 MDL` transit (`90.0%` multi-store), `147.044 ms`
- **Beam-Width Sensitivity (`K ∈ {2, 4, 8, 16}`):**
  - `K = 2`: `1.41% ± 0.64%` (`34.812 ms`)
  - `K = 4`: `1.01% ± 0.45%` (`79.429 ms`)
  - `K = 8`: **`0.77% ± 0.41%`** (`188.358 ms`: Low `118.62 ms`, Medium `185.75 ms`, High `260.70 ms`)
  - `K = 16`: `0.63% ± 0.28%` (`330.916 ms`: Low `200.78 ms`, Medium `324.13 ms`, High `467.84 ms`)

## 5. Economic Value, Limitations & Future Work
Single-Store Beam-DP preserves full nutritional accuracy (`p = 0.9639` vs. Multi-Store) while avoiding `6 MDL/trip` Chișinău transit penalties (`184.50 MDL/month` saved vs. Multi-Store). Limitations include static price snapshots (`2026-12-19`) and synthetic evaluation profiles; `research/PILOT_PROTOCOL.md` defines the receipt-URL audit and 5–10 classmate usability trial for live competition validation.
