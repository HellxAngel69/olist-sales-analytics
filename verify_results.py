"""Independently verify the original Olist CSVs against the warehouse export."""

import argparse
import csv
import io
import zipfile
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_source(archive, name):
    with archive.open(f"olist_{name}_dataset.csv") as file:
        return list(csv.DictReader(io.TextIOWrapper(file, encoding="utf-8-sig")))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def cents(value):
    return int(Decimal(value) * 100)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path,
                        default=ROOT / "data/raw/Olist_Brazilian_Ecommerce_Original.zip")
    args = parser.parse_args()

    with zipfile.ZipFile(args.data) as archive:
        orders = read_source(archive, "orders")
        items = read_source(archive, "order_items")
        payments = read_source(archive, "order_payments")
        customers = {row["customer_id"]: row for row in read_source(archive, "customers")}

    # Rebuild order totals independently in Python, without warehouse SQL.
    items_by_order = defaultdict(lambda: [0, 0, 0])
    payments_by_order = defaultdict(lambda: [0, 0])
    for row in items:
        totals = items_by_order[row["order_id"]]
        totals[0] += 1
        totals[1] += cents(row["price"])
        totals[2] += cents(row["freight_value"])
    for row in payments:
        totals = payments_by_order[row["order_id"]]
        totals[0] += 1
        totals[1] += cents(row["payment_value"])

    rows = read_csv(ROOT / "data/processed/dashboard_orders.csv")
    exported = {row["order_id"]: row for row in rows}
    assert len(rows) == len(exported) == len(orders), "Order row count or duplicate keys"
    buyers, states, months = Counter(), Counter(), Counter()
    delivered = merchandise = mismatches = 0

    for order in orders:
        key = order["order_id"]
        row = exported[key]
        item = items_by_order.get(key)
        payment = payments_by_order.get(key)
        customer = customers[order["customer_id"]]
        assert row["purchase_date"] == order["order_purchase_timestamp"][:10], key
        assert row["purchase_month"] == order["order_purchase_timestamp"][:7], key
        assert row["state"] == customer["customer_state"], key
        assert row["customer_unique_id"] == customer["customer_unique_id"], key
        assert row["order_status"] == order["order_status"], key
        assert int(row["item_count"]) == (item[0] if item else 0), key
        assert int(row["payment_count"]) == (payment[0] if payment else 0), key
        assert int(row["missing_items"]) == int(item is None), key
        assert int(row["missing_payment"]) == int(payment is None), key

        difference = payment[1] - item[1] - item[2] if item and payment else None
        expected = {
            "merchandise_brl": item[1] if item else None,
            "freight_brl": item[2] if item else None,
            "payment_brl": payment[1] if payment else None,
            "payment_difference_brl": difference,
        }
        for field, amount in expected.items():
            if amount is None:
                assert row[field] == "", (key, field)
            else:
                assert Decimal(row[field]) * 100 == amount, (key, field)

        mismatch = difference is not None and abs(difference) > 1
        assert int(row["payment_mismatch"]) == int(mismatch), key
        mismatches += mismatch
        if order["order_status"] == "delivered" and item:
            delivered += 1
            merchandise += item[1]
            buyers[customer["customer_unique_id"]] += 1
            states[customer["customer_state"]] += item[1]
            months[row["purchase_month"]] += item[1]

    repeat = sum(count >= 2 for count in buyers.values())
    assert (delivered, merchandise, len(buyers), repeat, mismatches) == (
        96478, 1322149811, 93358, 2801, 303
    ), "Original dataset headline totals changed"

    report = ROOT / "reports"
    sales = read_csv(report / "sales_kpis.csv")[0]
    repeat_report = read_csv(report / "repeat_buyers.csv")[0]
    payment_report = read_csv(report / "payment_checks.csv")[0]
    assert int(sales["delivered_orders"]) == delivered
    assert cents(sales["merchandise_brl"]) == merchandise
    assert Decimal(sales["aov_brl"]) == (Decimal(merchandise) / 100 / delivered).quantize(Decimal("0.01"))
    assert int(repeat_report["buyers"]) == len(buyers)
    assert int(repeat_report["repeat_buyers"]) == repeat
    assert Decimal(repeat_report["repeat_rate_pct"]) == (Decimal(repeat) * 100 / len(buyers)).quantize(Decimal("0.01"))
    assert int(payment_report["mismatches_over_one_cent"]) == mismatches
    monthly = {row["purchase_month"]: cents(row["merchandise_brl"])
               for row in read_csv(report / "monthly_sales.csv")}
    regional = {row["state"]: cents(row["merchandise_brl"])
                for row in read_csv(report / "state_sales.csv")}
    assert monthly == {month: value for month, value in months.items()
                       if "2017-01" <= month <= "2018-08"}
    assert regional == dict(states)
    print(f"PASS: {len(rows):,} order rows, headline KPIs, monthly and state totals verified.")
    print(f"SP share: {states['SP'] / merchandise:.2%}; repeat rate: {repeat / len(buyers):.2%}")


if __name__ == "__main__":
    main()
