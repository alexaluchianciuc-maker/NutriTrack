# NutriTrack — A0 Exhibition Poster Layout & 3-Minute Defense Script

**Poster Dimensions:** ISO A0 Portrait (`841 mm × 1189 mm`), 3-column academic layout in Blush Rose (`#F9E1E6` / `#713F50`) palette matching the live web UI.

---

## A0 Poster Grid Blueprint (`841 × 1189 mm`)

- **Top Header Banner (`841 × 165 mm`):**
  - Title: **NutriTrack: Budget-Constrained Nutritional Optimization Using Moldovan Supermarket Telemetry & Integer Dynamic Programming**
  - Author: **Alexandra Luchianciuc** (Grade 12) · Theoretical Lyceum "Orizont", Chișinău · Supervisor: **Azamat Jauysh**
  - Badges: `[Infomatrix — Software Development]` `[MoldSEF — Applied CS & Economics]` `[GitHub + Open Benchmark]`

- **Column 1 (Left, `255 mm`): Motivation, Problem & System Architecture**
  1. *The Real-World Gap:* Diet apps track calories from foreign databases while ignoring local Moldovan grocery prices (MDL/kg), pushing budget-constrained students toward unbalanced high-carb/high-fat choices.
  2. *Non-Judgmental UX:* Blush Pink local-first diary (`localStorage` privacy for food, water, weight) + normalized USDA FoodData Central lookup.
  3. *Architecture Diagram:* Browser UI ↔ Flask REST API ↔ SQLite (34 staples, 77 Chișinău supermarket offers) + Integer DP Engine (`optimizer.py`).

- **Column 2 (Center, `275 mm`): Algorithmic Core & Empirical Results (`N = 120`)**
  1. *Problem Formulation:* Minimize normalized macro deviation $\Delta_{\text{macro}}$ across Calories, Protein, Fat, and Carbs subject to $\sum p_i q_i \le B_{\text{MDL}}$ and realistic daily serving caps.
  2. *Algorithms Compared:* (a) Cheapest-First Greedy, (b) Nutrient-Aware Greedy, (c) **Constrained Integer Dynamic Programming** (top-8 Pareto beam per 1.0 MDL state).
  3. *Embedded Chart:* `research/benchmark_chart.svg` comparing `42.14% ± 6.87%` vs `9.69% ± 5.28%` vs **`1.25% ± 1.04%`** (**97.03% error reduction**, `t = 65.015`, Cohen's `d = 5.935`, `100.0%` budget compliance, `116.46 ms` mean runtime).

- **Column 3 (Right, `255 mm`): Moldovan Economic Impact & Stand Demo**
  1. *Local Supermarket Index:* Normalized MDL/kg·L across Kaufland, Linella, Nr.1, and Metro.
  2. *Economic ROI:* Cross-store unit-price arbitrage + DP meal baskets save ~15–20% on monthly student food expenditure while hitting protein targets.
  3. *Interactive QR & Live Stand Checklist:* Laptop running `http://127.0.0.1:5000` live search + Optimizer comparison tab.

---

## 3-Minute Jury Defense Script (English + Romanian Summary)

### English Pitch (~3:00)
> **[0:00–0:35 Hook & Problem]**
> "Good morning, respected jury. I am Alexandra Luchianciuc from Theoretical Lyceum 'Orizont' in Chișinău. Almost every calorie-tracking app tells you *what* you ate, often with stressful red warnings, but none tell a Moldovan student how to hit their daily protein and calorie goals inside a tight budget in Moldovan Lei across Linella, Kaufland, Nr.1, or Metro."
>
> **[0:35–1:25 Engineering & UX Solution]**
> "I built **NutriTrack**, a full-stack Flask and JavaScript application with two core goals: calm, private wellness tracking in browser `localStorage`, and live food + local price intelligence backed by SQLite and USDA FoodData Central. Every package—whether 400g buckwheat or 900ml kefir—is normalized into MDL per kilogram or liter."
>
> **[1:25–2:20 Mathematical Core & Empirical Benchmark]**
> "Instead of guessing meal plans, I formulated daily meal selection as a constrained Multi-Choice Integer Knapsack problem. Using `research/benchmark.py`, I tested 120 realistic user profiles across low, medium, and high daily budgets (45 to 160 MDL). A naive Cheapest-First Greedy baseline suffered **42.14%** mean macronutrient deviation because it over-bought cheap starches. A Nutrient-Aware Greedy heuristic improved that to **9.69%**. My Constrained Integer Dynamic Programming solver dropped macro deviation to **1.25%**—a **97.03% error reduction** (`t = 65.015`)—with **100% budget compliance** in just **116 milliseconds**."
>
> **[2:20–3:00 Economic Value & Responsible AI]**
> "Economically, combining unit-price normalization with DP meal planning turns food budgeting from guesswork into measurable daily savings for students and families across Moldova. Every benchmark result, dataset row, test script, and AI disclosure is open and reproducible in the repository. Thank you—I would be happy to demonstrate the live optimizer."

### Rezumat în Limba Română (30 secunde pentru sesiunea Q&A MoldSEF)
> „**NutriTrack** combină jurnalul zilnic privat de nutriție și hidratare cu un index real de prețuri din supermarketurile din Chișinău (Kaufland, Linella, Nr.1, Metro), normalizate la MDL/kg sau litru. Nucleul algoritmic bazat pe Programare Dinamică Întreagă cu constrângere de buget reduce eroarea medie de macronutrienți de la **42,14%** (metoda Greedy bazată pe preț minim) la **1,25%** pe 120 de profiluri simulate — o îmbunătățire de **97,03%**, respectând bugetul zilnic în **100%** din cazuri în aproximativ **116 ms**.”
