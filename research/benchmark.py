"""
NutriTrack — Empirical Algorithm Benchmark & Ablation Study (N = 120 Profiles)
Evaluates:
  1. Cheapest-First Greedy (Baseline)
  2. Nutrient-Aware Greedy (Heuristic)
  3. Single-Store Best Beam-Search DP (K = 8, 0 extra store hops)
  4. Multi-Store Beam-Search DP (K = 8, with Chisinau transit metric 6 MDL/extra trip)
Plus:
  - Beam-width ablation across K in {2, 4, 8, 16} by budget tier (accuracy + latency)
  - Paired t-tests, exact two-sided p-values, 95% confidence intervals, Cohen's d
  - Dual vector SVG figures for research reports and Visual Annex

Reproducible command:
    python research/benchmark.py
"""

import csv
import json
import math
import os
import platform
import random
import statistics
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import database
import optimizer
from app import import_prices_from_csv


def generate_profiles(n=120, seed=42):
    """Generate N deterministic nutrition & budget profiles across Chisinau budget tiers."""
    rng = random.Random(seed)
    profiles = []
    tiers = [
        ("Low (45-75 MDL)", 45, 75, 1500, 2100),
        ("Medium (76-115 MDL)", 76, 115, 1800, 2600),
        ("High (116-160 MDL)", 116, 160, 2000, 3000),
    ]
    goal_splits = [
        ("Balanced", 0.22, 0.28, 0.50),
        ("High-Protein", 0.30, 0.25, 0.45),
        ("Active-Carb", 0.20, 0.25, 0.55),
    ]

    for i in range(n):
        tier_name, b_lo, b_hi, c_lo, c_hi = tiers[i % len(tiers)]
        goal_name, p_frac, f_frac, c_frac = goal_splits[(i // len(tiers)) % len(goal_splits)]
        budget = round(rng.uniform(b_lo, b_hi), 1)
        calories = round(rng.randint(c_lo // 50, c_hi // 50) * 50)
        protein_g = round((calories * p_frac) / 4.0, 1)
        fat_g = round((calories * f_frac) / 9.0, 1)
        carbs_g = round((calories * c_frac) / 4.0, 1)
        profiles.append({
            "profile_id": i + 1,
            "budget_tier": tier_name,
            "goal_type": goal_name,
            "budget_mdl": budget,
            "targets": {
                "calories": calories,
                "protein_g": protein_g,
                "fat_g": fat_g,
                "carbs_g": carbs_g,
            },
        })
    return profiles


def _betacf(a, b, x):
    """Continued fraction evaluation for regularized incomplete beta I_x(a, b)."""
    max_iter = 200
    eps = 3.0e-12
    fpmin = 1.0e-30
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def student_t_two_tailed_p(t_stat, df):
    """Exact two-tailed p-value for Student's t distribution in pure stdlib."""
    t2 = t_stat * t_stat
    x = df / (df + t2)
    a = df / 2.0
    b = 0.5
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def paired_stats(baseline_vals, candidate_vals):
    """Compute paired mean difference, 95% CI, t-stat, exact p-value, and Cohen's d."""
    diffs = [b - c for b, c in zip(baseline_vals, candidate_vals)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs) if n > 1 else 0.0
    se_d = sd_d / math.sqrt(n) if n > 0 else 0.0
    # t_0.975 for df=119 is 1.9801
    t_crit_95 = 1.9801 if n == 120 else 1.96
    ci_lo = mean_d - t_crit_95 * se_d
    ci_hi = mean_d + t_crit_95 * se_d
    t_stat = (mean_d / se_d) if se_d > 0 else 0.0
    p_val = student_t_two_tailed_p(abs(t_stat), max(1, n - 1))
    cohens_d = (mean_d / sd_d) if sd_d > 0 else 0.0
    return {
        "mean_diff_pct": round(mean_d, 3),
        "ci95_low_pct": round(ci_lo, 3),
        "ci95_high_pct": round(ci_hi, 3),
        "t_stat": round(t_stat, 3),
        "p_value": p_val,
        "p_value_display": "< 1e-12" if p_val < 1e-12 else f"{p_val:.3e}",
        "cohens_d": round(cohens_d, 3),
    }


def write_accuracy_svg(summary, svg_path):
    """Generate clean publication-ready SVG chart comparing all 4 planners."""
    methods = [
        ("Cheapest Greedy", summary["cheapest_greedy"], "#D98A9C"),
        ("Nutrient Greedy", summary["nutrient_greedy"], "#C47488"),
        ("Single-Store DP", summary["single_store_beam_dp"], "#965367"),
        ("Multi-Store DP", summary["beam_dp"], "#713F50"),
    ]
    max_dev = max(m[1]["macro_deviation_mean_pct"] for m in methods) * 1.22

    width, height = 820, 380
    bars_svg = []
    bar_w = 130
    gap = 48
    start_x = 92
    base_y = 275
    plot_h = 190

    for idx, (label, stats, color) in enumerate(methods):
        val = stats["macro_deviation_mean_pct"]
        sd = stats["macro_deviation_sd_pct"]
        cost = stats["cost_mean_mdl"]
        ms = stats["runtime_mean_ms"]
        h = (val / max_dev) * plot_h if max_dev > 0 else 0
        x = start_x + idx * (bar_w + gap)
        y = base_y - h
        bars_svg.append(
            f'<rect x="{x}" y="{y:.1f}" width="{bar_w}" height="{h:.1f}" rx="9" fill="{color}" />'
            f'<text x="{x + bar_w / 2}" y="{y - 10:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#713F50">{val:.2f}% (±{sd:.1f})</text>'
            f'<text x="{x + bar_w / 2}" y="{base_y + 22}" text-anchor="middle" font-size="12" font-weight="600" fill="#4A2E35">{label}</text>'
            f'<text x="{x + bar_w / 2}" y="{base_y + 40}" text-anchor="middle" font-size="11" fill="#794858">{cost:.1f} MDL · {ms:.1f} ms</text>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="font-family: Arial, sans-serif; background: #FFFDFD;">
  <rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#FFFDFD" stroke="#F0D9E0" stroke-width="2"/>
  <text x="{width / 2}" y="32" text-anchor="middle" font-size="17" font-weight="700" fill="#713F50">NutriTrack Empirical Benchmark (N = {summary["n_profiles"]} Moldovan User Profiles)</text>
  <text x="{width / 2}" y="53" text-anchor="middle" font-size="12" fill="#794858">Mean Macro Deviation (%) With Realistic Culinary Servings (15g oils, 25g seeds/nuts) — Reduction: {summary["dp_vs_cheapest_reduction_pct"]:.1f}% (p {summary["paired_tests"]["dp_vs_cheapest"]["p_value_display"]})</text>
  <line x1="65" y1="{base_y}" x2="{width - 45}" y2="{base_y}" stroke="#D9B6C1" stroke-width="2"/>
  <line x1="65" y1="{base_y - plot_h}" x2="65" y2="{base_y}" stroke="#D9B6C1" stroke-width="2"/>
  {"".join(bars_svg)}
</svg>'''

    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)


def write_ablation_svg(summary, svg_path):
    """Generate dual-panel SVG showing Beam-Width Ablation (Accuracy & Latency vs K & Budget Tier)."""
    ablation = summary["beam_ablation"]
    ks = [2, 4, 8, 16]
    width, height = 820, 350

    # Left panel: Mean Macro Deviation (%) vs K
    # Right panel: Mean Runtime (ms) by Budget Tier vs K
    tiers = [
        ("Low (45-75 MDL)", "#E9AEBE"),
        ("Medium (76-115 MDL)", "#B86F83"),
        ("High (116-160 MDL)", "#713F50"),
    ]

    max_dev = max(ablation[str(k)]["macro_deviation_mean_pct"] for k in ks) * 1.35
    max_lat = max(
        ablation[str(k)]["by_budget_tier_ms"][t]
        for k in ks
        for t, _ in tiers
    ) * 1.25

    left_bars = []
    for i, k in enumerate(ks):
        val = ablation[str(k)]["macro_deviation_mean_pct"]
        ms = ablation[str(k)]["runtime_mean_ms"]
        x = 68 + i * 78
        base_y = 265
        h = (val / max_dev) * 165 if max_dev > 0 else 0
        y = base_y - h
        color = "#713F50" if k == 8 else "#C98598"
        left_bars.append(
            f'<rect x="{x}" y="{y:.1f}" width="48" height="{h:.1f}" rx="7" fill="{color}"/>'
            f'<text x="{x + 24}" y="{y - 8:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#713F50">{val:.2f}%</text>'
            f'<text x="{x + 24}" y="{base_y + 20}" text-anchor="middle" font-size="11" font-weight="600" fill="#4A2E35">K={k}</text>'
            f'<text x="{x + 24}" y="{base_y + 36}" text-anchor="middle" font-size="10" fill="#794858">{ms:.0f} ms</text>'
        )

    right_bars = []
    legend_svg = []
    for t_idx, (tier_name, color) in enumerate(tiers):
        lx = 450 + t_idx * 118
        legend_svg.append(
            f'<rect x="{lx}" y="66" width="10" height="10" rx="2" fill="{color}"/>'
            f'<text x="{lx + 14}" y="75" font-size="10" fill="#4A2E35">{tier_name.split()[0]} MDL</text>'
        )
    for i, k in enumerate(ks):
        grp_x = 452 + i * 86
        base_y = 265
        for t_idx, (tier_name, color) in enumerate(tiers):
            ms = ablation[str(k)]["by_budget_tier_ms"][tier_name]
            h = (ms / max_lat) * 165 if max_lat > 0 else 0
            x = grp_x + t_idx * 20
            y = base_y - h
            right_bars.append(
                f'<rect x="{x}" y="{y:.1f}" width="17" height="{h:.1f}" rx="4" fill="{color}"/>'
                f'<text x="{x + 8.5}" y="{y - 5:.1f}" text-anchor="middle" font-size="8.5" fill="#713F50">{ms:.0f}</text>'
            )
        right_bars.append(
            f'<text x="{grp_x + 27}" y="{base_y + 20}" text-anchor="middle" font-size="11" font-weight="600" fill="#4A2E35">K={k}</text>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="font-family: Arial, sans-serif; background: #FFFDFD;">
  <rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#FFFDFD" stroke="#F0D9E0" stroke-width="2"/>
  <text x="{width / 2}" y="30" text-anchor="middle" font-size="16" font-weight="700" fill="#713F50">Beam-Width Ablation (K ∈ {{2, 4, 8, 16}}) &amp; Latency Scaling Across Budget Tiers (N = {summary["n_profiles"]})</text>
  <text x="215" y="54" text-anchor="middle" font-size="12" font-weight="700" fill="#794858">A. Macro Deviation (%) vs. Beam Width K</text>
  <text x="615" y="54" text-anchor="middle" font-size="12" font-weight="700" fill="#794858">B. Latency (ms) by Budget Tier vs. K</text>
  <line x1="48" y1="265" x2="380" y2="265" stroke="#D9B6C1" stroke-width="1.8"/>
  <line x1="48" y1="95" x2="48" y2="265" stroke="#D9B6C1" stroke-width="1.8"/>
  <line x1="432" y1="265" x2="785" y2="265" stroke="#D9B6C1" stroke-width="1.8"/>
  <line x1="432" y1="95" x2="432" y2="265" stroke="#D9B6C1" stroke-width="1.8"/>
  {"".join(legend_svg)}
  {"".join(left_bars)}
  {"".join(right_bars)}
</svg>'''

    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)


def main():
    database.initialize_database()
    import_prices_from_csv()
    products = database.get_all_products()
    items = optimizer.prepare_items(products)
    store_catalogs = {
        store: database.get_products_for_supermarket(store)
        for store in database.get_supermarkets()
    }

    profiles = generate_profiles(n=120, seed=42)
    rows = []
    agg = {
        "cheapest_greedy": {"devs": [], "costs": [], "compliant": 0, "times": [], "stores": [], "transits": []},
        "nutrient_greedy": {"devs": [], "costs": [], "compliant": 0, "times": [], "stores": [], "transits": []},
        "single_store_beam_dp": {"devs": [], "costs": [], "compliant": 0, "times": [], "stores": [], "transits": []},
        "beam_dp": {"devs": [], "costs": [], "compliant": 0, "times": [], "stores": [], "transits": []},
    }
    tier_buckets = {}

    for prof in profiles:
        b = prof["budget_mdl"]
        t = prof["targets"]
        res_c = optimizer.cheapest_greedy(items, b, t)
        res_n = optimizer.nutrient_greedy(items, b, t)
        res_s, _ = optimizer.optimize_single_store_best(store_catalogs, b, t, beam_width=8)
        res_d = optimizer.beam_search_dp(items, b, t, beam_width=8)

        for key, r in (
            ("cheapest_greedy", res_c),
            ("nutrient_greedy", res_n),
            ("single_store_beam_dp", res_s),
            ("beam_dp", res_d),
        ):
            agg[key]["devs"].append(r["macro_deviation_pct"])
            agg[key]["costs"].append(r["total_cost_mdl"])
            agg[key]["compliant"] += 1 if r["budget_compliant"] else 0
            agg[key]["times"].append(r["runtime_ms"])
            agg[key]["stores"].append(r["store_count"])
            agg[key]["transits"].append(r["extra_transit_mdl"])

        tb = tier_buckets.setdefault(
            prof["budget_tier"],
            {"cheapest_greedy": [], "nutrient_greedy": [], "single_store_beam_dp": [], "beam_dp": []},
        )
        tb["cheapest_greedy"].append(res_c["macro_deviation_pct"])
        tb["nutrient_greedy"].append(res_n["macro_deviation_pct"])
        tb["single_store_beam_dp"].append(res_s["macro_deviation_pct"])
        tb["beam_dp"].append(res_d["macro_deviation_pct"])

        rows.append({
            "profile_id": prof["profile_id"],
            "budget_tier": prof["budget_tier"],
            "goal_type": prof["goal_type"],
            "budget_mdl": b,
            "target_calories": t["calories"],
            "target_protein_g": t["protein_g"],
            "target_fat_g": t["fat_g"],
            "target_carbs_g": t["carbs_g"],
            "cheapest_dev_pct": res_c["macro_deviation_pct"],
            "cheapest_cost_mdl": res_c["total_cost_mdl"],
            "cheapest_ms": res_c["runtime_ms"],
            "nutrient_dev_pct": res_n["macro_deviation_pct"],
            "nutrient_cost_mdl": res_n["total_cost_mdl"],
            "nutrient_ms": res_n["runtime_ms"],
            "single_store_dev_pct": res_s["macro_deviation_pct"],
            "single_store_cost_mdl": res_s["total_cost_mdl"],
            "single_store_name": ",".join(res_s["stores_used"]),
            "single_store_ms": res_s["runtime_ms"],
            "dp_dev_pct": res_d["macro_deviation_pct"],
            "dp_cost_mdl": res_d["total_cost_mdl"],
            "dp_stores": res_d["store_count"],
            "dp_transit_mdl": res_d["extra_transit_mdl"],
            "dp_ms": res_d["runtime_ms"],
        })

    # Beam-width ablation study across K in {2, 4, 8, 16}
    ablation = {}
    for k in (2, 4, 8, 16):
        k_devs = []
        k_times = []
        tier_ms = {}
        tier_devs = {}
        for prof in profiles:
            r = optimizer.beam_search_dp(items, prof["budget_mdl"], prof["targets"], beam_width=k)
            k_devs.append(r["macro_deviation_pct"])
            k_times.append(r["runtime_ms"])
            tier_ms.setdefault(prof["budget_tier"], []).append(r["runtime_ms"])
            tier_devs.setdefault(prof["budget_tier"], []).append(r["macro_deviation_pct"])

        ablation[str(k)] = {
            "beam_width": k,
            "macro_deviation_mean_pct": round(statistics.mean(k_devs), 2),
            "macro_deviation_sd_pct": round(statistics.stdev(k_devs), 2),
            "runtime_mean_ms": round(statistics.mean(k_times), 3),
            "runtime_max_ms": round(max(k_times), 3),
            "by_budget_tier_ms": {
                t: round(statistics.mean(vals), 2) for t, vals in tier_ms.items()
            },
            "by_budget_tier_dev_pct": {
                t: round(statistics.mean(vals), 2) for t, vals in tier_devs.items()
            },
        }

    results_csv = os.path.join(ROOT_DIR, "research", "benchmark_results.csv")
    with open(results_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "hardware": {
            "os": platform.platform(),
            "machine": platform.machine(),
            "cpu_cores": os.cpu_count(),
            "python_version": platform.python_version(),
        },
        "n_profiles": len(profiles),
        "n_products": len(products),
        "n_items_with_prices_and_macros": len(items),
        "supermarkets": list(store_catalogs.keys()),
        "chisinau_transit_mdl_per_extra_store": optimizer.CHISINAU_TRANSIT_MDL_PER_TRIP,
    }

    for key, data in agg.items():
        mean_dev = statistics.mean(data["devs"])
        sd_dev = statistics.stdev(data["devs"])
        se_dev = sd_dev / math.sqrt(len(profiles))
        summary[key] = {
            "macro_deviation_mean_pct": round(mean_dev, 2),
            "macro_deviation_sd_pct": round(sd_dev, 2),
            "macro_deviation_ci95_pct": [
                round(mean_dev - 1.9801 * se_dev, 2),
                round(mean_dev + 1.9801 * se_dev, 2),
            ],
            "macro_deviation_median_pct": round(statistics.median(data["devs"]), 2),
            "macro_deviation_min_pct": round(min(data["devs"]), 2),
            "macro_deviation_max_pct": round(max(data["devs"]), 2),
            "cost_mean_mdl": round(statistics.mean(data["costs"]), 2),
            "extra_transit_mean_mdl": round(statistics.mean(data["transits"]), 2),
            "multi_store_pct": round(sum(1 for s in data["stores"] if s > 1) / len(profiles) * 100.0, 1),
            "budget_compliance_pct": round((data["compliant"] / len(profiles)) * 100.0, 1),
            "runtime_mean_ms": round(statistics.mean(data["times"]), 3),
            "runtime_max_ms": round(max(data["times"]), 3),
        }

    c_mean = summary["cheapest_greedy"]["macro_deviation_mean_pct"]
    n_mean = summary["nutrient_greedy"]["macro_deviation_mean_pct"]
    s_mean = summary["single_store_beam_dp"]["macro_deviation_mean_pct"]
    d_mean = summary["beam_dp"]["macro_deviation_mean_pct"]

    summary["dp_vs_cheapest_reduction_pct"] = round(((c_mean - d_mean) / c_mean) * 100.0, 2)
    summary["single_store_vs_cheapest_reduction_pct"] = round(((c_mean - s_mean) / c_mean) * 100.0, 2)
    summary["dp_vs_nutrient_reduction_pct"] = round(((n_mean - d_mean) / n_mean) * 100.0, 2)

    summary["paired_tests"] = {
        "dp_vs_cheapest": paired_stats(agg["cheapest_greedy"]["devs"], agg["beam_dp"]["devs"]),
        "dp_vs_nutrient": paired_stats(agg["nutrient_greedy"]["devs"], agg["beam_dp"]["devs"]),
        "single_store_vs_cheapest": paired_stats(agg["cheapest_greedy"]["devs"], agg["single_store_beam_dp"]["devs"]),
        "multi_vs_single_store": paired_stats(agg["single_store_beam_dp"]["devs"], agg["beam_dp"]["devs"]),
    }

    summary["by_budget_tier"] = {
        tier: {
            "cheapest_greedy_mean_pct": round(statistics.mean(vals["cheapest_greedy"]), 2),
            "nutrient_greedy_mean_pct": round(statistics.mean(vals["nutrient_greedy"]), 2),
            "single_store_beam_dp_mean_pct": round(statistics.mean(vals["single_store_beam_dp"]), 2),
            "beam_dp_mean_pct": round(statistics.mean(vals["beam_dp"]), 2),
        }
        for tier, vals in tier_buckets.items()
    }
    summary["beam_ablation"] = ablation

    summary_json = os.path.join(ROOT_DIR, "research", "benchmark_summary.json")
    with open(summary_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    write_accuracy_svg(summary, os.path.join(ROOT_DIR, "research", "benchmark_chart.svg"))
    write_ablation_svg(summary, os.path.join(ROOT_DIR, "research", "latency_ablation_chart.svg"))

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
