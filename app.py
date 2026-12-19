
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
    update_nutrition
)

# ==========================================
# CONFIGURATION
# ==========================================

load_dotenv()

app = Flask(__name__)

USDA_URL = "https://api.nal.usda.gov/fdc/v1/foods/search"

initialize_database()


# ==========================================
# CSV IMPORT
# ==========================================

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

                    product_id = add_product(
                        name,
                        category,
                        row.get("usda_fdc_id", "").strip() or None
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
                        row.get("product_url", "").strip() or None
                    )

                    imported += 1

                except (ValueError, KeyError, TypeError):
                    skipped += 1

        print(f"Imported price records: {imported}")
        print(f"Skipped rows: {skipped}")

    except (PermissionError, OSError) as error:
        print("CSV import error:", error)


import_prices_from_csv()


# ==========================================
# USDA NUTRITION SEARCH
# ==========================================

def get_usda_nutrition(product_name):

    api_key = os.getenv("USDA_API_KEY")

    if not api_key:
        raise ValueError("USDA API key is missing.")

    response = requests.get(
        USDA_URL,
        params={
            "query": product_name,
            "api_key": api_key,
            "pageSize": 10
        },
        timeout=20
    )

    response.raise_for_status()

    foods = response.json().get("foods", [])

    if not foods:
        return None

    # Prefer Foundation and SR Legacy records
    preferred = [
        food for food in foods
        if food.get("dataType") in ["Foundation", "SR Legacy"]
    ]

    food = preferred[0] if preferred else foods[0]

    nutrients = {}

    for nutrient in food.get("foodNutrients", []):

        nutrient_id = nutrient.get("nutrientId")
        value = nutrient.get("value")

        if value is None:
            continue

        nutrients[nutrient_id] = float(value)

    # USDA nutrient IDs per 100 g:
    # 1008 = Energy (kcal)
    # 1003 = Protein (g)
    # 1004 = Total lipid / Fat (g)
    # 1005 = Carbohydrate (g)

    calories = next((nutrients.get(nutrient_id) for nutrient_id in (1008, 2047, 2048)
                     if nutrients.get(nutrient_id) is not None), None)
    protein = nutrients.get(1003)
    fat = nutrients.get(1004)
    carbs = nutrients.get(1005)

    if calories is None:
        return None

    return {
        "fdc_id": food.get("fdcId"),
        "description": food.get("description"),
        "data_type": food.get("dataType"),
        "calories": calories,
        "protein_g": protein,
        "fat_g": fat,
        "carbs_g": carbs
    }


# ==========================================
# ENRICH ONE PRODUCT
# ==========================================

def enrich_product(product):

    nutrition = get_usda_nutrition(product["product_name"])

    if not nutrition:
        return None

    update_nutrition(
        product_id=product["id"],
        calories=nutrition["calories"],
        protein_g=nutrition["protein_g"],
        fat_g=nutrition["fat_g"],
        carbs_g=nutrition["carbs_g"],
        usda_fdc_id=nutrition["fdc_id"]
    )

    return nutrition


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():
    return send_from_directory(".", "index.html")


# ==========================================
# USDA FOOD SEARCH API
# ==========================================

@app.route("/api/search-food")
def search_food():

    query = request.args.get("query", "").strip()

    if not query:
        return jsonify({"error": "Please enter a food name"}), 400

    try:
        nutrition = get_usda_nutrition(query)

        if not nutrition:
            return jsonify({"error": "No matching USDA food found"}), 404

        return jsonify(nutrition)

    except ValueError as error:
        return jsonify({"error": str(error)}), 500

    except requests.RequestException:
        return jsonify({"error": "Could not connect to USDA"}), 502


# ==========================================
# PRODUCT DATABASE
# ==========================================

@app.route("/api/products")
def products():

    query = request.args.get("query", "").strip()

    if query:
        results = search_products(query)
    else:
        results = get_all_products()

    return jsonify(results)


# ==========================================
# ENRICH ALL PRODUCTS WITH USDA DATA
# ==========================================

@app.route("/api/products/enrich-nutrition", methods=["POST"])
def enrich_all_products():

    products_list = get_all_products()

    updated = []
    failed = []

    for product in products_list:

        if product.get("calories") is not None:
            continue

        try:
            nutrition = enrich_product(product)

            if nutrition:
                updated.append({
                    "product": product["product_name"],
                    "nutrition": nutrition
                })
            else:
                failed.append(product["product_name"])

        except (requests.RequestException, ValueError) as error:
            failed.append({
                "product": product["product_name"],
                "error": str(error)
            })

    return jsonify({
        "updated_count": len(updated),
        "failed_count": len(failed),
        "updated_products": updated,
        "failed_products": failed
    })


# ==========================================
# ENRICH ONE PRODUCT
# ==========================================

@app.route("/api/products/<int:product_id>/nutrition", methods=["POST"])
def enrich_one_product(product_id):

    product = next(
        (
            item for item in get_all_products()
            if item["id"] == product_id
        ),
        None
    )

    if not product:
        return jsonify({"error": "Product not found"}), 404

    try:
        nutrition = enrich_product(product)

        if not nutrition:
            return jsonify({"error": "No USDA nutrition data found"}), 404

        return jsonify({
            "product": product["product_name"],
            "nutrition": nutrition
        })

    except ValueError as error:
        return jsonify({"error": str(error)}), 500

    except requests.RequestException:
        return jsonify({"error": "USDA connection failed"}), 502


# ==========================================
# SUPERMARKET PRICES
# ==========================================

@app.route("/api/products/<int:product_id>/prices")
def product_prices(product_id):

    return jsonify(get_product_prices(product_id))


# ==========================================
# APPLICATION STATUS
# ==========================================

@app.route("/api/status")
def api_status():

    return jsonify({
        "application": "NutriTrack",
        "status": "running",
        "database": "connected",
        "nutrition_source": "USDA FoodData Central",
        "price_source": "Local supermarket dataset"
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
