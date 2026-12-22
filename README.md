# NutriTrack

**Author:** Alexandra Luchianciuc (Grade 12 — Theoretical Lyceum "Orizont", Chișinău)  
**Advisor:** Azamat Jauysh (`azamatjauysh@orizont.md`)

NutriTrack is a local-first nutrition journal and Moldovan grocery budget optimizer. It keeps daily food, water, and weight entries private in browser `localStorage`, searches both a local 34-staple Moldovan SQLite catalog (Kaufland, Linella, Supermarket Nr.1, Metro Cash & Carry) and USDA FoodData Central, and optimizes daily meal baskets using **Beam-Search Dynamic Programming (`K = 8`)** in both Single-Store and Multi-Store modes.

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
5. Start the app:
   ```bash
   python app.py
   ```
   Open `http://127.0.0.1:5000`. *(Even without `USDA_API_KEY`, the local 34-food catalog, store price index, diary, charts, and optimizer work offline.)*

## Research Question, Hypothesis & Measured Findings

- **Question:** Can a constrained **Beam-Search Dynamic Programming (`K = 8`)** heuristic with realistic culinary serving sizes (`15 g` oils, `25 g` nuts/seeds, `50 g` cheese, `75 g` dry grains) reduce daily macronutrient deviation compared to greedy baselines within a student's daily MDL budget—and does a Single-Store plan preserve accuracy without urban transit fees?
- **Measured Results (`python research/benchmark.py`, `N = 120` seeded profiles on Windows 10 AMD64, 4 CPU cores, Python 3.12.10):**
  - **Cheapest-First Greedy:** `43.20% ± 6.21%` mean macro deviation (`95% CI [42.08, 44.32]`), `40.06 MDL` cost, `0.044 ms`
  - **Nutrient-Aware Greedy:** `6.38% ± 2.44%` mean macro deviation (`95% CI [5.94, 6.82]`), `46.63 MDL + 6.00 MDL` transit, `1.835 ms`
  - **Single-Store Beam-DP (`K=8`):** **`0.77% ± 0.32%`** (`95% CI [0.72, 0.83]`), **`55.96 MDL` (`0.00 MDL` transit)**, `100.0%` budget compliance, `278.960 ms` (`98.22%` reduction, $t = 76.718$, $p < 10^{-12}$, $d = 7.003$)
  - **Multi-Store Beam-DP (`K=8`):** **`0.77% ± 0.41%`** (`95% CI [0.70, 0.85]`), `56.71 MDL + 5.40 MDL` transit (`90.0%` multi-store), `100.0%` budget compliance, `147.044 ms` (`98.22%` reduction, $t = 77.209$, $p < 10^{-12}$, $d = 7.048$)
  - **Beam Ablation (`K ∈ {2, 4, 8, 16}`):** `1.41%` (`34.81 ms`) → `1.01%` (`79.43 ms`) → **`0.77%`** (`188.36 ms`) → `0.63%` (`330.92 ms`).

## Architecture

```mermaid
flowchart LR
  Browser["HTML / CSS / JavaScript<br/>(Blush Wellness UI + Dual-Axis Charts)"] -->|REST JSON| Flask["Flask Application<br/>(app.py)"]
  Browser -->|localStorage: personal diary| Store["User Browser"]
  Flask -->|"/api/search-food"| USDA["USDA FoodData Central API"]
  Flask <-->|"Local Products & Unit Prices"| SQLite[("SQLite Database")]
  CSV["product_prices.csv (34 foods, 77 offers)"] --> SQLite
  Flask <-->|"Single & Multi-Store Solver"| Opt["optimizer.py (Beam-DP K=8)"]
  Bench["research/benchmark.py"] --> Results["research/benchmark_summary.json & Dual SVGs"]
```

## Research, PDFs & Verification Package

- [MoldSEF 2-Page Abstract (PDF)](research/MoldSEF_2Page_Abstract.pdf) · ([Markdown](research/ABSTRACT.md))
- [1-Page Visual Annex (PDF)](research/MoldSEF_Visual_Annex.pdf) · ([Markdown](research/VISUAL_ANNEX.md))
- [Full Research Paper (PDF)](research/NutriTrack_Research_Paper.pdf) · ([Markdown](research/PAPER.md))
- [Print-Ready A0 Competition Poster (PDF)](research/NutriTrack_A0_Poster.pdf) · ([Defense Script & Math Q&A](research/POSTER_AND_DEFENSE.md))
- [Economic Impact & ROI Analysis (MDL / EUR)](research/ECONOMIC_ANALYSIS.md)
- [Dated Engineering & Research Logbook](research/LOGBOOK.md)
- [Field Price & Usability Pilot Protocol](research/PILOT_PROTOCOL.md)
- [Scientific Bibliography](research/BIBLIOGRAPHY.md)
- [Reproducible Benchmark & Ablation Runner (`N = 120`)](research/benchmark.py)
- [Automated Backend, Culinary & Asset Test Suite](tests/verify_app.py)

## Data Ethics & Responsible AI Disclosure

- **Nutrition & Price Sources:** USDA FoodData Central API (public domain / CC0) with Atwater energy normalization; point-in-time (`2026-12-19`) retail price dataset (`product_prices.csv`) across Kaufland, Linella, Nr.1, and Metro normalized to `MDL/kg` or `MDL/L`.
- **Privacy & Health Disclaimer:** Diary records stay solely in `localStorage`. NutriTrack is an engineering prototype, not clinical dietary advice.
- **Responsible AI Disclosure:** Generative AI assistance (**Google Antigravity / Gemini** coding assistant) was used for code-review debugging, CSS/JS remediation, test authoring (`tests/verify_app.py`), benchmark scripting (`research/benchmark.py`), and formatting research drafts/PDFs (`research/`). Every algorithm (`optimizer.py`), statistical metric, benchmark output, and verification test was independently executed and verified locally via Python `3.12.10` with zero skipped assertions.
