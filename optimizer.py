"""
NutriTrack — Budget & Nutrient Optimization Engine
Implements three comparative meal-basket optimization methods on Moldovan grocery data:
  1. Cheapest-First Greedy (Baseline)
  2. Nutrient-Aware Greedy Heuristic
  3. Beam-Search Dynamic Programming (Multi-Choice Budget Knapsack with Top-K Pareto Pruning)

Also supports Single-Store vs. Multi-Store comparison with Chisinau transit cost (6 MDL/trip)
and realistic culinary serving increments (15g oils, 25g nuts/seeds/butter, 50g cheese, 75g grains, 100g staples).
"""

import time

CHISINAU_TRANSIT_MDL_PER_TRIP = 6.0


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


def _serving_spec(product):
    """
    Return realistic (serving_grams, max_servings) by food category and caloric density
    so calorie-dense oils, butter, and seeds use 15g-25g portions instead of 100g blocks.
    """
    name = (product.get("product_name") or "").lower()
    cat = (product.get("category") or "").lower()

    if "oil" in name:
        return 15, 2  # 15g (1 tbsp) x max 2 = 30g/day
    if "butter" in name or "walnut" in name or "seed" in name or "nut" in name or "honey" in name:
        return 25, 2  # 25g x max 2 = 50g/day
    if "fats" in cat or "oils" in cat:
        return 20, 2  # fallback 20g x max 2 = 40g/day
    if "cheese" in name or "feta" in name or "sour cream" in name:
        return 50, 2  # 50g x max 2 = 100g/day
    if "grain" in cat:
        return 75, 3  # 75g dry portion x max 3 = 225g/day
    if "bread" in name:
        return 60, 3  # 2 slices (~60g) x max 3 = 180g/day
    if "protein" in cat or "meat" in cat or "fish" in cat:
        return 100, 2  # 100g x max 2 = 200g/day
    return 100, 2


def prepare_items(products):
    """
    Convert SQLite product records into realistic portion items
    with culinary serving sizes, costs per serving, and macro vectors.
    """
    items = []
    for p in products:
        price_kg = p.get("best_price_per_kg_or_liter")
        cal_100 = p.get("calories")
        if price_kg is None or cal_100 is None or float(price_kg) <= 0:
            continue

        serving_grams, max_servings = _serving_spec(p)
        scale = serving_grams / 100.0
        cost_per_serving = round((float(price_kg) / 10.0) * scale, 2)

        items.append({
            "id": p.get("id"),
            "product_name": p["product_name"],
            "category": p.get("category", "General"),
            "supermarket": p.get("best_supermarket") or "Local Market",
            "serving_grams": serving_grams,
            "cost_per_serving": cost_per_serving,
            "cost_per_100g": round(float(price_kg) / 10.0, 2),
            "price_per_kg_or_liter": round(float(price_kg), 2),
            "calories": float(cal_100) * scale,
            "protein_g": float(p.get("protein_g") or 0.0) * scale,
            "fat_g": float(p.get("fat_g") or 0.0) * scale,
            "carbs_g": float(p.get("carbs_g") or 0.0) * scale,
            "max_servings": max_servings,
        })
    return items


