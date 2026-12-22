# NutriTrack — Moldovan Economic Impact & ROI Analysis (MoldSEF Justification)

- **Exchange Rate Basis:** `1 EUR ≈ 19.30 MDL`, `1 USD ≈ 18.00 MDL` (indicative BNM 2026 rates).
- **Local Retail Dataset:** `product_prices.csv` (**34 staple food products**, **77 supermarket rows** across **Kaufland**, **Linella**, **Supermarket Nr.1**, and **Metro Cash & Carry** in Chișinău, `2026-12-19`).
- **Benchmark Dataset:** `research/benchmark_summary.json` (`N = 120` seeded student/adult profiles executed on Windows 10 AMD64, Python 3.12.10).

---

## 1. Retail Price Normalization & Cross-Store Arbitrage in Chișinău
Retail food packages in Moldova frequently vary in weight (`180 g` cottage cheese, `400 g` buckwheat, `500 g` oats, `900 ml` kefir), obscuring true unit nutrition cost. Normalizing all 34 multi-store catalog products into standardized `MDL/kg` or `MDL/L` inside SQLite (`database.py`) reveals:
- **Mean highest store unit price:** `84.69 MDL / kg·L` (`4.39 EUR`)
- **Mean lowest store unit price:** `77.48 MDL / kg·L` (`4.01 EUR`)
- **Measured average cross-store arbitrage savings:** **`8.51%`** solely from identifying the cheapest supermarket per staple (`Top spreads`: Rolled Oats `16.53%`, Red Lentils `15.54%`, Potatoes `15.13%`, Apples `14.76%`, Rice `11.92%`).

---

## 2. Single-Store vs. Multi-Store Total Landed Cost (Including Urban Transit)
A common flaw in multi-supermarket price comparison tools is ignoring **urban transit friction**. In Chișinău, a single municipal trolleybus/bus fare is **`6.00 MDL`** per trip. Each additional supermarket chain visited beyond the primary store incurs at least `+6.00 MDL/day` in direct transport overhead (plus ~15–20 minutes of student time).

Using measured outputs from `research/benchmark_summary.json` (`N = 120` profiles, realistic culinary increments `15g`–`100g`):

| Planning Strategy | Food Cost (MDL/day) | Extra Store Trips (%) | Transit Penalty (`6 MDL/hop`) | Total Daily Cost | Monthly Total (`30 days`) | Macro Deviation (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Cheapest-First Greedy** | `40.06` | `0.0%` | `0.00 MDL` | `40.06 MDL` (`2.08 EUR`) | `1,201.80 MDL` (`62.27 EUR`) | `43.20%` (protein-deficient) |
| **Nutrient-Aware Greedy** | `46.63` | `100.0%` | `+6.00 MDL` | `52.63 MDL` (`2.73 EUR`) | `1,578.90 MDL` (`81.81 EUR`) | `6.38%` |
| **Multi-Store Beam-DP (`K=8`)** | `56.71` | `90.0%` | `+5.40 MDL` | `62.11 MDL` (`3.22 EUR`) | `1,863.30 MDL` (`96.54 EUR`) | **`0.77%`** |
| **Single-Store Beam-DP (`K=8`)** | `55.96` | **`0.0%`** | **`0.00 MDL`** | **`55.96 MDL` (`2.90 EUR`)** | **`1,678.80 MDL` (`86.98 EUR`)** | **`0.77%`** |

### Key Economic Finding
- **Multi-Store vs. Single-Store Statistical Parity:** Paired testing shows Multi-Store and Single-Store Beam-DP differ by only `0.001%` in macro deviation ($t = 0.045$, $p = 0.9639$), whereas **Single-Store Beam-DP eliminates `6.15 MDL/day` (`5.40 MDL` transit + `0.75 MDL` food)** — saving **`184.50 MDL/month` (`9.56 EUR/month`, or `2,214 MDL/year`)** versus Multi-Store shopping!
- **Comparison vs. Moldovan Household Spending & Cafeteria Baselines:** According to National Bureau of Statistics (BNS) household budget context, food consumes the single largest share (~40%+) of Moldovan consumer spending. A typical secondary/university student purchasing two modest canteen/bakery meals plus snacks (`~35–45 MDL` per meal + `15–20 MDL` snack = **`85–110 MDL/day`**, illustrative Chișinău campus observation) spends **`2,550–3,300 MDL/month`**. Adopting Single-Store Beam-DP home meal baskets (`55.96 MDL/day`) yields **`~871–1,621 MDL/month` (`45–84 EUR/month`, or `10,450–19,450 MDL/year`)** in modeled food cost efficiency while achieving `< 1%` macro deviation.

---

## 3. Commercial Competitor Subscription Comparison & Software ROI
Commercial calorie trackers lack Moldovan retail integration (`product_prices.csv`) and charge recurring subscriptions:

| Solution | Annual Subscription (Public Pricing) | Equivalent in MDL/Year | Moldovan Grocery Prices? | Constrained Budget Optimizer? |
| :--- | :---: | :---: | :---: | :---: |
| **MyFitnessPal Premium** | `~$79.99 USD / year` | **`~1,440 MDL / year`** | No | No |
| **Cronometer Gold** | `~$54.99 USD / year` | **`~990 MDL / year`** | No | No |
| **Yazio Pro** | `~€35–45 EUR / year` | **`~675–869 MDL / year`** | No | Limited |
| **NutriTrack (Local / Open-Source)** | **`0 MDL / year`** | **`0 MDL / year`** | **Yes (34 staples, 4 chains)** | **Yes (Single & Multi-Store Beam-DP)** |

- **Development & Operating Cost:** `0 MDL` on Python/Flask/SQLite/Chart.js (`localStorage` eliminates cloud DB fees; USDA FoodData Central API is free). Optional shared school hosting on a `~5 EUR/month` (`~96.5 MDL/month`) VPS costs `< 1 MDL/student/month` for a 100-student cohort.
- **Combined Annual Value Proposition per Student:** Avoiding commercial tracker subscriptions (`~990–1,440 MDL/yr`) plus single-store Beam-DP grocery & transit optimization provides direct measurable software + shopping value starting on Day 1 (**zero payback period**).
