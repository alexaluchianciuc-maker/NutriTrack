"""
NutriTrack — Empirical Algorithm Benchmark (N = 120 Profiles)
Compares:
  1. Cheapest-First Greedy Baseline
  2. Nutrient-Aware Greedy Heuristic
  3. Constrained Integer Dynamic Programming (Multi-Choice Budget Knapsack)

Reproducible command:
    python research/benchmark.py
"""

import csv
import json
import math
import os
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
    """Generate N deterministic student/adult nutrition & budget profiles in Chișinău."""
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


def paired_t_and_d(baseline_vals, candidate_vals):
    """Compute paired t-statistic and Cohen's d for candidate vs baseline."""
    diffs = [b - c for b, c in zip(baseline_vals, candidate_vals)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs) if n > 1 else 0.0
    t_stat = (mean_d / (sd_d / math.sqrt(n))) if sd_d > 0 else 0.0
    cohens_d = (mean_d / sd_d) if sd_d > 0 else 0.0
    return round(mean_d, 3), round(t_stat, 3), round(cohens_d, 3)


def write_svg_chart(summary, svg_path):
    """Generate a clean publication-ready SVG comparison chart from empirical metrics."""
    methods = [
        ("Cheapest-First Greedy", summary["cheapest_greedy"], "#D98A9C"),
        ("Nutrient-Aware Greedy", summary["nutrient_greedy"], "#B86F83"),
        ("Integer DP (Proposed)", summary["integer_dp"], "#713F50"),
    ]
    max_dev = max(m[1]["macro_deviation_mean_pct"] for m in methods) * 1.18

    width, height = 760, 360
    bars_svg = []
    bar_w = 135
    gap = 65
    start_x = 115
    base_y = 265
    plot_h = 185

    for idx, (label, stats, color) in enumerate(methods):
        val = stats["macro_deviation_mean_pct"]
        sd = stats["macro_deviation_sd_pct"]
        cost = stats["cost_mean_mdl"]
        ms = stats["runtime_mean_ms"]
        h = (val / max_dev) * plot_h if max_dev > 0 else 0
        x = start_x + idx * (bar_w + gap)
        y = base_y - h
        bars_svg.append(
            f'<rect x="{x}" y="{y:.1f}" width="{bar_w}" height="{h:.1f}" rx="10" fill="{color}" />'
            f'<text x="{x + bar_w / 2}" y="{y - 10:.1f}" text-anchor="middle" font-size="14" font-weight="700" fill="#713F50">{val:.2f}% (±{sd:.1f})</text>'
            f'<text x="{x + bar_w / 2}" y="{base_y + 22}" text-anchor="middle" font-size="12" font-weight="600" fill="#4A2E35">{label}</text>'
            f'<text x="{x + bar_w / 2}" y="{base_y + 40}" text-anchor="middle" font-size="11" fill="#794858">{cost:.1f} MDL · {ms:.2f} ms</text>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="font-family: Arial, sans-serif; background: #FFFDFD;">
  <rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#FFFDFD" stroke="#F0D9E0" stroke-width="2"/>
  <text x="{width / 2}" y="34" text-anchor="middle" font-size="17" font-weight="700" fill="#713F50">NutriTrack Empirical Benchmark (N = {summary["n_profiles"]} Moldovan User Profiles)</text>
  <text x="{width / 2}" y="55" text-anchor="middle" font-size="12" fill="#794858">Normalized Macro Deviation (%) — Lower Is Closer to Target; Integer DP achieves {summary["dp_vs_cheapest_reduction_pct"]:.1f}% Error Reduction vs. Baseline</text>
  <line x1="80" y1="{base_y}" x2="{width - 60}" y2="{base_y}" stroke="#D9B6C1" stroke-width="2"/>
  <line x1="80" y1="{base_y - plot_h}" x2="80" y2="{base_y}" stroke="#D9B6C1" stroke-width="2"/>
  {"".join(bars_svg)}
</svg>'''

    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)


def main():
    database.initialize_database()
    import_prices_from_csv()
    products = database.get_all_products()
    items = optimizer.prepare_items(products)

    profiles = generate_profiles(n=120, seed=42)
    rows = []
    agg = {
        "cheapest_greedy": {"devs": [], "costs": [], "compliant": 0, "times": []},
        "nutrient_greedy": {"devs": [], "costs": [], "compliant": 0, "times": []},
        "integer_dp": {"devs": [], "costs": [], "compliant": 0, "times": []},
    }
    tier_buckets = {}

    for prof in profiles:
        b = prof["budget_mdl"]
        t = prof["targets"]
        res_c = optimizer.cheapest_greedy(items, b, t)
        res_n = optimizer.nutrient_greedy(items, b, t)
        res_d = optimizer.integer_dp(items, b, t)

        for key, r in (("cheapest_greedy", res_c), ("nutrient_greedy", res_n), ("integer_dp", res_d)):
            agg[key]["devs"].append(r["macro_deviation_pct"])
            agg[key]["costs"].append(r["total_cost_mdl"])
            agg[key]["compliant"] += 1 if r["budget_compliant"] else 0
            agg[key]["times"].append(r["runtime_ms"])

        tb = tier_buckets.setdefault(
            prof["budget_tier"],
            {"cheapest_greedy": [], "nutrient_greedy": [], "integer_dp": []},
        )
        tb["cheapest_greedy"].append(res_c["macro_deviation_pct"])
        tb["nutrient_greedy"].append(res_n["macro_deviation_pct"])
        tb["integer_dp"].append(res_d["macro_deviation_pct"])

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
            "dp_dev_pct": res_d["macro_deviation_pct"],
            "dp_cost_mdl": res_d["total_cost_mdl"],
            "dp_ms": res_d["runtime_ms"],
        })

    results_csv = os.path.join(ROOT_DIR, "research", "benchmark_results.csv")
    with open(results_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "n_profiles": len(profiles),
        "n_products": len(products),
        "n_items_with_prices_and_macros": len(items),
    }

    for key, data in agg.items():
        summary[key] = {
            "macro_deviation_mean_pct": round(statistics.mean(data["devs"]), 2),
            "macro_deviation_sd_pct": round(statistics.stdev(data["devs"]), 2),
            "macro_deviation_median_pct": round(statistics.median(data["devs"]), 2),
            "macro_deviation_min_pct": round(min(data["devs"]), 2),
            "macro_deviation_max_pct": round(max(data["devs"]), 2),
            "cost_mean_mdl": round(statistics.mean(data["costs"]), 2),
            "budget_compliance_pct": round((data["compliant"] / len(profiles)) * 100.0, 1),
            "runtime_mean_ms": round(statistics.mean(data["times"]), 3),
            "runtime_max_ms": round(max(data["times"]), 3),
        }

    c_mean = summary["cheapest_greedy"]["macro_deviation_mean_pct"]
    n_mean = summary["nutrient_greedy"]["macro_deviation_mean_pct"]
    d_mean = summary["integer_dp"]["macro_deviation_mean_pct"]

    summary["dp_vs_cheapest_reduction_pct"] = round(((c_mean - d_mean) / c_mean) * 100.0, 2) if c_mean > 0 else 0.0
    summary["dp_vs_nutrient_reduction_pct"] = round(((n_mean - d_mean) / n_mean) * 100.0, 2) if n_mean > 0 else 0.0

    md_c, t_c, cd_c = paired_t_and_d(agg["cheapest_greedy"]["devs"], agg["integer_dp"]["devs"])
    md_n, t_n, cd_n = paired_t_and_d(agg["nutrient_greedy"]["devs"], agg["integer_dp"]["devs"])
    summary["paired_tests"] = {
        "dp_vs_cheapest": {"mean_diff_pct": md_c, "t_stat": t_c, "cohens_d": cd_c},
        "dp_vs_nutrient": {"mean_diff_pct": md_n, "t_stat": t_n, "cohens_d": cd_n},
    }

    summary["by_budget_tier"] = {}
    for tier, vals in tier_buckets.items():
        summary["by_budget_tier"][tier] = {
            "cheapest_greedy_mean_pct": round(statistics.mean(vals["cheapest_greedy"]), 2),
            "nutrient_greedy_mean_pct": round(statistics.mean(vals["nutrient_greedy"]), 2),
            "integer_dp_mean_pct": round(statistics.mean(vals["integer_dp"]), 2),
        }

    summary_json = os.path.join(ROOT_DIR, "research", "benchmark_summary.json")
    with open(summary_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    svg_path = os.path.join(ROOT_DIR, "research", "benchmark_chart.svg")
    write_svg_chart(summary, svg_path)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
