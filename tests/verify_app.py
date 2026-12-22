"""
Automated end-to-end verification tests for NutriTrack backend, optimizer & static assets.
Run with:
    python tests/verify_app.py
"""

import json
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import app as app_mod


def run_tests():
    client = app_mod.app.test_client()

    # 1. Main page serves updated UI
    r_home = client.get("/")
    assert r_home.status_code == 200, f"Home failed: {r_home.status_code}"
    html = r_home.get_data(as_text=True)
    assert "budget-optimizer" in html, "Missing budget-optimizer section"
    assert "34 Moldovan staple foods" in html and "Filter 34 local foods" in html, "Outdated 30-food copy in index.html"
    assert "opt-store-mode" in html, "Missing Single-Store vs Multi-Store selector"

    # 2. System status
    r_status = client.get("/api/status")
    assert r_status.status_code == 200, f"Status failed: {r_status.status_code}"
    status_data = r_status.get_json()

    # 3. Local supermarket product catalog (34 Moldovan staple foods)
    r_prod = client.get("/api/products")
    assert r_prod.status_code == 200
    products = r_prod.get_json()
    assert len(products) >= 34, f"Expected >=34 products, got {len(products)}"

    r_prices = client.get(f"/api/products/{products[0]['id']}/prices")
    assert r_prices.status_code == 200
    prices = r_prices.get_json()
    assert len(prices) >= 1, "Expected at least 1 store price record"

    # 4. Food search normalized JSON compatibility with script.js
    r_search = client.get("/api/search-food?query=Chicken")
    assert r_search.status_code == 200
    search_data = r_search.get_json()
    assert "foods" in search_data and len(search_data["foods"]) >= 1, f"Search failed: {search_data}"
    first_food = search_data["foods"][0]
    for field in ("description", "calories", "protein_g", "fat_g", "carbs_g"):
        assert field in first_food, f"Missing normalized field {field} in search result"

    # 5. Four-way optimizer comparison (Greedy baselines + Single-Store + Multi-Store Beam-DP)
    r_opt = client.post(
        "/api/optimize-plan",
        json={"budget_mdl": 95, "calories": 2000, "protein_g": 110, "fat_g": 65, "carbs_g": 230, "store_mode": "compare"},
    )
    assert r_opt.status_code == 200, f"Optimize failed: {r_opt.status_code} {r_opt.data}"
    opt_data = r_opt.get_json()
    method_ids = [m["method_id"] for m in opt_data["methods"]]
    for expected_id in ("cheapest_greedy", "nutrient_greedy", "single_store_beam_dp", "beam_dp"):
        assert expected_id in method_ids, f"Missing method {expected_id}"
    assert opt_data["recommended"]["budget_compliant"] is True

    # Culinary serving check: oils <= 30g/day, nuts/seeds/butter <= 50g/day
    for item in opt_data["recommended"]["items"]:
        lname = item["product_name"].lower()
        if "oil" in lname:
            assert item["grams"] <= 30, f"Unrealistic oil portion: {item}"
        if "walnut" in lname or "sunflower seeds" in lname:
            assert item["grams"] <= 50, f"Unrealistic seed/nut portion: {item}"

    # Single-store mode check
    r_single = client.post(
        "/api/optimize-plan",
        json={"budget_mdl": 95, "calories": 2000, "protein_g": 110, "fat_g": 65, "carbs_g": 230, "store_mode": "single"},
    )
    assert r_single.status_code == 200
    single_data = r_single.get_json()
    assert single_data["recommended"]["method_id"] == "single_store_beam_dp"
    assert single_data["recommended"]["store_count"] == 1
    assert single_data["recommended"]["extra_transit_mdl"] == 0.0

    # Input validation boundaries (negative macros / >1000 MDL budget)
    r_bad_budget = client.post("/api/optimize-plan", json={"budget_mdl": 5000, "calories": 2000})
    assert r_bad_budget.status_code == 400
    r_bad_macro = client.post("/api/optimize-plan", json={"budget_mdl": 95, "calories": 2000, "protein_g": -10})
    assert r_bad_macro.status_code == 400

    # 6. CSS @import ordering, deduplication & #run-optimizer styling
    css_text = (ROOT_DIR / "static" / "css" / "style.css").read_text(encoding="utf-8")
    first_non_empty = [line.strip() for line in css_text.splitlines() if line.strip()][0]
    assert first_non_empty.startswith("@import"), f"CSS @import not on first line: {first_non_empty}"
    assert css_text.count("@import") == 1, "Duplicate @import in CSS"
    assert "#run-optimizer" in css_text, "Missing #run-optimizer button CSS rule"

    # 7. JS non-blocking UI, saveData try/catch & dual-axis weekly chart
    js_text = (ROOT_DIR / "static" / "js" / "script.js").read_text(encoding="utf-8")
    assert "alert(" not in js_text and "confirm(" not in js_text, "Found blocking alert/confirm in script.js"
    assert 'yAxisID: "y1"' in js_text, "Missing dual Y axis on weekly chart"
    assert "localStorage.setItem" in js_text and "Storage quota" in js_text or "storage quota" in js_text.lower()

    summary = {
        "status_endpoint": status_data,
        "products_count": len(products),
        "first_product": products[0]["product_name"],
        "first_product_offers": len(prices),
        "search_chicken_count": len(search_data["foods"]),
        "opt_methods": method_ids,
        "opt_dp_cost_mdl": opt_data["recommended"]["total_cost_mdl"],
        "opt_dp_deviation_pct": opt_data["recommended"]["macro_deviation_pct"],
        "single_store_name": single_data["recommended"]["stores_used"][0],
        "single_store_deviation_pct": single_data["recommended"]["macro_deviation_pct"],
        "all_assertions_passed": True,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    os.chdir(ROOT_DIR)
    run_tests()
