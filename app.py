from flask import Flask, send_from_directory, request, jsonify
import requests
import os
import csv
from pathlib import Path
from dotenv import load_dotenv

from database import (
    initialize_database,
    get_connection,
    add_product,
    add_price,
    search_products,
    get_product_prices,
    get_all_products,
    get_supermarkets,
    get_products_for_supermarket,
    update_nutrition
)
from optimizer import compare_all_methods

# ==========================================
# CONFIGURATION
# ==========================================

load_dotenv()

app = Flask(__name__)

USDA_URL = "https://api.nal.usda.gov/fdc/v1/foods/search"

initialize_database()


# ==========================================
# CSV IMPORT (PRICES + BASELINE NUTRITION)
# ==========================================

def _parse_optional_float(value):
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    return float(s)


def import_prices_from_csv():

    csv_path = Path(__file__).with_name("product_prices.csv")

    if not csv_path.is_file():
        print("WARNING: product_prices.csv not found.")
        return

    imported = 0
    skipped = 0

    try:
        with open(csv_path, "r", encoding="utf-8-sig", newline="") as file:

            non_empty_lines = (
                line for line in file if line.strip()
            )

            reader = csv.DictReader(non_empty_lines, delimiter=",")

            if not reader.fieldnames:
                print("ERROR: CSV has no header.")
                return

            reader.fieldnames = [
                name.strip().lstrip("\ufeff")
                for name in reader.fieldnames
            ]

            required = {
                "product_name",
                "category",
                "supermarket",
                "price_mdl",
                "package_quantity",
                "package_unit",
                "date_collected"
            }

            if not required.issubset(set(reader.fieldnames)):
                print("ERROR: Incorrect CSV columns.")
                print("Detected:", reader.fieldnames)
                return

            for row in reader:
                try:
                    name = row["product_name"].strip()
                    category = row["category"].strip()
                    supermarket = row["supermarket"].strip()
                    price = float(row["price_mdl"])
                    quantity = float(row["package_quantity"])
                    unit = row["package_unit"].strip()
                    date = row["date_collected"].strip()

                    if not all([name, category, supermarket, unit, date]):
                        skipped += 1
                        continue

                    if price <= 0 or quantity <= 0:
                        skipped += 1
                        continue

                    fdc_id = (row.get("usda_fdc_id") or "").strip() or None
                    product_id = add_product(name, category, fdc_id)

                    # Populate baseline USDA-referenced macros if included in CSV
                    cal = _parse_optional_float(row.get("calories_per_100g"))
                    pro = _parse_optional_float(row.get("protein_per_100g"))
                    fat = _parse_optional_float(row.get("fat_per_100g"))
                    crb = _parse_optional_float(row.get("carbs_per_100g"))
                    if cal is not None:
                        update_nutrition(
                            product_id=product_id,
                            calories=cal,
                            protein_g=pro if pro is not None else 0.0,
                            fat_g=fat if fat is not None else 0.0,
                            carbs_g=crb if crb is not None else 0.0,
                            usda_fdc_id=fdc_id,
                        )

                    with get_connection() as connection:
                        existing = connection.execute("""
                            SELECT id FROM price_records
                            WHERE product_id = ?
                            AND supermarket = ?
                            AND date_collected = ?
                            AND price_mdl = ?
                            AND package_quantity = ?
                            AND package_unit = ?
                        """, (
                            product_id,
                            supermarket,
                            date,
                            price,
                            quantity,
                            unit
                        )).fetchone()

                    if existing:
                        skipped += 1
                        continue

                    add_price(
                        product_id,
                        supermarket,
                        price,
                        quantity,
                        unit,
                        date,
                        (row.get("product_url") or "").strip() or None
                    )

                    imported += 1

                except (ValueError, KeyError, TypeError):
                    skipped += 1

        print(f"Imported price records: {imported}, skipped: {skipped}")

    except (PermissionError, OSError) as error:
        print("CSV import error:", error)


import_prices_from_csv()


# ==========================================
# USDA NUTRITION SEARCH
# ==========================================

def _extract_food_macros(food):
    nutrients = {}
    for nutrient in food.get("foodNutrients", []):
        nutrient_id = nutrient.get("nutrientId")
        value = nutrient.get("value")
        if value is not None:
            nutrients[nutrient_id] = float(value)

    # Support Energy (1008) as well as Atwater General (2047) & Specific (2048)
    calories = next(
        (nutrients.get(nid) for nid in (1008, 2047, 2048) if nutrients.get(nid) is not None),
        None
    )
    if calories is None:
        return None

    return {
        "fdc_id": food.get("fdcId"),
        "description": food.get("description"),
        "data_type": food.get("dataType"),
        "calories": calories,
        "protein_g": nutrients.get(1003, 0.0),
        "fat_g": nutrients.get(1004, 0.0),
        "carbs_g": nutrients.get(1005, 0.0),
    }


