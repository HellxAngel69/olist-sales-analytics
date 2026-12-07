"""Run Sales source load, warehouse build, checks and dashboard export."""

import argparse
import configparser
import csv
import getpass
import json
import os
import subprocess
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent


def scalar(connection, query):
    return connection.execute(query).fetchone()[0]


def check_warehouse(connection):
    # Compare the warehouse directly with staging, not with itself.
    checks = {
        "order_rows": (
            "SELECT COUNT(*) FROM sales.fact_orders",
            "SELECT COUNT(*) FROM sales.stg_orders"),
        "customer_rows": (
            "SELECT COUNT(*) FROM sales.dim_customer",
            "SELECT COUNT(*) FROM sales.stg_customers"),
        "total_item_rows": (
            "SELECT SUM(item_count) FROM sales.fact_orders",
            "SELECT COUNT(*) FROM sales.stg_order_items"),
        "total_payment_rows": (
            "SELECT SUM(payment_count) FROM sales.fact_orders",
            "SELECT COUNT(*) FROM sales.stg_order_payments"),
        "merchandise_cents": (
            "SELECT SUM(merchandise_cents) FROM sales.fact_orders",
            "SELECT SUM((price::numeric * 100)::bigint) FROM sales.stg_order_items"),
        "freight_cents": (
            "SELECT SUM(freight_cents) FROM sales.fact_orders",
            "SELECT SUM((freight_value::numeric * 100)::bigint) FROM sales.stg_order_items"),
        "payment_cents": (
            "SELECT SUM(payment_cents) FROM sales.fact_orders",
            "SELECT SUM((payment_value::numeric * 100)::bigint) FROM sales.stg_order_payments"),
        "dashboard_rows": (
            "SELECT COUNT(*) FROM sales.v_dashboard_orders",
            "SELECT COUNT(*) FROM sales.stg_orders"),
        "dashboard_distinct_orders": (
            "SELECT COUNT(DISTINCT order_id) FROM sales.v_dashboard_orders",
            "SELECT COUNT(*) FROM sales.stg_orders"),
    }
    results = {}
    for name, (warehouse_query, source_query) in checks.items():
        actual = scalar(connection, warehouse_query)
        expected = scalar(connection, source_query)
        if actual is None or actual != expected:
            raise ValueError(f"Warehouse check failed: {name}: {actual} != {expected}")
        results[name] = int(actual)
    # NULL is preserved when a child table has no order. A missing record is not zero.
    invalid = scalar(connection, """
        SELECT COUNT(*) FROM sales.fact_orders
        WHERE missing_items <> (item_count = 0)
           OR missing_payment <> (payment_count = 0)
           OR missing_items <> (merchandise_cents IS NULL)
           OR missing_items <> (freight_cents IS NULL)
           OR missing_payment <> (payment_cents IS NULL)
    """)
    if invalid or not results["order_rows"]:
        raise ValueError("Missing-value flags or order population are invalid.")
    results["invalid_missing_flags"] = invalid
    return results


def export_query(connection, query, path):
    cursor = connection.execute(query)
    fields = [column.name for column in cursor.description]
    with path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(fields)
        writer.writerows(cursor)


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
    environment = dict(os.environ, PGPASSWORD=password)

    print("[1/4] Load and validate the four source CSVs", flush=True)
    subprocess.run([sys.executable, str(ROOT / "load_sales_source.py"),
                    "--data", str(args.data.resolve()), "--config", str(args.config.resolve())],
                   env=environment, check=True)

    print("\n[2/4] Build sales dimensions and order fact", flush=True)
    with psycopg.connect(**settings, password=password, connect_timeout=5) as connection:
        connection.execute((ROOT / "sql/02_build_warehouse.sql").read_text(encoding="utf-8"))
        print("[3/4] Reconcile the warehouse against staging", flush=True)
        checks = check_warehouse(connection)
    # The build is committed only after all checks pass.
    report_dir = ROOT / "reports"
    export_dir = ROOT / "data/processed"
    report_dir.mkdir(exist_ok=True)
    export_dir.mkdir(parents=True, exist_ok=True)
    print("[4/4] Export SQL results and Power BI backup data", flush=True)
    with psycopg.connect(**settings, password=password, connect_timeout=5) as connection:
        sql = (ROOT / "sql/03_analysis.sql").read_text(encoding="utf-8")
        names = ["monthly_sales", "sales_kpis", "repeat_buyers", "payment_checks", "state_sales"]
        queries = [part for part in sql.split(";") if part.strip()]
        if len(queries) != len(names):
            raise ValueError("Expected five analytical SQL statements.")
        for name, query in zip(names, queries):
            export_query(connection, query, report_dir / f"{name}.csv")
        export_query(connection, "SELECT * FROM sales.v_dashboard_orders ORDER BY order_id",
                     export_dir / "dashboard_orders.csv")
    (report_dir / "warehouse_checks.json").write_text(
        json.dumps({"status": "passed", **checks}, indent=2) + "\n", encoding="utf-8")
    print(f"\nPipeline completed: {checks['order_rows']:,} orders; all checks passed.")
    print("Open Dashboards/Sales/01 Sales.pbip and select Refresh. See docs/POWER_BI.md.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, psycopg.Error, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Pipeline stopped: {error}")
