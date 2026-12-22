# NutriTrack — Research & Engineering Logbook (Template B)

- **Student Author:** Alexandra Luchianciuc (Grade 12 — Theoretical Lyceum "Orizont", Chișinău)
- **Faculty Advisor:** Azamat Jauysh (`azamatjauysh@orizont.md`)
- **Repository:** `https://github.com/alexaluchianciuc-maker/NutriTrack`
- **Note on Dates:** Every entry below strictly reflects verified Git commit milestones and laboratory runs in the repository history.

---

### Entry #1 — `2026-11-22` (Initial Prototype & UI Layout)
- **Git Evidence:** `7998a62`, `b933d9b`, `2b11877` (`alexaluchianciuc-maker`)
- **Actions Completed:** Built initial Flask app (`app.py`), Blush Pink dashboard UI (`index.html`, `static/css/style.css`), and browser `localStorage` modules (`static/js/script.js`) for Food Diary, Water Tracker, Weight Tracker, Nutrition Analytics, and Weekly Insights.
- **Bugs / Gaps Observed:** Food entries lacked styled delete buttons, `weekly-chart` mixed small food counts with `1500–2500 ml` water on one axis, Google Fonts `@import` sat at line 952, and no optimization algorithm or price database existed yet.
- **Next Step:** Design SQLite grocery pricing schema and prepare Submission #1 repository update.

### Entry #2 — `2026-12-19` (Database Schema & Submission #1 Evaluation)
- **Git Evidence:** `4cf863c` (`alexaluchianciuc-maker`); Teacher Evaluation Submission #1 (`38% / Grade 5`)
- **Actions Completed:** Added SQLite database layer (`database.py`) with normalized `price_per_kg_or_liter` calculations and initial `product_prices.csv` (`1` product: Rice, `3` rows); expanded `app.py` with USDA FoodData Central lookup.
- **Bugs / Issues Found in Review:** `/api/search-food` returned a single flat JSON object incompatible with `script.js` (`data.foods`), `.env` containing a live `USDA_API_KEY` and `nutritrack.db` were accidentally uploaded via web upload, `requirment.txt` was misspelled, `product_prices.csv` covered only 1 food, and all `research/` optimization files were absent.
- **Next Step:** Remove secrets immediately, fix search API contract, build 30+ Moldovan food dataset, implement DP optimizer, and run `N = 120` benchmark.

### Entry #3 — `2026-12-22` (Submission #2 — Full-Stack Integration & Initial Benchmark)
- **Git Evidence:** `07874f5` (`Alexandra Luchianciuc`); Teacher Re-Evaluation Submission #2 (`77% / Grade 8`)
- **Actions Completed:** Expanded `product_prices.csv` to 34 Moldovan staples (77 retail offers), created `optimizer.py` + `tests/verify_app.py` + `research/benchmark.py` (`N = 120`), integrated the **Grocery & Optimizer** UI tab, fixed CSS `@import`, dual-axis `weekly-chart`, `macro-chart` empty state, inline status messages, and `NULLS LAST` SQL queries.
- **Quantitative Observations (`run 1`):** Teacher verified all automated tests passed (`38% -> 77%`, Grade 8), but caught: (1) runtime figure mismatch (`116.46 ms` in prose vs `127.12 ms` in JSON), (2) missing `#run-optimizer` CSS rule & `"30"` vs `"34"` text in `index.html`, (3) `.env` still accessible in prior Git history commit `4cf863c`, (4) coarse `100 g` serving steps causing daily `100 g` seed/oil portions, and (5) multi-store shopping (`70.8%+`) omitting Chișinău transit fees (`6 MDL/trip`), plus missing beam-width ablation (`K ∈ {2,4,8,16}`) and formatted PDFs.
- **Next Step:** Implement realistic culinary servings, Single-Store vs. Multi-Store mode, ablation + p-value/CI stats, purge `.env` from Git history, and export competition PDFs.

### Entry #4 — `2026-12-22` (Submission #3 — Culinary Realism, Single-Store Mode, Ablation & PDF Packaging)
- **Actions Completed:**
  - Updated `optimizer.py` with realistic daily culinary steps (`15 g` oils, `25 g` nuts/seeds/butter, `50 g` cheese, `75 g` dry grains, `100 g` protein/produce) and `optimize_single_store_best()` (`0` extra transit hops).
  - Updated `app.py`, `database.py`, `index.html`, `style.css`, and `script.js` with `Single-Store vs. Multi-Store` selection, `#run-optimizer` gradient CSS button, `saveData()` `try/catch` protection, `15–1000 MDL` budget & macro bounds, and `34` food labels.
  - Executed `research/benchmark.py` (`Windows 10 AMD64, 4 CPU cores, Python 3.12.10`) across `N = 120` profiles + `K ∈ {2, 4, 8, 16}` ablation:
    - **Cheapest-First Greedy:** `43.20% ± 6.21%` macro error (`40.06 MDL`, `0.044 ms`)
    - **Nutrient-Aware Greedy:** `6.38% ± 2.44%` macro error (`46.63 MDL + 6.00 MDL` transit, `1.835 ms`)
    - **Single-Store Beam-DP (`K=8`):** **`0.77% ± 0.32%`** (`55.96 MDL`, `0.00 MDL` transit, `98.22%` reduction, `t = 76.718`, `p < 1e-12`, `d = 7.003`)
    - **Multi-Store Beam-DP (`K=8`):** **`0.77% ± 0.41%`** (`56.71 MDL + 5.40 MDL` transit, `98.22%` reduction, `t = 77.209`, `p < 1e-12`, `d = 7.048`)
  - Generated formatted PDFs (`MoldSEF_2Page_Abstract.pdf`, `MoldSEF_Visual_Annex.pdf`, `NutriTrack_Research_Paper.pdf`, `NutriTrack_A0_Poster.pdf`), created `research/PILOT_PROTOCOL.md`, and purged `.env`/`nutritrack.db` from Git history.
- **Next Step:** Collect real classmate pilot feedback & supermarket receipt URLs using `research/PILOT_PROTOCOL.md`, confirm USDA key rotation, and present live bilingual defense.
