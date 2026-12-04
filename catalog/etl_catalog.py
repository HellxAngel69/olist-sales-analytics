"""Load and validate the product and seller data mart."""
import argparse
import configparser
import getpass
import hashlib
import os
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
import psycopg

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "translation": "product_category_name_translation.csv",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_data(path):
    with ZipFile(path) as archive:
        frames = {}
        for name, filename in FILES.items():
            matches = [entry for entry in archive.namelist() if Path(entry).name == filename]
            check(len(matches) == 1, f"Expected exactly one {filename}")
            with archive.open(matches[0]) as source:
                frames[name] = pd.read_csv(source, dtype=str)
    return frames


def nullable(value):
    return None if pd.isna(value) else value


def money(value):
    return Decimal(value).quantize(Decimal("0.01"))


def copy_rows(cur, table, columns, rows):
    # Table and column names are fixed internal constants.
    with cur.copy(f"COPY catalog.{table} ({columns}) FROM STDIN") as copy:
        for row in rows:
            copy.write_row(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/Olist_Brazilian_Ecommerce_Original.zip")
    parser.add_argument("--config", type=Path, default=ROOT / "config.ini")
    args = parser.parse_args()
    config = configparser.ConfigParser(interpolation=None)
    check(bool(config.read(args.config, encoding="utf-8-sig")), "Copy config.example.ini to config.ini first")
    settings = dict(config["postgresql"])
    password = os.environ.get("PGPASSWORD")
    if password is None:
        password = getpass.getpass("PostgreSQL password: ")

    fingerprint = hashlib.sha256(args.data.read_bytes()).hexdigest()
    check(fingerprint == "967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784", "Unexpected source ZIP fingerprint")
    frames = read_data(args.data)
    orders, items, products, sellers, translation = (frames[k] for k in FILES)
    for frame, key in [(orders, "order_id"), (products, "product_id"),
                       (sellers, "seller_id"), (translation, "product_category_name")]:
        check(frame[key].notna().all() and frame[key].is_unique, f"Invalid key: {key}")
    check(items[["order_id", "order_item_id"]].notna().all().all()
          and not items.duplicated(["order_id", "order_item_id"]).any(), "Invalid item grain")
    for frame, key in [(orders, "order_id"), (products, "product_id"), (sellers, "seller_id")]:
        check(items[key].isin(frame[key]).all(), f"Orphan {key}")
    sellers["seller_zip_code_prefix"] = sellers["seller_zip_code_prefix"].str.strip().str.zfill(5)
    check(sellers["seller_zip_code_prefix"].str.fullmatch(r"\d{5}").fillna(False).all(), "Invalid ZIP")
    products = products.merge(translation, on="product_category_name", how="left", validate="many_to_one")
    products["category_name"] = products["product_category_name_english"].fillna(
        products["product_category_name"]).fillna("Unknown").replace("", "Unknown")

    purchase = pd.to_datetime(orders["order_purchase_timestamp"], errors="raise")
    check(purchase.notna().all(), "Missing purchase date")
    calendar = pd.date_range(purchase.min().normalize(), purchase.max().normalize())
    merged = items.merge(orders[["order_id", "order_status", "order_purchase_timestamp"]],
                         on="order_id", how="left", validate="many_to_one")
    expected = (len(items), items.order_id.nunique(), sum(map(money, items.price)),
                sum(map(money, items.freight_value)))
    months = merged.order_purchase_timestamp.str[:7]
    window = merged[(merged.order_status == "delivered") & months.between("2017-01", "2018-08")]
    expected_window = (len(window), window.order_id.nunique(), sum(map(money, window.price)),
                       sum(map(money, window.freight_value)), window.order_purchase_timestamp.str[:7].nunique())
    # Context manager commits only after all validation passes, otherwise rolls back.
    with psycopg.connect(**settings, password=password, connect_timeout=5) as conn:
        with conn.cursor() as cur:
            cur.execute((HERE / "sql/01_schema.sql").read_text(encoding="utf-8"))
            cur.execute("ALTER TABLE catalog.dim_seller ALTER COLUMN seller_zip_code_prefix TYPE VARCHAR(10) USING seller_zip_code_prefix::text")
            cur.execute("TRUNCATE catalog.fact_order_items, catalog.dim_product, catalog.dim_seller, catalog.dim_date RESTART IDENTITY")
            copy_rows(cur, "dim_date", "date_key,full_date,year,quarter,month,month_name,year_month,day_of_month,day_of_week",
                      ((int(d.strftime("%Y%m%d")), d.date(), d.year, d.quarter, d.month,
                        d.month_name(), d.strftime("%Y-%m"), d.day, d.dayofweek + 1) for d in calendar))
            copy_rows(cur, "dim_product", "product_id,category_original,category_name,product_name_length,product_description_length,product_photos_qty,product_weight_g,product_length_cm,product_height_cm,product_width_cm",
                      ((p.product_id, nullable(p.product_category_name), p.category_name,
                        int(Decimal(p.product_name_lenght)) if pd.notna(p.product_name_lenght) else None,
                        int(Decimal(p.product_description_lenght)) if pd.notna(p.product_description_lenght) else None,
                        nullable(p.product_photos_qty), nullable(p.product_weight_g),
                        nullable(p.product_length_cm), nullable(p.product_height_cm),
                        nullable(p.product_width_cm)) for p in products.itertuples(index=False)))
            copy_rows(cur, "dim_seller", "seller_id,seller_zip_code_prefix,seller_city,seller_state",
                      ((s.seller_id, s.seller_zip_code_prefix, nullable(s.seller_city),
                        nullable(s.seller_state)) for s in sellers.itertuples(index=False)))
            product_map = dict(cur.execute("SELECT product_id,product_key FROM catalog.dim_product").fetchall())
            seller_map = dict(cur.execute("SELECT seller_id,seller_key FROM catalog.dim_seller").fetchall())
            copy_rows(cur, "fact_order_items", "order_id,order_item_id,date_key,product_key,seller_key,order_status,shipping_limit_date,price,freight_value",
                      ((r.order_id, int(r.order_item_id), int(pd.Timestamp(r.order_purchase_timestamp).strftime("%Y%m%d")),
                        product_map[r.product_id], seller_map[r.seller_id], nullable(r.order_status),
                        nullable(r.shipping_limit_date), money(r.price), money(r.freight_value))
                       for r in merged.itertuples(index=False)))
            actual = cur.execute("SELECT COUNT(*),COUNT(DISTINCT order_id),SUM(price),SUM(freight_value) FROM catalog.fact_order_items").fetchone()
            check(actual == expected, f"Source reconciliation failed: {actual} != {expected}")
            check(cur.execute("SELECT COUNT(*) FROM catalog.dim_date").fetchone()[0] == len(calendar), "Calendar mismatch")
            check(cur.execute("SELECT COUNT(*) FROM catalog.dim_seller WHERE seller_zip_code_prefix LIKE '0%'").fetchone()[0]
                  == sellers.seller_zip_code_prefix.str.startswith("0").sum(), "Leading-zero mismatch")
            actual_window = cur.execute("""
                SELECT COUNT(*), COUNT(DISTINCT f.order_id), SUM(f.price), SUM(f.freight_value), COUNT(DISTINCT d.year_month)
                FROM catalog.fact_order_items f JOIN catalog.dim_date d USING (date_key)
                WHERE f.order_status = 'delivered' AND d.year_month BETWEEN '2017-01' AND '2018-08'
            """).fetchone()
            check(actual_window == expected_window, f"Report window mismatch: {actual_window} != {expected_window}")
    print(f"Catalog committed: {actual[0]:,} items; {actual[1]:,} orders; BRL {actual[2]:,.2f}; freight BRL {actual[3]:,.2f}")
    print(f"Delivered report window: {actual_window}")


if __name__ == "__main__":
    main()
