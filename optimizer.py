"""
NutriTrack — Budget & Nutrient Optimization Engine
Implements three comparative algorithms on Moldovan grocery data:
  1. Cheapest-First Greedy Baseline
  2. Nutrient-Aware Greedy Heuristic
  3. Constrained Integer Dynamic Programming (Multi-Choice Budget Knapsack)
"""

import time


def normalized_macro_deviation(achieved, targets):
    """
    Mean absolute percentage deviation across calories, protein, fat, and carbs.
    Returns a percentage in [0, +inf), where lower is closer to nutritional target.
    """
    keys = ("calories", "protein_g", "fat_g", "carbs_g")
    errs = []
    for k in keys:
        t = max(1e-6, float(targets[k]))
        a = float(achieved[k])
        errs.append(abs(a - t) / t)
    return (sum(errs) / len(keys)) * 100.0


def prepare_items(products):
    """
    Convert SQLite product records into standardized 100g serving items
    with realistic daily serving bounds.
    """
    items = []
    for p in products:
        price_kg = p.get("best_price_per_kg_or_liter")
        cal = p.get("calories")
        if price_kg is None or cal is None or float(price_kg) <= 0:
            continue

        # 1 serving = 100 g (or 100 ml for liquids)
        cost_per_100g = float(price_kg) / 10.0
        cat = (p.get("category") or "").lower()

        if "fat" in cat or "oil" in p.get("product_name", "").lower():
            max_servings = 1  # max 100g oil/nuts/seeds per day
        elif "grain" in cat:
            max_servings = 3
        else:
            max_servings = 2

        items.append({
            "id": p.get("id"),
            "product_name": p["product_name"],
            "category": p.get("category", "General"),
            "supermarket": p.get("best_supermarket") or "Local Market",
            "cost_per_100g": round(cost_per_100g, 2),
            "price_per_kg_or_liter": round(float(price_kg), 2),
            "calories": float(cal),
            "protein_g": float(p.get("protein_g") or 0.0),
            "fat_g": float(p.get("fat_g") or 0.0),
            "carbs_g": float(p.get("carbs_g") or 0.0),
            "max_servings": max_servings,
        })
    return items


def _build_plan_result(method_id, method_name, counts, items, budget_mdl, targets, elapsed_ms):
    selected = []
    totals = {"calories": 0.0, "protein_g": 0.0, "fat_g": 0.0, "carbs_g": 0.0}
    total_cost = 0.0

    for item, qty in zip(items, counts):
        if qty <= 0:
            continue
        cost = round(item["cost_per_100g"] * qty, 2)
        total_cost += cost
        totals["calories"] += item["calories"] * qty
        totals["protein_g"] += item["protein_g"] * qty
        totals["fat_g"] += item["fat_g"] * qty
        totals["carbs_g"] += item["carbs_g"] * qty
        selected.append({
            "product_name": item["product_name"],
            "category": item["category"],
            "supermarket": item["supermarket"],
            "servings_100g": qty,
            "grams": qty * 100,
            "cost_mdl": cost,
            "calories": round(item["calories"] * qty, 1),
            "protein_g": round(item["protein_g"] * qty, 1),
            "fat_g": round(item["fat_g"] * qty, 1),
            "carbs_g": round(item["carbs_g"] * qty, 1),
        })

    nmd = normalized_macro_deviation(totals, targets)
    return {
        "method_id": method_id,
        "method_name": method_name,
        "items": selected,
        "total_cost_mdl": round(total_cost, 2),
        "budget_mdl": round(float(budget_mdl), 2),
        "budget_compliant": total_cost <= float(budget_mdl) + 1e-6,
        "totals": {k: round(v, 1) for k, v in totals.items()},
        "targets": {k: round(float(v), 1) for k, v in targets.items()},
        "macro_deviation_pct": round(nmd, 2),
        "runtime_ms": round(elapsed_ms, 4),
        "distinct_foods": len(selected),
    }


def cheapest_greedy(items, budget_mdl, targets):
    """
    Baseline 1: Selects lowest MDL/100g items greedily until calories or budget are reached.
    """
    t0 = time.perf_counter()
    ranked = sorted(range(len(items)), key=lambda idx: items[idx]["cost_per_100g"])
    counts = [0] * len(items)
    spent = 0.0
    kcal = 0.0

    for idx in ranked:
        it = items[idx]
        while counts[idx] < it["max_servings"]:
            if spent + it["cost_per_100g"] > budget_mdl:
                break
            if kcal >= targets["calories"] * 0.98:
                break
            counts[idx] += 1
            spent += it["cost_per_100g"]
            kcal += it["calories"]

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return _build_plan_result(
        "cheapest_greedy",
        "Cheapest-First Greedy (Baseline)",
        counts, items, budget_mdl, targets, elapsed_ms
    )


