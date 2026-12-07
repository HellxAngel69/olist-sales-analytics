"""
Idempotent ETL Pipeline for Module 3: Delivery & Reviews (schema: service)
Reads raw Olist CSV files, applies deterministic review deduplication and
data quality flags, and loads into PostgreSQL schema `service`.
"""

import argparse
import configparser
import csv
import getpass
import hashlib
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT = BASE_DIR.parent
EXPECTED_SHA256 = "967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784"


def extract(data_zip: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read the same audited ZIP as Sales, preserving source IDs and ZIP prefixes."""
    print(f"[1/3] Reading source ZIP: {data_zip}")
    with data_zip.open("rb") as source:
        fingerprint = hashlib.sha256(source.read()).hexdigest()
    if fingerprint != EXPECTED_SHA256:
        raise ValueError("The ZIP does not match the audited Olist dataset.")
    with zipfile.ZipFile(data_zip) as archive:
        frames = []
        for name in ("orders", "customers", "order_reviews"):
            with archive.open(f"olist_{name}_dataset.csv") as source:
                frames.append(pd.read_csv(source, dtype=str, keep_default_na=False, na_values=[""]))
    orders, customers, reviews = frames
    for frame, key in ((orders, "order_id"), (customers, "customer_id")):
        if frame[key].isna().any() or not frame[key].is_unique:
            raise ValueError(f"Missing or duplicate {key}.")
    if not orders["customer_id"].isin(customers["customer_id"]).all():
        raise ValueError("Orders reference unknown customers.")
    if not reviews["order_id"].isin(orders["order_id"]).all():
        raise ValueError("Reviews reference unknown orders.")
    return orders, customers, reviews


def transform(
    orders: pd.DataFrame,
    customers: pd.DataFrame,
    reviews: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Clean timestamps, deduplicate reviews, compute delivery KPIs and quality flags."""
    print("[2/3] Transforming dimensions and fact table...")

    order_date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in order_date_cols:
        orders[col] = pd.to_datetime(orders[col])

    reviews["review_score"] = pd.to_numeric(reviews["review_score"])
    reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"])
    reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"])

    # Build dim_date covering full purchase date range
    min_date = orders["order_purchase_timestamp"].dt.normalize().min()
    max_date = orders["order_purchase_timestamp"].dt.normalize().max()
    dates = pd.date_range(start=min_date, end=max_date, freq="D")

    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y%m%d").astype(int),
        "full_date": dates.date,
        "year": dates.year,
        "quarter": dates.quarter,
        "month": dates.month,
        "year_month": dates.strftime("%Y-%m"),
        "day_of_week": dates.dayofweek + 1,  # 1 = Monday ... 7 = Sunday
        "is_core_period": (dates >= "2017-01-01") & (dates <= "2018-08-31"),
    })

    dim_customer = (
        customers[[
            "customer_id",
            "customer_unique_id",
            "customer_zip_code_prefix",
            "customer_city",
            "customer_state",
        ]]
        .drop_duplicates(subset=["customer_id"])
        .copy()
    )

    rev_counts = (
        reviews.groupby("order_id")
        .size()
        .rename("source_review_count")
        .reset_index()
    )

    rev_dedup = (
        reviews.sort_values(
            by=["review_answer_timestamp", "review_creation_date", "review_id"],
            ascending=[True, True, True],
            na_position="first",
        )
        .drop_duplicates(subset=["order_id"], keep="last")
        [[
            "order_id",
            "review_id",
            "review_score",
            "review_creation_date",
            "review_answer_timestamp",
        ]]
    )

    fact = orders.merge(rev_counts, on="order_id", how="left")
    fact["source_review_count"] = fact["source_review_count"].fillna(0).astype(int)
    fact = fact.merge(rev_dedup, on="order_id", how="left")

    fact["purchase_date_key"] = fact["order_purchase_timestamp"].dt.strftime("%Y%m%d").astype(int)
    fact["has_review"] = fact["source_review_count"] > 0
    fact["review_score"] = fact["review_score"].astype("Int64")

    # Data quality anomaly flags (preserve raw rows without deletion)
    fact["is_missing_delivered_date"] = (
        (fact["order_status"] == "delivered")
        & fact["order_delivered_customer_date"].isna()
    )
    fact["is_delivered_before_purchase"] = (
        fact["order_delivered_customer_date"] < fact["order_purchase_timestamp"]
    ).fillna(False)
    fact["is_delivered_before_carrier"] = (
        fact["order_delivered_customer_date"] < fact["order_delivered_carrier_date"]
    ).fillna(False)
    fact["is_carrier_before_purchase"] = (
        fact["order_delivered_carrier_date"] < fact["order_purchase_timestamp"]
    ).fillna(False)

    valid_delivery = (
        (fact["order_status"] == "delivered")
        & fact["order_delivered_customer_date"].notna()
        & fact["order_estimated_delivery_date"].notna()
        & (~fact["is_delivered_before_purchase"])
    )
    fact["is_valid_delivery_kpi"] = valid_delivery

    # Compare calendar dates for late delivery flag
    fact["is_late_delivery"] = pd.Series(None, index=fact.index, dtype="object")
    fact.loc[valid_delivery, "is_late_delivery"] = (
        fact.loc[valid_delivery, "order_delivered_customer_date"].dt.date
        > fact.loc[valid_delivery, "order_estimated_delivery_date"].dt.date
    )

    fact["purchase_to_delivery_days"] = np.nan
    fact.loc[valid_delivery, "purchase_to_delivery_days"] = (
        (
            fact.loc[valid_delivery, "order_delivered_customer_date"]
            - fact.loc[valid_delivery, "order_purchase_timestamp"]
        ).dt.total_seconds()
        / 86400.0
    ).round(4)

    valid_carrier = (
        valid_delivery
        & fact["order_delivered_carrier_date"].notna()
        & (~fact["is_carrier_before_purchase"])
        & (~fact["is_delivered_before_carrier"])
    )
    fact["is_valid_carrier_kpi"] = valid_carrier
    fact["carrier_to_delivery_days"] = np.nan
    fact.loc[valid_carrier, "carrier_to_delivery_days"] = (
        (
            fact.loc[valid_carrier, "order_delivered_customer_date"]
            - fact.loc[valid_carrier, "order_delivered_carrier_date"]
        ).dt.total_seconds()
        / 86400.0
    ).round(4)

    fact_cols = [
        "order_id",
        "purchase_date_key",
        "customer_id",
        "order_status",
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
        "review_id",
        "review_score",
        "review_creation_date",
        "review_answer_timestamp",
        "source_review_count",
        "has_review",
        "is_missing_delivered_date",
        "is_delivered_before_purchase",
        "is_delivered_before_carrier",
        "is_carrier_before_purchase",
        "is_valid_delivery_kpi",
        "is_late_delivery",
        "purchase_to_delivery_days",
        "is_valid_carrier_kpi",
        "carrier_to_delivery_days",
    ]
    return dim_date, dim_customer, fact[fact_cols]


