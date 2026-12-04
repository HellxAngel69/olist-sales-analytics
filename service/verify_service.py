"""Verify the service fact against the original raw CSVs, independently of the ETL."""

import argparse
import configparser
import csv
import getpass
import io
import os
import zipfile
from collections import Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent


def source_rows(archive, name):
    with archive.open(f"olist_{name}_dataset.csv") as file:
        return list(csv.DictReader(io.TextIOWrapper(file, encoding="utf-8-sig")))


def timestamp(value):
    return datetime.fromisoformat(value) if value else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/Olist_Brazilian_Ecommerce_Original.zip")
    parser.add_argument("--config", type=Path, default=ROOT / "config.ini")
    args = parser.parse_args()
    with zipfile.ZipFile(args.data) as archive:
        orders = source_rows(archive, "orders")
        customers = source_rows(archive, "customers")
        reviews = source_rows(archive, "order_reviews")

    review_counts = Counter(row["order_id"] for row in reviews)
    chosen = {}
    for row in sorted(reviews, key=lambda r: (
            r["review_answer_timestamp"], r["review_creation_date"], r["review_id"])):
        chosen[row["order_id"]] = row

    config = configparser.ConfigParser(interpolation=None)
    config.read(args.config, encoding="utf-8-sig")
    password = os.environ.get("PGPASSWORD")
    if password is None:
        password = getpass.getpass("PostgreSQL password: ")
    with psycopg.connect(**dict(config["postgresql"]), password=password) as connection:
        cursor = connection.execute("SELECT * FROM service.fact_order_service")
        columns = [col.name for col in cursor.description]
        facts = {row[0]: dict(zip(columns, row)) for row in cursor}
        cursor = connection.execute("SELECT * FROM service.dim_customer")
        columns = [col.name for col in cursor.description]
        dimension = {row[0]: dict(zip(columns, row)) for row in cursor}

    if len(facts) != len(orders) or len(dimension) != len(customers):
        raise ValueError("Fact or customer dimension row count mismatch.")
    for customer in customers:
        if dimension[customer["customer_id"]] != customer:
            raise ValueError(f"Customer attributes differ: {customer['customer_id']}")
    date_fields = ("order_purchase_timestamp", "order_approved_at",
                   "order_delivered_carrier_date", "order_delivered_customer_date",
                   "order_estimated_delivery_date")

    for order in orders:
        key = order["order_id"]
        actual = facts[key]
        purchase, approved, carrier, delivered, estimated = (
            timestamp(order[field]) for field in date_fields
        )
        valid = (order["order_status"] == "delivered" and delivered is not None
                 and estimated is not None and delivered >= purchase)
        valid_carrier = valid and carrier is not None and purchase <= carrier <= delivered
        review = chosen.get(key)
        expected = {
            "customer_id": order["customer_id"], "order_status": order["order_status"],
            "purchase_date_key": int(purchase.strftime("%Y%m%d")),
            **dict(zip(date_fields, (purchase, approved, carrier, delivered, estimated))),
            "review_id": review["review_id"] if review else None,
            "review_score": int(review["review_score"]) if review else None,
            "review_creation_date": timestamp(review["review_creation_date"]) if review else None,
            "review_answer_timestamp": timestamp(review["review_answer_timestamp"]) if review else None,
            "source_review_count": review_counts[key], "has_review": review is not None,
            "is_missing_delivered_date": order["order_status"] == "delivered" and delivered is None,
            "is_delivered_before_purchase": delivered is not None and delivered < purchase,
            "is_delivered_before_carrier": delivered is not None and carrier is not None and delivered < carrier,
            "is_carrier_before_purchase": carrier is not None and carrier < purchase,
            "is_valid_delivery_kpi": valid,
            "is_valid_carrier_kpi": valid_carrier,
            "is_late_delivery": delivered.date() > estimated.date() if valid else None,
        }
        for field, value in expected.items():
            if actual[field] != value:
                raise ValueError(f"{key}: {field} differs")
        for field, duration in (
            ("purchase_to_delivery_days", delivered - purchase if valid else None),
            ("carrier_to_delivery_days", delivered - carrier if valid_carrier else None),
        ):
            result = actual[field]
            if duration is None:
                if result is not None:
                    raise ValueError(f"{key}: {field} should be NULL")
            else:
                days = Decimal(str(duration.total_seconds())) / Decimal(86400)
                # Warehouse durations are rounded to four decimal places.
                if result is None or abs(result - days) > Decimal("0.00005000001"):
                    raise ValueError(f"{key}: {field} differs")

    print(f"PASS: {len(orders):,} service orders and {len(customers):,} customers verified against raw CSVs.")


if __name__ == "__main__":
    main()