def _build_plan_result(method_id, method_name, counts, items, budget_mdl, targets, elapsed_ms):
    selected = []
    totals = {"calories": 0.0, "protein_g": 0.0, "fat_g": 0.0, "carbs_g": 0.0}
    total_cost = 0.0
    stores_set = set()

    for item, qty in zip(items, counts):
        if qty <= 0:
            continue
        cost = round(item["cost_per_serving"] * qty, 2)
        total_cost += cost
        totals["calories"] += item["calories"] * qty
        totals["protein_g"] += item["protein_g"] * qty
        totals["fat_g"] += item["fat_g"] * qty
        totals["carbs_g"] += item["carbs_g"] * qty
        stores_set.add(item["supermarket"])
        selected.append({
            "product_name": item["product_name"],
            "category": item["category"],
            "supermarket": item["supermarket"],
            "servings": qty,
            "serving_grams": item["serving_grams"],
            "grams": qty * item["serving_grams"],
            "cost_mdl": cost,
            "calories": round(item["calories"] * qty, 1),
            "protein_g": round(item["protein_g"] * qty, 1),
            "fat_g": round(item["fat_g"] * qty, 1),
            "carbs_g": round(item["carbs_g"] * qty, 1),
        })

    nmd = normalized_macro_deviation(totals, targets)
    stores_used = sorted(stores_set)
    extra_store_hops = max(0, len(stores_used) - 1)
    extra_transit_mdl = round(extra_store_hops * CHISINAU_TRANSIT_MDL_PER_TRIP, 2)
    return {
        "method_id": method_id,
        "method_name": method_name,
        "items": selected,
        "total_cost_mdl": round(total_cost, 2),
        "budget_mdl": round(float(budget_mdl), 2),
        "budget_compliant": total_cost <= float(budget_mdl) + 1e-6,
        "stores_used": stores_used,
        "store_count": len(stores_used),
        "extra_transit_mdl": extra_transit_mdl,
        "total_with_transit_mdl": round(total_cost + extra_transit_mdl, 2),
        "totals": {k: round(v, 1) for k, v in totals.items()},
        "targets": {k: round(float(v), 1) for k, v in targets.items()},
        "macro_deviation_pct": round(nmd, 2),
        "runtime_ms": round(elapsed_ms, 4),
        "distinct_foods": len(selected),
    }


def cheapest_greedy(items, budget_mdl, targets):
    """
    Baseline 1: Selects lowest MDL/serving items greedily until calories or budget are reached.
    """
    t0 = time.perf_counter()
    ranked = sorted(range(len(items)), key=lambda idx: items[idx]["cost_per_100g"])
    counts = [0] * len(items)
    spent = 0.0
    kcal = 0.0

    for idx in ranked:
        it = items[idx]
        while counts[idx] < it["max_servings"]:
            if spent + it["cost_per_serving"] > budget_mdl + 1e-6:
                break
            if kcal >= targets["calories"] * 0.98:
                break
            counts[idx] += 1
            spent += it["cost_per_serving"]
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
            if spent + it["cost_per_serving"] > budget_mdl + 1e-6:
                continue

            cand = {
                "calories": totals["calories"] + it["calories"],
                "protein_g": totals["protein_g"] + it["protein_g"],
                "fat_g": totals["fat_g"] + it["fat_g"],
                "carbs_g": totals["carbs_g"] + it["carbs_g"],
            }
            new_err = normalized_macro_deviation(cand, targets)
            gain = cur_err - new_err
            score = gain / max(0.25, it["cost_per_serving"])
            if score > best_score:
                best_score = score
                best_idx = idx

        if best_idx < 0:
            break

        it = items[best_idx]
        counts[best_idx] += 1
        spent += it["cost_per_serving"]
        totals["calories"] += it["calories"]
        totals["protein_g"] += it["protein_g"]
        totals["fat_g"] += it["fat_g"]
        totals["carbs_g"] += it["carbs_g"]
        cur_err = normalized_macro_deviation(totals, targets)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return _build_plan_result(
        "nutrient_greedy",
        "Nutrient-Aware Greedy (Heuristic)",
        counts, items, budget_mdl, targets, elapsed_ms
    )