def copy_frame(connection, table, frame):
    """COPY normalized Python scalars; NULL stays NULL."""
    def value(item):
        if pd.isna(item):
            return None
        if isinstance(item, pd.Timestamp):
            return item.to_pydatetime()
        if isinstance(item, np.generic):
            return item.item()
        return item

    columns = ", ".join(frame.columns)
    with connection.cursor().copy(f"COPY service.{table} ({columns}) FROM STDIN") as copy:
        for row in frame.itertuples(index=False, name=None):
            copy.write_row([value(item) for item in row])


def load(connection, dim_date, dim_customer, fact):
    """Create once and reload only service tables in the same transaction."""
    print("[3/3] Loading and auditing PostgreSQL schema service...")
    connection.execute((BASE_DIR / "sql/schema.sql").read_text(encoding="utf-8"))
    connection.execute("TRUNCATE service.fact_order_service, service.dim_customer, service.dim_date")
    copy_frame(connection, "dim_date", dim_date)
    copy_frame(connection, "dim_customer", dim_customer)
    copy_frame(connection, "fact_order_service", fact)

    cursor = connection.execute((BASE_DIR / "sql/audit.sql").read_text(encoding="utf-8"))
    audit = dict(zip([column.name for column in cursor.description], cursor.fetchone()))
    expected = {
        "total_orders": 99441, "distinct_orders": 99441,
        "multi_review_orders": 547, "missing_review_orders": 768,
        "delivered_orders": 96478, "delivered_missing_date": 8,
        "valid_delivery_orders": 96470, "late_orders": 6534,
        "delivered_before_purchase": 0, "delivered_before_carrier": 23,
        "carrier_before_purchase": 166,
    }
    for name, count in expected.items():
        if audit[name] != count:
            raise ValueError(f"Service audit failed: {name}: {audit[name]} != {count}")
    for table, frame in (("dim_date", dim_date), ("dim_customer", dim_customer)):
        actual = connection.execute(f"SELECT COUNT(*) FROM service.{table}").fetchone()[0]
        if actual != len(frame):
            raise ValueError(f"Row count differs for service.{table}.")
    source_reviews = connection.execute(
        "SELECT SUM(source_review_count) FROM service.fact_order_service"
    ).fetchone()[0]
    if source_reviews != 99224:
        raise ValueError("Review counts do not reconcile to the source.")
    print(f"  {audit['total_orders']:,} orders; {source_reviews:,} source reviews; "
          f"late rate {audit['late_rate_pct']}%; checks passed")


def export_results(connection, output):
    output.mkdir(parents=True, exist_ok=True)
    names = ["q1_late_rate_by_state", "q2_monthly_delivery_trend",
             "q3_review_by_late_status", "q4_data_quality_by_status"]
    queries = [q for q in (BASE_DIR / "sql/queries.sql").read_text(encoding="utf-8").split(";") if q.strip()]
    if len(queries) != len(names):
        raise ValueError("Expected four analysis queries.")
    queries.append((BASE_DIR / "sql/audit.sql").read_text(encoding="utf-8"))
    names.append("audit")
    for name, query in zip(names, queries):
        cursor = connection.execute(query)
        with (output / f"{name}.csv").open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([column.name for column in cursor.description])
            writer.writerows(cursor)


def main():
    parser = argparse.ArgumentParser(description="Load and validate Service independent service module.")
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
    orders, customers, reviews = extract(args.data)
    dim_date, dim_customer, fact = transform(orders, customers, reviews)
    with psycopg.connect(**settings, password=password, connect_timeout=5) as connection:
        load(connection, dim_date, dim_customer, fact)
    with psycopg.connect(**settings, password=password, connect_timeout=5) as connection:
        export_results(connection, ROOT / "reports/service")
    print("Service pipeline passed. Open Dashboards/Service/03 Service.pbip and Refresh.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, psycopg.Error) as error:
        raise SystemExit(f"Service pipeline stopped: {error}")
