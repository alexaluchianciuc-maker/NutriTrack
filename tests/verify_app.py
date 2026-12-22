"""
Automated end-to-end verification tests for NutriTrack backend & static assets.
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
    assert "food-status" in html, "Missing food-status element"

    # 2. System status
    r_status = client.get("/api/status")
    assert r_status.status_code == 200, f"Status failed: {r_status.status_code}"
    status_data = r_status.get_json()

    # 3. Local supermarket product catalog (>= 30 Moldovan staple foods)
    r_prod = client.get("/api/products")
    assert r_prod.status_code == 200
    products = r_prod.get_json()
    assert len(products) >= 30, f"Expected >=30 products, got {len(products)}"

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

    # 5. Three-algorithm meal optimizer comparison
    r_opt = client.post(
        "/api/optimize-plan",
        json={"budget_mdl": 95, "calories": 2000, "protein_g": 110, "fat_g": 65, "carbs_g": 230},
    )
    assert r_opt.status_code == 200, f"Optimize failed: {r_opt.status_code} {r_opt.data}"
    opt_data = r_opt.get_json()
    assert len(opt_data["methods"]) == 3, "Expected 3 comparative optimizer methods"
    assert opt_data["recommended"]["budget_compliant"] is True

    # 6. CSS @import ordering and deduplication
    css_text = (ROOT_DIR / "static" / "css" / "style.css").read_text(encoding="utf-8")
    first_non_empty = [line.strip() for line in css_text.splitlines() if line.strip()][0]
    assert first_non_empty.startswith("@import"), f"CSS @import not on first line: {first_non_empty}"
    assert css_text.count("@import") == 1, "Duplicate @import in CSS"

    # 7. JS non-blocking UI & dual-axis weekly chart
    js_text = (ROOT_DIR / "static" / "js" / "script.js").read_text(encoding="utf-8")
    assert "alert(" not in js_text and "confirm(" not in js_text, "Found blocking alert/confirm in script.js"
    assert 'yAxisID: "y1"' in js_text, "Missing dual Y axis on weekly chart"

    summary = {
        "status_endpoint": status_data,
        "products_count": len(products),
        "first_product": products[0]["product_name"],
        "first_product_offers": len(prices),
        "search_chicken_count": len(search_data["foods"]),
        "search_sample_cal": first_food["calories"],
        "opt_recommended_method": opt_data["recommended"]["method_id"],
        "opt_dp_cost_mdl": opt_data["recommended"]["total_cost_mdl"],
        "opt_dp_deviation_pct": opt_data["recommended"]["macro_deviation_pct"],
        "opt_reduction_pct": opt_data["deviation_reduction_vs_cheapest_pct"],
        "all_assertions_passed": True,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    os.chdir(ROOT_DIR)
    run_tests()