def beam_search_dp(
    items,
    budget_mdl,
    targets,
    beam_width=8,
    method_id="beam_dp",
    method_name=None,
):
    """
    Proposed Method: Beam-Search Dynamic Programming (Multi-Choice Bounded Knapsack).
    Discretizes budget into 1.0 MDL bins and solves sequentially over foods,
    pruning each budget bin to the top-K (beam_width) states by macro balance loss.
    Complexity: O(M * B * K * q_max), where M = items, B = int(budget), K = beam_width.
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

    dp = {0: [(loss_fn(0, 0, 0, 0), 0.0, 0.0, 0.0, 0.0, 0.0, (0,) * len(items))]}

    order = sorted(
        range(len(items)),
        key=lambda i: (items[i]["protein_g"] + items[i]["calories"] * 0.05) / max(0.25, items[i]["cost_per_serving"]),
        reverse=True,
    )

    for idx in order:
        it = items[idx]
        cs = it["cost_per_serving"]
        cal, pro, fat, crb = it["calories"], it["protein_g"], it["fat_g"], it["carbs_g"]
        next_dp = {b: list(states) for b, states in dp.items()}

        for _, states in dp.items():
            for state in states:
                _, exact_cost, sc, sp, sf, scb, counts = state
                for q in range(1, it["max_servings"] + 1):
                    new_exact = exact_cost + cs * q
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
                    next_dp.setdefault(nb, []).append(
                        (nl, new_exact, nc, np_, nf, ncb, tuple(new_counts))
                    )

        for b in next_dp:
            if len(next_dp[b]) > beam_width:
                next_dp[b].sort(key=lambda x: x[0])
                next_dp[b] = next_dp[b][:beam_width]

        dp = next_dp

    best_state = min(
        (st for states in dp.values() for st in states),
        key=lambda x: x[0]
    )

    counts = list(best_state[6])
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    label = method_name or f"Beam-Search DP (Multi-Store, K={beam_width})"
    return _build_plan_result(
        method_id,
        label,
        counts, items, budget_mdl, targets, elapsed_ms
    )


# Backward-compatible symbol name
integer_dp = beam_search_dp


def optimize_single_store_best(store_catalogs, budget_mdl, targets, beam_width=8):
    """
    Evaluate Beam-Search DP strictly inside each individual supermarket chain
    (0 extra cross-store hops) and return the best single-store plan.
    """
    t0 = time.perf_counter()
    best_plan = None
    per_store_summary = []

    for store_name, store_products in store_catalogs.items():
        store_items = prepare_items(store_products)
        if not store_items:
            continue
        plan = beam_search_dp(
            store_items,
            budget_mdl,
            targets,
            beam_width=beam_width,
            method_id="single_store_beam_dp",
            method_name=f"Single-Store Beam-DP ({store_name})",
        )
        per_store_summary.append({
            "supermarket": store_name,
            "macro_deviation_pct": plan["macro_deviation_pct"],
            "total_cost_mdl": plan["total_cost_mdl"],
            "item_count": len(store_items),
        })
        if best_plan is None or plan["macro_deviation_pct"] < best_plan["macro_deviation_pct"]:
            best_plan = plan

    if best_plan is None:
        return None, []

    best_plan["runtime_ms"] = round((time.perf_counter() - t0) * 1000.0, 4)
    best_plan["single_store_alternatives"] = sorted(
        per_store_summary, key=lambda x: x["macro_deviation_pct"]
    )
    return best_plan, per_store_summary


def compare_all_methods(products, budget_mdl, targets, store_catalogs=None, store_mode="compare", beam_width=8):
    items = prepare_items(products)
    r1 = cheapest_greedy(items, budget_mdl, targets)
    r2 = nutrient_greedy(items, budget_mdl, targets)
    r_multi = beam_search_dp(items, budget_mdl, targets, beam_width=beam_width)

    methods = [r1, r2]
    r_single = None
    if store_catalogs:
        r_single, _ = optimize_single_store_best(store_catalogs, budget_mdl, targets, beam_width=beam_width)
        if r_single:
            methods.append(r_single)

    if store_mode == "single" and r_single:
        recommended = r_single
    else:
        methods.append(r_multi)
        recommended = r_multi

    base_dev = max(1e-6, r1["macro_deviation_pct"])
    improvement_pct = round((base_dev - recommended["macro_deviation_pct"]) / base_dev * 100.0, 2)

    return {
        "methods": methods,
        "recommended": recommended,
        "store_mode": store_mode,
        "deviation_reduction_vs_cheapest_pct": improvement_pct,
        "item_pool_size": len(items),
    }
