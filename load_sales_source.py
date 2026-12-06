"""Load and validate the four original Sales CSVs in PostgreSQL."""

import argparse
import csv
import configparser
import getpass
import os
import hashlib
import io
import json
import psycopg
import zipfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SCHEMA = "sales"
EXPECTED_SHA256 = "967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784"

# Each entry contains the source CSV, its key, and the money columns to reconcile.
TABLES = {
    "stg_orders": (
        "olist_orders_dataset.csv", ["order_id"], []
    ),
    "stg_customers": (
        "olist_customers_dataset.csv", ["customer_id"], []
    ),
    "stg_order_items": (
        "olist_order_items_dataset.csv", ["order_id", "order_item_id"],
        ["price", "freight_value"]
    ),
    "stg_order_payments": (
        "olist_order_payments_dataset.csv", ["order_id", "payment_sequential"],
        ["payment_value"]
    ),
}


def load_table(connection, archive, table, filename, keys, money_columns):
    """Keep source values as text. Cleaning and analytical tables come later."""
    with archive.open(filename) as source:
        reader = csv.DictReader(io.TextIOWrapper(source, encoding="utf-8-sig"))
        columns = reader.fieldnames
        rows = list(reader)

    # Headers come from the original ZIP whose SHA-256 is checked before loading.
    column_sql = ", ".join(f'"{column}" TEXT' for column in columns)
    target = f"{SCHEMA}.{table}"
    connection.execute(f"CREATE TABLE IF NOT EXISTS {target} ({column_sql})")
    connection.execute(f"DELETE FROM {target}")
    # COPY loads rows efficiently; write_row handles quoting and blank strings.
    with connection.cursor() as cursor:
        with cursor.copy(f"COPY {target} FROM STDIN") as copy:
            for row in rows:
                copy.write_row([row[column] for column in columns])

    loaded_rows = connection.execute(f"SELECT COUNT(*) FROM {target}").fetchone()[0]
    if loaded_rows != len(rows):
        raise ValueError(f"Row count does not match for {table}.")

    key_sql = ", ".join(keys)
    duplicate_groups = connection.execute(
        f"SELECT COUNT(*) FROM "
        f"(SELECT {key_sql} FROM {target} GROUP BY {key_sql} HAVING COUNT(*) > 1) AS duplicates"
    ).fetchone()[0]
    blank_keys = sum(any(row[key] == "" for key in keys) for row in rows)
    if duplicate_groups or blank_keys:
        raise ValueError(f"Missing or duplicate keys found in {table}.")

    totals = {}
    for column in money_columns:
        original_total = sum((Decimal(row[column]) for row in rows), Decimal(0))
        database_total = connection.execute(
            f"SELECT SUM({column}::numeric) FROM {target}"
        ).fetchone()[0]
        if original_total != database_total:
            raise ValueError(f"Money total does not match: {table}.{column}.")
        totals[column] = format(database_total, ".2f")

    # Blank optional dates are allowed. Nonblank dates must be readable.
    date_columns = [
        column for column in columns
        if column.endswith(("_date", "_timestamp")) or column == "order_approved_at"
    ]
    for column in date_columns:
        for row in rows:
            if row[column] != "":
                datetime.fromisoformat(row[column])

    print(f"  {table}: {loaded_rows:,} rows; keys and load checks passed")
    return {
        "source_file": filename,
        "source_rows": len(rows),
        "postgres_rows": loaded_rows,
        "columns": columns,
        "blank_values": {
            column: sum(row[column] == "" for row in rows) for column in columns
        },
        "duplicate_key_groups": duplicate_groups,
        "blank_key_rows": blank_keys,
        "money_totals_brl": totals,
        "nonblank_dates_parseable": True,
    }


def check_relationships(connection):
    """Check foreign-key relationships in the Sales staging tables."""
    links = [
        ("stg_orders", "customer_id", "stg_customers", "customer_id"),
        ("stg_order_items", "order_id", "stg_orders", "order_id"),
        ("stg_order_payments", "order_id", "stg_orders", "order_id"),
    ]
    results = {}
    for child, child_key, parent, parent_key in links:
        orphan_rows = connection.execute(
            f"SELECT COUNT(*) FROM {SCHEMA}.{child} AS c "
            f"LEFT JOIN {SCHEMA}.{parent} AS p ON c.{child_key} = p.{parent_key} "
            f"WHERE p.{parent_key} IS NULL"
        ).fetchone()[0]
        if orphan_rows:
            raise ValueError(f"Unmatched keys found: {child} -> {parent}.")
        results[f"{child}_to_{parent}"] = orphan_rows
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data", type=Path,
        default=ROOT / "data/raw/Olist_Brazilian_Ecommerce_Original.zip",
        help="Path to the unchanged original Olist ZIP.",
    )
    parser.add_argument("--config", type=Path, default=ROOT / "config.ini")
    args = parser.parse_args()
    source = args.data
    if not source.is_file():
        raise FileNotFoundError(f"Data ZIP not found: {source}. See README.md.")

    fingerprint = hashlib.sha256(source.read_bytes()).hexdigest()
    if fingerprint != EXPECTED_SHA256:
        raise ValueError("This ZIP differs from the audited original. Review the source first.")

    config = configparser.ConfigParser(interpolation=None)
    if not args.config.is_file():
        raise FileNotFoundError("Copy config.example.ini to config.ini first.")
    config.read(args.config, encoding="utf-8-sig")
    settings = dict(config["postgresql"])
    # Never store or print passwords. PGPASSWORD is optional for automated runs.
    password = os.environ.get("PGPASSWORD")
    if password is None:
        password = getpass.getpass("PostgreSQL password: ")

    report = ROOT / "reports/stage1_checks.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    summary = {"stage": 1, "database": "PostgreSQL", "source_sha256": fingerprint, "tables": {}}

    # The context commits on success, rolls back on error and closes the connection.
    with psycopg.connect(**settings, password=password, connect_timeout=5) as connection:
        connection.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
        with zipfile.ZipFile(source) as archive:
            for table, (filename, keys, money_columns) in TABLES.items():
                summary["tables"][table] = load_table(
                    connection, archive, table, filename, keys, money_columns
                )
        # Unique indexes make both key checks and relationship joins practical.
        for table, (filename, keys, money_columns) in TABLES.items():
            connection.execute(
                f"CREATE UNIQUE INDEX IF NOT EXISTS idx_{table}_key "
                f"ON {SCHEMA}.{table} ({', '.join(keys)})"
            )
        summary["orphan_rows"] = check_relationships(connection)

    summary["status"] = "passed"
    report.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nSales source load passed.\nPostgreSQL schema: {SCHEMA}\nChecks: {report}")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, KeyError, configparser.Error, psycopg.Error, zipfile.BadZipFile) as error:
        raise SystemExit(f"Sales source load stopped: {error}")