def search_usda_foods(product_name, max_results=6):
    api_key = os.getenv("USDA_API_KEY", "").strip()
    if not api_key or api_key == "your_usda_api_key_here":
        return []

    response = requests.get(
        USDA_URL,
        params={
            "query": product_name,
            "api_key": api_key,
            "pageSize": 15
        },
        timeout=12
    )
    response.raise_for_status()

    foods = response.json().get("foods", [])
    preferred = [f for f in foods if f.get("dataType") in ("Foundation", "SR Legacy")]
    others = [f for f in foods if f.get("dataType") not in ("Foundation", "SR Legacy")]

    parsed = []
    for f in preferred + others:
        item = _extract_food_macros(f)
        if item:
            item["source"] = "USDA FoodData Central"
            parsed.append(item)
        if len(parsed) >= max_results:
            break
    return parsed


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():
    return send_from_directory(".", "index.html")


# ==========================================
# FOOD SEARCH API (LOCAL SQLITE + USDA)
# ==========================================

@app.route("/api/search-food")
def search_food():

    query = request.args.get("query", "").strip()

    if not query:
        return jsonify({"error": "Please enter a food name."}), 400

    combined = []
    seen_names = set()

    # 1. Instant local Moldovan grocery & nutrition catalog (works offline!)
    local_matches = search_products(query)
    for prod in local_matches:
        if prod.get("calories") is None:
            continue
        key = prod["product_name"].lower()
        seen_names.add(key)
        price_kg = prod.get("best_price_per_kg_or_liter")
        combined.append({
            "fdc_id": prod.get("usda_fdc_id") or f"LOCAL-{prod['id']}",
            "description": prod["product_name"],
            "category": prod.get("category"),
            "data_type": "Local Moldovan Catalog",
            "source": "Local SQLite + USDA Ref",
            "calories": float(prod["calories"]),
            "protein_g": float(prod.get("protein_g") or 0.0),
            "fat_g": float(prod.get("fat_g") or 0.0),
            "carbs_g": float(prod.get("carbs_g") or 0.0),
            "best_price_per_kg_or_liter": price_kg,
            "best_supermarket": prod.get("best_supermarket"),
        })

    # 2. Enrich with live USDA FoodData Central results if API key is active
    usda_error = None
    try:
        usda_matches = search_usda_foods(query, max_results=6)
        for item in usda_matches:
            if item["description"].lower() not in seen_names:
                combined.append(item)
    except requests.RequestException:
        usda_error = "USDA API unreachable; showing local database matches."

    if not combined:
        msg = "No matching foods found."
        if usda_error:
            msg = "No local foods matched, and USDA API could not be reached."
        return jsonify({"foods": [], "message": msg}), 200

    return jsonify({
        "foods": combined,
        "count": len(combined),
        "notice": usda_error
    })


# ==========================================
# PRODUCT DATABASE & PRICES
# ==========================================

@app.route("/api/products")
def products():

    query = request.args.get("query", "").strip()

    if query:
        results = search_products(query)
    else:
        results = get_all_products()

    return jsonify(results)


@app.route("/api/products/<int:product_id>/prices")
def product_prices(product_id):

    return jsonify(get_product_prices(product_id))


# ==========================================
# BUDGET & NUTRIENT OPTIMIZER API
# ==========================================

@app.route("/api/optimize-plan", methods=["POST"])
def optimize_plan():
    payload = request.get_json(silent=True) or {}
    try:
        budget_mdl = float(payload.get("budget_mdl", 80.0))
        targets = {
            "calories": float(payload.get("calories", 2000.0)),
            "protein_g": float(payload.get("protein_g", 100.0)),
            "fat_g": float(payload.get("fat_g", 65.0)),
            "carbs_g": float(payload.get("carbs_g", 250.0)),
        }
        store_mode = str(payload.get("store_mode", "compare")).strip().lower()
        if store_mode not in ("compare", "single", "multi"):
            store_mode = "compare"
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid numeric parameters for optimization."}), 400

    if not (15.0 <= budget_mdl <= 1000.0):
        return jsonify({"error": "Daily budget must be between 15 and 1000 MDL."}), 400
    if not (300.0 <= targets["calories"] <= 6000.0):
        return jsonify({"error": "Calorie target must be between 300 and 6000 kcal."}), 400
    if any(targets[k] < 0 or targets[k] > 1000.0 for k in ("protein_g", "fat_g", "carbs_g")):
        return jsonify({"error": "Protein, fat, and carb targets must be between 0 and 1000 g."}), 400

    all_prods = get_all_products()
    store_catalogs = {
        store: get_products_for_supermarket(store)
        for store in get_supermarkets()
    }
    comparison = compare_all_methods(
        all_prods,
        budget_mdl,
        targets,
        store_catalogs=store_catalogs,
        store_mode=store_mode,
        beam_width=8,
    )
    return jsonify(comparison)


# ==========================================
# APPLICATION STATUS
# ==========================================

@app.route("/api/status")
def api_status():

    return jsonify({
        "application": "NutriTrack",
        "status": "running",
        "database": "connected",
        "products_count": len(get_all_products()),
        "nutrition_source": "USDA FoodData Central + Local Moldovan Catalog",
        "price_source": "Local supermarket dataset (Linella, Kaufland, Nr.1, Metro)"
    })


# ==========================================
# RUN SERVER
# ==========================================

if __name__ == "__main__":

    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=debug_mode
    )