def nutrient_greedy(items, budget_mdl, targets):
    """
    Baseline 2: Iteratively adds the feasible serving yielding the best marginal
    reduction in normalized macro deviation per MDL spent.
    """
    t0 = time.perf_counter()
    counts = [0] * len(items)
    spent = 0.0
    totals = {"calories": 0.0, "protein_g": 0.0, "fat_g": 0.0, "carbs_g": 0.0}
    cur_err = normalized_macro_deviation(totals, targets)

    while True:
        best_idx = -1
        best_score = 0.0

        for idx, it in enumerate(items):
            if counts[idx] >= it["max_servings"]:
                continue
            if spent + it["cost_per_100g"] > budget_mdl:
                continue

            cand = {
                "calories": totals["calories"] + it["calories"],
                "protein_g": totals["protein_g"] + it["protein_g"],
                "fat_g": totals["fat_g"] + it["fat_g"],
                "carbs_g": totals["carbs_g"] + it["carbs_g"],
            }
            new_err = normalized_macro_deviation(cand, targets)
            gain = cur_err - new_err
            score = gain / max(0.25, it["cost_per_100g"])
            if score > best_score:
                best_score = score
                best_idx = idx

        if best_idx < 0:
            break

        it = items[best_idx]
        counts[best_idx] += 1
        spent += it["cost_per_100g"]
        totals["calories"] += it["calories"]
        totals["protein_g"] += it["protein_g"]
        totals["fat_g"] += it["fat_g"]
        totals["carbs_g"] += it["carbs_g"]
        cur_err = normalized_macro_deviation(totals, targets)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return _build_plan_result(
        "nutrient_greedy",
        "Nutrient-Aware Greedy",
        counts, items, budget_mdl, targets, elapsed_ms
    )


def integer_dp(items, budget_mdl, targets):
    """
    Proposed Method 3: Constrained Integer Dynamic Programming (Multi-Choice Knapsack).
    Discretizes budget into 1.0 MDL integer bins and solves sequentially over foods,
    preserving top-K Pareto macro-balance states per budget level.
    """
    t0 = time.perf_counter()
    max_b = max(1, int(round(budget_mdl)))
    t_cal = max(1.0, float(targets["calories"]))
    t_pro = max(1.0, float(targets["protein_g"]))
    t_fat = max(1.0, float(targets["fat_g"]))
    t_crb = max(1.0, float(targets["carbs_g"]))

    def loss_fn(c, p, f, cb):
        return (abs(c - t_cal) / t_cal + abs(p - t_pro) / t_pro +
                abs(f - t_fat) / t_fat + abs(cb - t_crb) / t_crb) * 25.0

    # Each state: (loss, exact_cost, cal, pro, fat, crb, counts_tuple)
    beam_width = 8
    dp = {0: [(loss_fn(0, 0, 0, 0), 0.0, 0.0, 0.0, 0.0, 0.0, (0,) * len(items))]}

    # Sort items so nutrient-dense staples enter DP systematically
    order = sorted(
        range(len(items)),
        key=lambda i: (items[i]["protein_g"] + items[i]["calories"] * 0.05) / max(0.5, items[i]["cost_per_100g"]),
        reverse=True,
    )

    for idx in order:
        it = items[idx]
        c100 = it["cost_per_100g"]
        cal, pro, fat, crb = it["calories"], it["protein_g"], it["fat_g"], it["carbs_g"]
        next_dp = {}

        # Copy existing states as 0-serving transitions
        for b, states in dp.items():
            next_dp[b] = list(states)

        for b, states in dp.items():
            for state in states:
                _, exact_cost, sc, sp, sf, scb, counts = state
                for q in range(1, it["max_servings"] + 1):
                    new_exact = exact_cost + c100 * q
                    if new_exact > budget_mdl + 1e-6:
                        break
                    nb = min(max_b, int(round(new_exact)))
                    nc = sc + cal * q
                    np_ = sp + pro * q
                    nf = sf + fat * q
                    ncb = scb + crb * q
                    nl = loss_fn(nc, np_, nf, ncb)
                    new_counts = list(counts)
                    new_counts[idx] = q

                    bucket = next_dp.setdefault(nb, [])
                    bucket.append((nl, new_exact, nc, np_, nf, ncb, tuple(new_counts)))

        # Keep top beam_width best states per budget bin
        for b in next_dp:
            if len(next_dp[b]) > beam_width:
                next_dp[b].sort(key=lambda x: x[0])
                next_dp[b] = next_dp[b][:beam_width]

        dp = next_dp

    # Pick overall best state across all feasible budget bins <= budget_mdl
    best_state = min(
        (st for states in dp.values() for st in states),
        key=lambda x: x[0]
    )

    counts = list(best_state[6])
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return _build_plan_result(
        "integer_dp",
        "Integer Dynamic Programming (NutriTrack Optimizer)",
        counts, items, budget_mdl, targets, elapsed_ms
    )


def compare_all_methods(products, budget_mdl, targets):
    items = prepare_items(products)
    r1 = cheapest_greedy(items, budget_mdl, targets)
    r2 = nutrient_greedy(items, budget_mdl, targets)
    r3 = integer_dp(items, budget_mdl, targets)

    base_dev = max(1e-6, r1["macro_deviation_pct"])
    improvement_pct = round((base_dev - r3["macro_deviation_pct"]) / base_dev * 100.0, 2)

    return {
        "methods": [r1, r2, r3],
        "recommended": r3,
        "deviation_reduction_vs_cheapest_pct": improvement_pct,
        "item_pool_size": len(items),
    }
