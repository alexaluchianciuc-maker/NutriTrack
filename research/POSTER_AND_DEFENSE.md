# NutriTrack — A0 Competition Poster (`NutriTrack_A0_Poster.pdf`), Defense Script & Oral Q&A Guide

- **Print-Ready A0 PDF (`841 mm × 1189 mm`):** [`research/NutriTrack_A0_Poster.pdf`](NutriTrack_A0_Poster.pdf)

---

## 3-Minute Jury Pitch (English + Romanian Summary)

### English Pitch (~3:00)
> **[0:00–0:35 Problem]**  
> "Good morning, respected jury. I am Alexandra Luchianciuc from Theoretical Lyceum 'Orizont' in Chișinău. Diet trackers show what you ate yesterday, often with stressful warnings, but never solve what a Moldovan student should buy today to meet protein and calorie goals inside a tight daily budget in Moldovan Lei across Kaufland, Linella, Nr.1, or Metro."
>
> **[0:35–1:25 Engineering Solution]**  
> "I built **NutriTrack**, a privacy-first Flask and JavaScript web application. Daily diaries stay locally in the browser, while the backend normalizes **34 Moldovan staples (77 retail offers)** into `MDL/kg` or `MDL/L` and enriches food lookup via USDA FoodData Central. Portions are modeled realistically—15 g for cooking oils, 25 g for nuts and seeds, 75 g for dry grains, and 100 g for meats and produce."
>
> **[1:25–2:25 Algorithm, Benchmark & Economic Finding]**  
> "I formulated daily planning as a Multi-Choice Bounded Knapsack problem solved by a **Beam-Search Dynamic Programming** heuristic (`K = 8`). Tested across **120 student profiles** (`N = 120`, Python 3.12.10), naive Cheapest-First Greedy had **43.20%** macro deviation, Nutrient-Aware Greedy improved to **6.38%**, and Beam-DP dropped error to **0.77%**—a **98.22% reduction** (`t = 77.209`, `p < 1e-12`, Cohen's `d = 7.048`) with **100% budget compliance**. Crucially, **Single-Store Beam-DP** matches Multi-Store accuracy (**0.77%**, `p = 0.9639`) while saving **5.40 MDL/day** in Chișinău transit fares (`6 MDL/trip`), operating completely free (`0 MDL`) versus commercial apps costing `~675–1,440 MDL/year`."
>
> **[2:25–3:00 Closing]**  
> "Everything—benchmarks, ablation studies, tests, and PDFs—is reproducible in the repository. Thank you, and I welcome your questions."

### Rezumat în Română (~30 secunde)
> „**NutriTrack** combină jurnalul zilnic privat cu un index real de **34 de produse alimentare din Chișinău** (77 prețuri normalizate la `MDL/kg·L`). Optimizatorul bazat pe **Programare Dinamică cu Căutare Beam (`K = 8`)** reduce eroarea de macronutrienți de la **43,20%** la **0,77%** pe **120 de profiluri** (reducere de **98,22%**, `p < 1e-12`), iar modul **Single-Store** păstrează aceeași precizie economisind **5,40 MDL/zi** la transportul public.”

---

## 5-Minute Code & Math Q&A Study Sheet (For Alexandra)
1. **Why is `beam_search_dp()` a heuristic instead of exact DP?**  
   Exact 4D nutrition DP over `(calories, protein, fat, carbs)` has exponential state space. Pruning each `1.0 MDL` bin to the top `beam_width = 8` partial states keeps runtime polynomial (`~147–279 ms`) and scales predictably (`K ∈ {2,4,8,16}` ablation), though global optimality is not mathematically guaranteed and depends on item order.
2. **How do state transitions work in `optimizer.py`?**  
   Each item `i` allows `q ∈ {0, ..., max_servings}` servings (`15 g`–`100 g`). Adding `q` servings advances cost `exact_cost + cs*q <= budget_mdl`, maps into bin `nb = min(max_b, round(new_exact))`, updates cumulative `(cal, pro, fat, carbs)`, and scores `loss_fn`.
3. **What do `t = 77.209`, `p < 1e-12`, and `d = 7.048` mean?**  
   Over `N = 120` paired profiles, the mean error drop (`42.43` percentage points, `95% CI [41.34, 43.52]`) divided by the standard error yields `t = 77.209` (`p < 1e-12` probability due to chance). Cohen's `d = 7.048` measures standardized effect size (`mean_diff / stdev_diff`; anything `> 0.8` is considered large).
4. **Why did `Multi-Store` vs. `Single-Store` give `p = 0.9639`?**  
   Because `p > 0.05` (`0.9639`), there is no statistically significant accuracy difference (`0.001%`), proving shoppers do not need to visit 2+ supermarkets (`+6 MDL` bus trip) to get optimal nutrition!
