
import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).with_name("nutritrack.db")


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                category TEXT NOT NULL,
                usda_fdc_id TEXT,
                calories REAL,
                protein_g REAL,
                fat_g REAL,
                carbs_g REAL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS price_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                supermarket TEXT NOT NULL,
                price_mdl REAL NOT NULL,
                package_quantity REAL NOT NULL,
                package_unit TEXT NOT NULL,
                price_per_kg_or_liter REAL,
                date_collected TEXT NOT NULL,
                product_url TEXT,
                FOREIGN KEY (product_id)
                    REFERENCES products(id)
                    ON DELETE CASCADE
            )
        """)

        # Safely update older databases
        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(products)"
            ).fetchall()
        }

        new_columns = {
            "calories": "REAL",
            "protein_g": "REAL",
            "fat_g": "REAL",
            "carbs_g": "REAL"
        }

        for column, data_type in new_columns.items():
            if column not in existing_columns:
                connection.execute(
                    f"ALTER TABLE products ADD COLUMN {column} {data_type}"
                )

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_product_name
            ON products(product_name)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_price_product
            ON price_records(product_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_supermarket
            ON price_records(supermarket)
        """)

    print("NutriTrack database initialized successfully!")


# ==========================================
# ADD PRODUCT
# ==========================================

def add_product(product_name, category, usda_fdc_id=None):

    with get_connection() as connection:

        existing = connection.execute("""
            SELECT id FROM products
            WHERE LOWER(product_name) = LOWER(?)
        """, (product_name,)).fetchone()

        if existing:
            return existing["id"]

        cursor = connection.execute("""
            INSERT INTO products (
                product_name,
                category,
                usda_fdc_id
            )
            VALUES (?, ?, ?)
        """, (product_name, category, usda_fdc_id))

        return cursor.lastrowid


# ==========================================
# UPDATE NUTRITION DATA
# ==========================================

def update_nutrition(
    product_id,
    calories,
    protein_g,
    fat_g,
    carbs_g,
    usda_fdc_id=None
):

    with get_connection() as connection:

        connection.execute("""
            UPDATE products
            SET calories = ?,
                protein_g = ?,
                fat_g = ?,
                carbs_g = ?,
                usda_fdc_id = COALESCE(?, usda_fdc_id)
            WHERE id = ?
        """, (
            calories,
            protein_g,
            fat_g,
            carbs_g,
            usda_fdc_id,
            product_id
        ))


# ==========================================
# ADD SUPERMARKET PRICE
# ==========================================

def add_price(
    product_id,
    supermarket,
    price_mdl,
    package_quantity,
    package_unit,
    date_collected,
    product_url=None
):

    if price_mdl <= 0 or package_quantity <= 0:
        raise ValueError("Price and package quantity must be positive.")

    unit = package_unit.lower()

    if unit in ("kg", "l"):
        normalized_price = price_mdl / package_quantity
    elif unit in ("g", "ml"):
        normalized_price = price_mdl / package_quantity * 1000
    else:
        normalized_price = None

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO price_records (
                product_id,
                supermarket,
                price_mdl,
                package_quantity,
                package_unit,
                price_per_kg_or_liter,
                date_collected,
                product_url
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            product_id,
            supermarket,
            price_mdl,
            package_quantity,
            package_unit,
            normalized_price,
            date_collected,
            product_url
        ))

        return cursor.lastrowid


# ==========================================
# SEARCH PRODUCTS
# ==========================================

def search_products(query):

    with get_connection() as connection:

        results = connection.execute("""
            SELECT *
            FROM products
            WHERE product_name LIKE ?
            ORDER BY product_name
        """, (f"%{query}%",)).fetchall()

        return [dict(row) for row in results]


# ==========================================
# GET PRODUCT PRICES
# ==========================================

def get_product_prices(product_id):

    with get_connection() as connection:

        results = connection.execute("""
            SELECT
                products.product_name,
                price_records.supermarket,
                price_records.price_mdl,
                price_records.package_quantity,
                price_records.package_unit,
                price_records.price_per_kg_or_liter,
                price_records.date_collected,
                price_records.product_url
            FROM price_records
            JOIN products
                ON products.id = price_records.product_id
            WHERE products.id = ?
            ORDER BY price_records.price_per_kg_or_liter ASC
        """, (product_id,)).fetchall()

        return [dict(row) for row in results]


# ==========================================
# GET ALL PRODUCTS
# ==========================================

def get_all_products():

    with get_connection() as connection:

        results = connection.execute("""
            SELECT *
            FROM products
            ORDER BY category, product_name
        """).fetchall()

        return [dict(row) for row in results]
