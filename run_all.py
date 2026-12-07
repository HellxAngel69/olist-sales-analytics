"""Load the Olist warehouse and validate consistency across its three schemas."""

import argparse
import configparser
import getpass
import os
import subprocess
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/Olist_Brazilian_Ecommerce_Original.zip")
    parser.add_argument("--config", type=Path, default=ROOT / "config.ini")
    args = parser.parse_args()
    if not args.config.is_file():
        raise FileNotFoundError("Copy config.example.ini to config.ini first.")
    config = configparser.ConfigParser(interpolation=None)
    config.read(args.config, encoding="utf-8-sig")
    settings = dict(config["postgresql"])
    password = os.environ.get("PGPASSWORD")
    if password is None:
        password = getpass.getpass("PostgreSQL password: ")
    env = dict(os.environ, PGPASSWORD=password)
    for script in ("run_pipeline.py", "catalog/etl_catalog.py", "service/etl/etl_service.py"):
        print(f"\n=== {script} ===", flush=True)
        subprocess.run([sys.executable, str(ROOT / script), "--data", str(args.data.resolve()),
                        "--config", str(args.config.resolve())], env=env, check=True)

    # Integration audit only; each loader is independent.
    with psycopg.connect(**settings, password=password, connect_timeout=5) as connection:
        mismatch, orders = connection.execute("""
            SELECT COUNT(*) FILTER (WHERE s.order_id IS NULL OR t.order_id IS NULL
                OR s.customer_id IS DISTINCT FROM t.customer_id
                OR s.order_status IS DISTINCT FROM t.order_status
                OR s.date_key IS DISTINCT FROM d.full_date),
                COUNT(*)
            FROM sales.fact_orders s
            FULL JOIN service.fact_order_service t ON s.order_id = t.order_id
            LEFT JOIN service.dim_date d ON t.purchase_date_key = d.date_key
        """).fetchone()
        if mismatch or orders != 99441:
            raise ValueError(f"Cross-module order audit failed: {mismatch} mismatches, {orders} orders.")
        catalog_mismatch, catalog_rows = connection.execute("""
            SELECT COUNT(*) FILTER (WHERE s.order_id IS NULL OR f.order_status IS DISTINCT FROM s.order_status
                OR d.full_date IS DISTINCT FROM s.date_key), COUNT(*)
            FROM catalog.fact_order_items f
            LEFT JOIN sales.fact_orders s ON f.order_id = s.order_id
            LEFT JOIN catalog.dim_date d ON f.date_key = d.date_key
        """).fetchone()
        if catalog_mismatch or catalog_rows != 112650:
            raise ValueError(f"Catalog order audit failed: {catalog_mismatch} mismatches, {catalog_rows} item rows.")
        amount_mismatches = connection.execute("""
            WITH items AS (
                SELECT order_id, COUNT(*) AS item_count,
                       SUM(price * 100) AS merchandise_cents,
                       SUM(freight_value * 100) AS freight_cents
                FROM catalog.fact_order_items GROUP BY order_id
            )
            SELECT COUNT(*) FROM sales.fact_orders s
            LEFT JOIN items i USING (order_id)
            WHERE s.item_count IS DISTINCT FROM COALESCE(i.item_count, 0)
               OR s.merchandise_cents IS DISTINCT FROM i.merchandise_cents
               OR s.freight_cents IS DISTINCT FROM i.freight_cents
        """).fetchone()[0]
        if amount_mismatches:
            raise ValueError(f"Sales/catalog monetary audit failed: {amount_mismatches} orders.")
    print(f"\nWarehouse audit passed: {orders:,} orders and {catalog_rows:,} item rows reconcile.")
    print("Dashboards: Dashboards/Sales/01 Sales.pbip | Dashboards/Catalog/02 Catalog.pbix | Dashboards/Service/03 Service.pbip")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, psycopg.Error, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Combined pipeline stopped: {error}")
