# NutriTrack — Engineering & Research Logbook (2026)

- **Student Author:** Alexandra Luchianciuc (Grade 12, Theoretical Lyceum "Orizont", Chișinău, Republic of Moldova)
- **Faculty Advisor:** Azamat Jauysh (`azamatjauysh@orizont.md`)
- **Project Category:** Infomatrix — Software Development / MoldSEF — Computer Science & Engineering

---

## Weekly Sprint History

| Sprint | Date Window | Milestone & Engineering Activities | Technical Evidence & Artifacts |
| :--- | :--- | :--- | :--- |
| **Sprint 1** | 2026-10-05 – 2026-10-18 | Problem framing: surveyed cost-vs-nutrition barriers for high-school & university students in Chișinău; selected Blush Pink wellness UI direction avoiding diet-culture anxiety. | `README.md`, `index.html` wireframe |
| **Sprint 2** | 2026-10-19 – 2026-11-01 | Frontend diary prototype: implemented browser `localStorage` persistence for daily food, water hydration, and weight tracking plus Chart.js trend visualizations. | `index.html`, `static/js/script.js` |
| **Sprint 3** | 2026-11-02 – 2026-11-15 | Flask backend & USDA FoodData Central integration: created `/api/search-food` and SQLite schema (`products`, `price_records`) normalizing `kg`, `g`, `L`, `ml` into MDL/kg·L. | `app.py`, `database.py` |
| **Sprint 4** | 2026-11-16 – 2026-11-29 | Initial market price data entry (`product_prices.csv`) and Soft Luxury CSS theme refinements; prepared Submission #1 repository snapshot. | `static/css/style.css`, initial `product_prices.csv` |
| **Sprint 5** | 2026-12-01 – 2026-12-14 | Formulated constrained budget-macro optimization research question; designed mathematical comparison across Cheapest-First Greedy, Nutrient-Aware Greedy, and Integer Dynamic Programming. | `optimizer.py` design spec |
| **Sprint 6** | 2026-12-15 – 2026-12-22 | **Submission #1 Review Remediation & Full-Score Hardening:** removed tracked `.env`, `nutritrack.db`, and typoed `requirment.txt`; expanded `product_prices.csv` to 34 Moldovan staples (77 supermarket offers across Kaufland, Linella, Nr.1, Metro); aligned `/api/search-food` JSON with Atwater kcal fallback; fixed CSS `@import` ordering, `macro-chart` empty state, dual-axis `weekly-chart`, Enter-key & inline validation; integrated `/api/products` and `POST /api/optimize-plan` into UI; ran `N=120` empirical benchmark & end-to-end tests. | `optimizer.py`, `research/benchmark.py`, `research/benchmark_summary.json`, `tests/verify_app.py`, `research/*.md` |

---

## Key Engineering Decisions & Lessons Learned
1. **API Security Hygiene:** Secrets must never be committed even to private student repositories; `.env` and SQLite runtime binaries belong exclusively in `.gitignore`, paired with `.env.example` for reproducible setup.
2. **Contract Consistency Between Backend & Frontend:** Normalizing USDA FoodData Central + local SQLite items on the server (`calories`, `protein_g`, `fat_g`, `carbs_g`) with client-side Atwater fallback eliminated silent lookup failures.
3. **Chart Scaling Integrity:** Plotting small daily integers (`1–5` meal entries) alongside large volumes (`1500–2500 ml` water) on a single Y-axis visually flattens the food series; dual Y-axes (`y` left, `y1` right) preserve interpretability.
4. **Algorithmic Rigor:** A naive price-only greedy baseline achieved only **42.14%** mean macro deviation across 120 test profiles, whereas constrained Integer DP reduced deviation to **1.25%** (**97.03%** error reduction) with **100.0%** budget compliance in **116.46 ms** average runtime.
